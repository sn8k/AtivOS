#!/usr/bin/env python3
"""ATIV OS HID-26C: offline decoder/encoding benchmark; optional read-only sysfs.
No access to hidraw/uinput, no USB commands, no service changes. /dev/null only.
"""
import argparse
import cProfile
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pstats
import re
import select
import statistics
import struct
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
GEOMETRY = SimpleNamespace(max_x=2659, max_y=1399, width=86, height=50, reanchor_limit=100)
EVENT = struct.Struct('@llHHi')
SYNC = (0, 0, 0)
RAW = re.compile(r'^\d+\.\d+ ((?:[0-9a-fA-F]{2} ?)+)$')


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_capture(path):
    reports = []
    for number, line in enumerate(path.read_text().splitlines(), 1):
        match = RAW.fullmatch(line.strip())
        if match is None:
            continue
        b = bytes.fromhex(match[1])
        if b[0] not in (0x81, 0x82, 0x83) or len(b) != 8:
            raise ValueError(f'{path}:{number}: rapport non natif ou taille invalide')
        reports.append(b)
    if not reports:
        raise ValueError(f'{path}: aucun rapport natif')
    return reports


def original(e):
    return b''.join(struct.pack('@llHHi', 0, 0, t, c, v) for t, c, v in [*e, SYNC])


def cached(e):
    return b''.join(EVENT.pack(0, 0, t, c, v) for t, c, v in [*e, SYNC])


def into(e):
    data = bytearray((len(e) + 1) * EVENT.size)
    for i, (t, c, v) in enumerate(e):
        EVENT.pack_into(data, i * EVENT.size, 0, 0, t, c, v)
    # The final zero-filled struct is exactly SYN_REPORT with zero timestamp.
    return data


def run_decoder(mt, captures, emit):
    for reports in captures:
        d = mt.Decoder(emit, GEOMETRY)
        for b in reports:
            d.feed(b)
        d.reset()


def timed(fn):
    w = time.perf_counter_ns()
    c = time.process_time_ns()
    fn()
    return ((time.process_time_ns()-c)/1e9, (time.perf_counter_ns()-w)/1e9)


def measure(cases, rounds, counts):
    results = {name: [] for name in cases}
    for fn in cases.values():
        fn()  # untimed warmup
    order = list(cases)
    for r in range(rounds):
        # Alternate order to limit systematic frequency/temperature bias.
        for name in (order[r % len(order):] + order[:r % len(order)]):
            results[name].append(timed(cases[name]))
    for name, samples in results.items():
        cpu = statistics.median(x[0] for x in samples)
        wall = statistics.median(x[1] for x in samples)
        n, unit = counts[name]
        print(json.dumps(dict(test=name, rounds=rounds, units=n, unit=unit,
                              cpu_ms_median=round(cpu*1e3, 3), wall_ms_median=round(wall*1e3, 3),
                              cpu_us_per_unit=round(cpu*1e6/n, 3),
                              cpu_ms_samples=[round(x[0]*1e3,3) for x in samples]), ensure_ascii=False), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('captures', nargs='+', type=Path)
    ap.add_argument('--rounds', type=int, default=5)
    ap.add_argument('--profile', action='store_true')
    ap.add_argument('--sysfs', action='store_true', help='measure exact existing identify() without opening devices')
    args = ap.parse_args()
    if not 3 <= args.rounds <= 15:
        ap.error('--rounds: 3..15')
    paths = sorted(set(p.resolve() for p in args.captures))
    captures = [read_capture(p) for p in paths]
    mt = load('ativ_decoder_bench', 'hid24quinquies-smartpad-v07.py')
    frames = []
    run_decoder(mt, captures, lambda e: frames.append(tuple(e)))
    if not frames:
        raise RuntimeError('Aucune trame produite')
    # Verify both candidate encoders against the reference actual UInput.emit.
    # Replace os.write temporarily only for this single-threaded offline check.
    u = mt.UInput.__new__(mt.UInput)
    u.fd = -1
    real_write = os.write
    digest = hashlib.sha256()
    count_events = 0
    for e in frames:
        captured = []
        def capture_write(fd, data):
            if fd != -1:
                raise AssertionError('unexpected fd')
            captured.append(bytes(data))
            return len(data)
        try:
            os.write = capture_write
            u.emit(e)
        finally:
            os.write = real_write
        reference = original(e)
        if captured != [reference] or reference != cached(e) or reference != into(e):
            raise RuntimeError('Encodage divergent')
        digest.update(reference)
        count_events += len(e) + 1
    nr = sum(map(len, captures))
    nf = len(frames)
    print('HID-26C Processing | banc hors ligne | aucun hidraw/uinput ouvert')
    print(json.dumps(dict(captures=[dict(name=p.name,reports=len(r)) for p,r in zip(paths,captures)],
                          reports=nr, frames=nf, events_including_syn=count_events,
                          event_bytes=EVENT.size, encoded_sha256=digest.hexdigest(),
                          encoders_equal=True), ensure_ascii=False), flush=True)
    fd = os.open('/dev/null', os.O_WRONLY | os.O_CLOEXEC)
    try:
        u.fd = fd
        def discard(e): pass
        def write_encoded(encoder):
            for e in frames:
                data = encoder(e)
                if os.write(fd, data) != len(data): raise OSError('short write')
        def encode(encoder):
            for e in frames: encoder(e)
        def actual_emit():
            for e in frames: u.emit(e)
        cases = {'decode_only': lambda: run_decoder(mt,captures,discard),
                 'encode_original': lambda: encode(original),
                 'encode_cached_struct': lambda: encode(cached),
                 'encode_pack_into': lambda: encode(into),
                 'actual_emit_devnull': actual_emit,
                 'emit_cached_devnull': lambda: write_encoded(cached),
                 'emit_pack_into_devnull': lambda: write_encoded(into),
                 'decode_plus_actual_emit_devnull': lambda: run_decoder(mt,captures,u.emit)}
        counts = {k: (nr,'report') if k.startswith('decode') else (nf,'frame') for k in cases}
        measure(cases, args.rounds, counts)
        if args.profile:
            print('\n# PROFILE decoder + actual emit (/dev/null); profiling overhead excluded from above',flush=True)
            pr = cProfile.Profile()
            pr.runcall(run_decoder,mt,captures,u.emit)
            pstats.Stats(pr).strip_dirs().sort_stats('tottime').print_stats(18)
    finally:
        os.close(fd)
    r,w = os.pipe()
    try:
        n = 20000
        flags = select.POLLIN | select.POLLERR | select.POLLHUP | select.POLLNVAL
        poll = select.poll(); poll.register(r, flags)
        def new_poll():
            for _ in range(n):
                p = select.poll(); p.register(r,flags); p.poll(0)
        def reuse_poll():
            for _ in range(n): poll.poll(0)
        measure({'poll_new_empty_pipe':new_poll,'poll_reuse_empty_pipe':reuse_poll},args.rounds,
                {'poll_new_empty_pipe':(n,'call'),'poll_reuse_empty_pipe':(n,'call')})
    finally:
        os.close(r); os.close(w)
    if args.sysfs:
        act = load('ativ_identity_bench','hid15-activate.py')
        expected = act.identify()
        n = 50
        def identify():
            for _ in range(n):
                if act.identify() != expected:
                    raise RuntimeError('Identite USB changee pendant le benchmark')
        measure({'sysfs_identify_read_only':identify},args.rounds,{'sysfs_identify_read_only':(n,'scan')})
    print('BENCH OK | aucun changement du service',flush=True)


if __name__ == '__main__':
    main()
