#!/usr/bin/env python3
"""ATIV OS HID-09 v0.2: experimental ELAN 04f3:0740 rev 0178 mouse bridge.
No USB control transfers, no automatic activation, no installation.
Two-contact physical drag is experimental; native pinch is not implemented.
--replay parses an HID-06bis log without opening any devices.
"""
import argparse
from collections import Counter, defaultdict
import fcntl
import math
import os
from pathlib import Path
import re
import select
import signal
import struct
import sys
import time

EV_SYN, EV_KEY, EV_REL = 0, 1, 2
REL_X, REL_Y, REL_HWHEEL, REL_WHEEL = 0, 1, 6, 8
BTN_LEFT, BTN_RIGHT = 0x110, 0x111
NAMES = {(EV_REL, REL_X): 'X', (EV_REL, REL_Y): 'Y',
         (EV_REL, REL_WHEEL): 'WHEEL', (EV_REL, REL_HWHEEL): 'HWHEEL',
         (EV_KEY, BTN_LEFT): 'LEFT', (EV_KEY, BTN_RIGHT): 'RIGHT'}


def signed(b):
    return b if b < 128 else b - 256


class Decoder:
    def __init__(self, emit, args):
        self.emit, self.args = emit, args
        self.contacts = None  # wait for explicit 81; no inference mid-gesture
        self.prev = None
        self.button = None
        self.rx = self.ry = self.sx = self.sy = 0.0
        self.counts = Counter()

    def release(self, events):
        if self.button is not None:
            events.append((EV_KEY, self.button, 0))
            self.button = None

    def reset_motion(self):
        self.prev = None
        self.rx = self.ry = self.sx = self.sy = 0.0

    def reset(self):
        events = []
        self.release(events)
        self.contacts = None
        self.reset_motion()
        if events:
            self.emit(events)

    def click(self, pressed, x, events):
        if pressed and self.button is None:
            self.button = BTN_RIGHT if x >= self.args.right_x else BTN_LEFT
            events.append((EV_KEY, self.button, 1))
        elif not pressed:
            self.release(events)

    def feed(self, b):
        if not b:
            raise RuntimeError('HID deconnecte')
        self.counts[b[0]] += 1
        if b[0] == 1:
            raise RuntimeError('Retour au mode souris relatif: arret sans injection en doublon')
        if b[0] not in (0x81, 0x82, 0x83):
            return  # do not translate system/consumer reports
        if len(b) != 8:
            raise RuntimeError('Longueur de rapport natif inattendue')
        events = []
        if b[0] == 0x81:
            mask = b[2]
            if mask not in (0, 1, 3):
                self.reset()
                return
            if mask != self.contacts:
                self.reset_motion()
                # Preserve a held physical button across 1 <-> 2 contacts.
                # The next motion report supplies the button state.
                self.contacts = mask
            if mask == 0:
                self.release(events)
                self.reset_motion()
        elif b[0] == 0x82 and self.contacts == 1:
            x = ((b[2] & 15) << 8) | b[3]
            y = ((b[5] & 15) << 8) | b[6]
            self.click(bool(b[1] & 1), x, events)
            if self.prev is not None:
                dx, dy = x - self.prev[0], self.prev[1] - y
                # Reject implausibly large jumps; rebase without moving pointer.
                if max(abs(dx), abs(dy)) <= 400:
                    self.rx += dx * self.args.gain
                    self.ry += dy * self.args.gain
                    ix, iy = math.trunc(self.rx), math.trunc(self.ry)
                    self.rx -= ix
                    self.ry -= iy
                    if ix: events.append((EV_REL, REL_X, ix))
                    if iy: events.append((EV_REL, REL_Y, iy))
                else:
                    self.rx = self.ry = 0.0
            self.prev = (x, y)
        elif b[0] == 0x83 and self.contacts == 3:
            self.prev = None
            dx1, dy1, dx2, dy2 = map(signed, (b[2], b[3], b[5], b[6]))
            if b[1] & 1:
                # A new click in relative mode has no absolute X. Default left;
                # a button already selected in absolute mode keeps its identity.
                if self.button is None:
                    self.button = BTN_LEFT
                    events.append((EV_KEY, BTN_LEFT, 1))
                self.sx = self.sy = 0.0
                # Follow the more mobile contact (thumb presumed stationary).
                dx, dy = max(((dx1, dy1), (dx2, dy2)),
                             key=lambda d: d[0]**2 + d[1]**2)
                self.rx += dx * self.args.drag_gain
                self.ry += dy * self.args.drag_gain * self.args.drag_y
                ix, iy = math.trunc(self.rx), math.trunc(self.ry)
                self.rx -= ix
                self.ry -= iy
                if ix: events.append((EV_REL, REL_X, ix))
                if iy: events.append((EV_REL, REL_Y, iy))
                if events: self.emit(events)
                return
            if self.button is not None:
                self.release(events)
                self.reset_motion()
                if events: self.emit(events)
                return  # do not scroll on release frame
            self.rx = self.ry = 0.0
            # Both fingers must move in same direction on that axis.
            # Use minimum magnitude: reduces scrolling during pinch/one fixed finger.
            def common(a, c):
                return math.copysign(min(abs(a), abs(c)), a) if a*c > 0 else 0
            self.sx += common(dx1, dx2) / self.args.scroll_units * self.args.scroll_x
            self.sy += common(dy1, dy2) / self.args.scroll_units * self.args.scroll_y
            ix, iy = math.trunc(self.sx), math.trunc(self.sy)
            self.sx -= ix
            self.sy -= iy
            if ix: events.append((EV_REL, REL_HWHEEL, ix))
            if iy: events.append((EV_REL, REL_WHEEL, iy))
        if events:
            self.emit(events)


