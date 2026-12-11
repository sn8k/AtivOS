#!/usr/bin/env python3
"""HID-26C quater: read-only USB identity lookup benchmark. No device opens.
Candidate retains full enumeration and exact identity matching on every scan.
"""
import argparse
import fnmatch
import importlib.util
import json
import os
from pathlib import Path
import statistics
import tempfile
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ativ_activate', HERE / 'hid15-activate.py')
act = importlib.util.module_from_spec(spec)
spec.loader.exec_module(act)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read().strip()


def identify_fast(root='/sys/bus/hid/devices'):
    # Full scan, not a cached USB address. Resolve the same links strictly.
    hits = []
    with os.scandir(root) as entries:
        for entry in entries:
            if not fnmatch.fnmatchcase(entry.name, '*:04F3:0740.*'):
                continue
            h = os.path.realpath(entry.path, strict=True)
            if not any(s.startswith('HID_PHYS=') and s.endswith('/input1')
                       for s in read(os.path.join(h, 'uevent')).splitlines()):
                continue
            p = os.path.dirname(h)
            while True:
                if Path(p, 'idVendor').is_file():
                    if tuple(read(os.path.join(p, n)) for n in ('idVendor', 'idProduct', 'bcdDevice')) == act.IDENTITY:
                        # Catch only a missing directory at open, not errors
                        # resolving a matching entry during enumeration.
                        try:
                            raws = os.scandir(os.path.join(h, 'hidraw'))
                        except (FileNotFoundError, NotADirectoryError):
                            raws = None
                        if raws is not None:
                            with raws:
                                for raw in raws:
                                    if fnmatch.fnmatchcase(raw.name, 'hidraw*'):
                                        hits.append((p, os.path.realpath(raw.path, strict=True)))
                    break
                parent = os.path.dirname(p)
                if parent == p:
                    break
                p = parent
    if len(hits) != 1:
        raise RuntimeError('SmartPad exact absent ou ambigu')
    p, r = hits[0]
    bus, dev = (int(read(os.path.join(p, n))) for n in ('busnum', 'devnum'))
    return Path(p), Path(r), Path(f'/dev/bus/usb/{bus:03d}/{dev:03d}'), Path('/dev') / os.path.basename(r)


def selftest():
    # Synthetic sysfs, no hardware access. Original function uses a fixed root;
    # redirect only its Path constructor for the duration of these fixtures.
    count = 0
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / 'bus' / 'hid' / 'devices'
        root.mkdir(parents=True)
        p = base / 'devices' / '1-2'
        h = p / '1-2:1.1' / '0003:04F3:0740.0001'
        h.mkdir(parents=True)
        for n, v in dict(idVendor='04f3', idProduct='0740', bcdDevice='0178', busnum='1', devnum='11').items():
            (p / n).write_text(v+'\n')
        (h / 'uevent').write_text('HID_PHYS=usb-test/input1\n')
        raw = h / 'hidraw' / 'hidraw5'
        raw.mkdir(parents=True)
        link = root / h.name
        link.symlink_to(h)
        old = act.Path
        act.Path = lambda x: root if str(x) == '/sys/bus/hid/devices' else Path(x)
        try:
            def compare(name, expected):
                nonlocal count
                outcomes = []
                for f in (act.identify, lambda: identify_fast(root)):
                    try:
                        outcomes.append(('ok', f()))
                    except (OSError, RuntimeError) as e:
                        outcomes.append(('error', type(e).__name__))
                if outcomes[0] != outcomes[1] or outcomes[0][0] != expected:
                    raise AssertionError((name, outcomes))
                count += 1
            compare('exact', 'ok')
            (p / 'devnum').write_text('12\n'); compare('new devnum', 'ok')
            (p / 'bcdDevice').write_text('0177\n'); compare('wrong rev', 'error')
            (p / 'bcdDevice').write_text('0178\n')
            (h / 'uevent').write_text('HID_PHYS=usb-test/input0\n'); compare('wrong interface', 'error')
            (h / 'uevent').write_text('HID_PHYS=usb-test/input1\n')
            raw2 = raw.parent / 'hidraw6'; raw2.mkdir(); compare('ambiguous', 'error'); raw2.rmdir()
            raw2.symlink_to(raw.parent / 'missing'); compare('broken raw link', 'error'); raw2.unlink()
            raw.rmdir(); compare('no raw', 'error'); raw.parent.rmdir(); compare('missing raw dir', 'error')
            raw.mkdir(parents=True); compare('restored', 'ok')
            link.unlink(); compare('unplugged', 'error')
            link.symlink_to(base / 'missing'); compare('broken HID link', 'error'); link.unlink()
            link.symlink_to(h); compare('replugged', 'ok')
        finally:
            act.Path = old
    print(json.dumps({'synthetic_cases': count, 'equal': True}))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rounds', type=int, default=5)
    ap.add_argument('--scans', type=int, default=100)
    ap.add_argument('--selftest-only', action='store_true')
    args = ap.parse_args()
    if not (1 <= args.rounds <= 50 and 1 <= args.scans <= 10000):
        ap.error('rounds 1..50, scans 1..10000')
    selftest()
    if args.selftest_only:
        return
    target = act.identify()
    if identify_fast() != target:
        raise RuntimeError('Identite initiale differente')
    print(json.dumps({'target': [str(p) for p in target], 'scans_per_round': args.scans}))
    samples = {'original': [], 'fast': []}
    funcs = {'original': act.identify, 'fast': identify_fast}
    for i in range(args.rounds):
        for name in (('original','fast') if i % 2 == 0 else ('fast','original')):
            t = time.process_time_ns()
            for _ in range(args.scans):
                if funcs[name]() != target:
                    raise RuntimeError('Changement de generation pendant le benchmark')
            samples[name].append((time.process_time_ns()-t)/1000/args.scans)
    for name, vals in samples.items():
        print(json.dumps({'test': name, 'cpu_us_per_scan_median': round(statistics.median(vals),3), 'samples': [round(v,3) for v in vals]}))
    print(json.dumps({'reduction_pct': round(100*(1-statistics.median(samples['fast'])/statistics.median(samples['original'])),2), 'identical_targets': 2*args.rounds*args.scans}))
    print('BENCH OK | service inchange')


if __name__ == '__main__':
    main()