def find_hid():
    hits = []
    for h in Path('/sys/bus/hid/devices').glob('*:04F3:0740.*'):
        info = (h / 'uevent').read_text().splitlines()
        if not any(x.startswith('HID_PHYS=') and x.endswith('/input1') for x in info):
            continue
        for parent in h.resolve().parents:
            if not (parent / 'idVendor').is_file():
                continue
            if ((parent / 'idVendor').read_text().strip() == '04f3'
                and (parent / 'idProduct').read_text().strip() == '0740'
                and (parent / 'bcdDevice').read_text().strip() == '0178'):
                hits.extend(Path('/dev') / r.name for r in (h / 'hidraw').glob('hidraw*'))
            break
    if len(hits) != 1:
        raise RuntimeError('SmartPad 0740 rev 0178 interface 1 absent ou ambigu')
    return hits[0]


def iow(n, size):
    return (1 << 30) | (size << 16) | (ord('U') << 8) | n


class UInput:
    def __init__(self):
        path = next((p for p in ('/dev/uinput','/dev/input/uinput') if os.path.exists(p)), None)
        if path is None:
            raise RuntimeError('/dev/uinput absent; verifier modprobe uinput')
        self.fd = os.open(path, os.O_WRONLY | os.O_CLOEXEC)
        self.created = False
        try:
            for ev in (EV_KEY, EV_REL):
                fcntl.ioctl(self.fd, iow(100, 4), ev)
            for code in (BTN_LEFT, BTN_RIGHT):
                fcntl.ioctl(self.fd, iow(101, 4), code)
            for code in (REL_X, REL_Y, REL_WHEEL, REL_HWHEEL):
                fcntl.ioctl(self.fd, iow(102, 4), code)
            setup = struct.pack('=HHHH80sI', 6, 0x04f3, 0x0740, 1,
                                b'ATIV ELAN 0740 Experimental Mouse', 0)
            fcntl.ioctl(self.fd, iow(3, len(setup)), setup)
            fcntl.ioctl(self.fd, (ord('U') << 8) | 1)
            self.created = True
            time.sleep(1)
        except BaseException:
            self.close()
            raise

    def emit(self, events):
        buf = b''.join(struct.pack('@llHHi', 0, 0, t, c, v)
                       for t,c,v in [*events, (EV_SYN, 0, 0)])
        n = os.write(self.fd, buf)
        if n != len(buf):
            raise OSError('Ecriture uinput incomplete')

    def close(self):
        try:
            if self.created:
                fcntl.ioctl(self.fd, (ord('U') << 8) | 2)
        finally:
            os.close(self.fd)


def replay(args):
    section = 'initial'
    data = defaultdict(Counter)
    def emit(events):
        for t,c,v in events:
            name = NAMES[t,c]
            if t == EV_KEY:
                data[section][name + (' down' if v else ' up')] += 1
            else:
                data[section][name + ' net'] += v
                data[section][name + ' abs'] += abs(v)
    decoder = Decoder(emit, args)
    for line in Path(args.replay).read_text().splitlines():
        if line.startswith('==='):
            section = line.strip('= ')
        elif re.fullmatch(r'\d+\.\d+ (?:[0-9a-fA-F]{2} ?)+', line.strip()):
            decoder.feed(bytes.fromhex(line.split(' ',1)[1]))
    decoder.reset()
    print('Simulation uniquement; aucun peripherique ouvert.')
    for k,v in data.items():
        print(k, dict(v))
    print('Rapports:', {hex(k):v for k,v in decoder.counts.items()})


def live(args):
    stop = False
    def halt(*_):
        nonlocal stop
        stop = True
    signal.signal(signal.SIGINT, halt)
    signal.signal(signal.SIGTERM, halt)
    path = find_hid()
    print('SmartPad:', path, '| Bouge un doigt pour verifier le mode natif.', flush=True)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    ui = dec = None
    try:
        end = time.monotonic() + 15
        first = None
        while not stop and time.monotonic() < end:
            if select.select([fd], [], [], 0.2)[0]:
                b = os.read(fd, 256)
                if not b: raise RuntimeError('HID deconnecte')
                if b[0] == 1: raise RuntimeError('Mode souris: HID-05 requis avant le prototype')
                if b[0] in (0x81,0x82,0x83) and len(b) == 8:
                    first = b
                    break
        if stop: return
        if first is None: raise RuntimeError('Aucun rapport natif en 15 s')
        ui = UInput()
        dec = Decoder(ui.emit, args)
        # Drop queued reports accumulated during virtual device creation.
        for _ in range(512):
            if not select.select([fd], [], [], 0)[0]: break
            b = os.read(fd, 256)
            if not b: raise RuntimeError('HID deconnecte')
            if b[0] == 1: raise RuntimeError('Mode souris detecte')
        print('ACTIF - retire puis repose les doigts. Ctrl+C pour arreter.', flush=True)
        while not stop:
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    b = os.read(fd, 256)
                except BlockingIOError:
                    continue
                dec.feed(b)
    finally:
        try:
            if dec is not None:
                try:
                    dec.reset()
                finally:
                    print('Rapports:', {hex(k):v for k,v in dec.counts.items()}, flush=True)
        finally:
            try:
                if ui is not None: ui.close()
            finally:
                os.close(fd)
        print('Arret: aucun changement de mode USB effectue.', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replay', metavar='LOG')
    p.add_argument('--gain', type=float, default=0.25)
    p.add_argument('--drag-gain', type=float, default=0.25)
    p.add_argument('--drag-y', type=int, choices=(-1,1), default=-1)
    p.add_argument('--scroll-units', type=float, default=120)
    p.add_argument('--scroll-x', type=int, choices=(-1,1), default=1)
    p.add_argument('--scroll-y', type=int, choices=(-1,1), default=1)
    p.add_argument('--right-x', type=int, default=1300)
    a = p.parse_args()
    if not (0 < a.gain <= 2 and 0 < a.drag_gain <= 2 and 20 <= a.scroll_units <= 2000 and 0 <= a.right_x <= 4095):
        p.error('Parametres hors limites')
    try:
        if a.replay: replay(a)
        else: live(a)
    except (OSError, RuntimeError) as e:
        print('ERREUR:', e, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
