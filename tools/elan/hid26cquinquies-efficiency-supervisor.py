#!/usr/bin/env python3
"""HID-26C quinquies Efficiency: adaptive idle polling + v0.8 + fast live identity scans.
Requires unchanged hid15-activate.py and hid26c-smartpad-v08.py alongside this file.
Explicit --activate-idle required; no service installation. No forced USB reset.
Boot/hotplug/resume readiness without touching; native reports confirm at first contact.
"""
import argparse
import ctypes as C
from collections import deque
import errno
import fcntl
import fnmatch
import importlib.util
import os
from pathlib import Path
import select
import signal
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


act = load('ativ_activate', 'hid15-activate.py')
mt = load('ativ_first_contact', 'hid26c-smartpad-v08.py')


class Detached(Exception):
    pass


class ModeLost(Exception):
    """A valid mouse report arrived while the native bridge was active."""


class ResumeDetected(Exception):
    """The BOOTTIME minus MONOTONIC offset increased during this session."""


def suspend_offset():
    # Bracket BOOTTIME with MONOTONIC readings to reduce scheduler jitter.
    # A suspend straddling a sample is detected on the following sample at latest.
    for _ in range(8):
        before = time.monotonic()
        boot = time.clock_gettime(time.CLOCK_BOOTTIME)
        after = time.monotonic()
        if after - before <= .05:
            return boot - (before + after) / 2
    raise RuntimeError('Mesure des horloges trop imprecise; arret de securite')


class ResumeMonitor:
    def __init__(self, sample=suspend_offset, threshold=.5):
        self.sample = sample
        self.baseline = sample()
        self.threshold = threshold

    def check(self):
        delta = self.sample() - self.baseline
        if delta >= self.threshold:
            raise ResumeDetected(f'Reveil detecte: BOOTTIME-MONOTONIC +{delta:.3f} s')


class RecoveryBudget:
    def __init__(self):
        self.attempts = deque()

    def reserve(self):
        now = time.clock_gettime(time.CLOCK_BOOTTIME)
        while self.attempts and now - self.attempts[0] >= 300:
            self.attempts.popleft()
        if self.attempts and now - self.attempts[-1] < 15:
            raise RuntimeError('Perte de mode repetee en moins de 15 s; arret de securite')
        if len(self.attempts) >= 3:
            raise RuntimeError('Budget de 3 recuperations en 300 s epuise; arret de securite')
        self.attempts.append(now)


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def same(target):
    try:
        return act.identify() == target
    except (OSError, RuntimeError):
        return False


def check(target, hid, usb=None):
    if not same(target):
        raise Detached('Dock absent ou generation USB modifiee')
    p, r, _, _ = target
    try:
        act.check_node(hid, r)
        if usb is not None:
            act.check_node(usb, p)
    except (OSError, RuntimeError) as e:
        if not same(target):
            raise Detached('Dock retire pendant la verification') from e
        raise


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


def check_live(target, hid):
    """Fast full scan in the bridge only; original check is authoritative on anomalies."""
    try:
        matched = identify_fast() == target
    except (OSError, RuntimeError):
        matched = False
    if not matched:
        # Do not accept a missing, different or ambiguous target on fast evidence.
        # Fall back to the existing complete identity and node check.
        return check(target, hid)
    try:
        act.check_node(hid, target[1])
    except (OSError, RuntimeError) as e:
        if not same(target):
            raise Detached('Dock retire pendant la verification') from e
        raise


def read_packet(fd, timeout):
    poll = select.poll()
    poll.register(fd, select.POLLIN | select.POLLERR | select.POLLHUP | select.POLLNVAL)
    for _, flags in poll.poll(max(0, round(timeout * 1000))):
        if flags & (select.POLLERR | select.POLLHUP | select.POLLNVAL):
            raise Detached('HID: ERR/HUP/NVAL')
        if flags & select.POLLIN:
            try:
                b = os.read(fd, 256)
            except BlockingIOError:
                return None
            except OSError as e:
                if e.errno in (errno.ENODEV, errno.EIO, errno.ENXIO):
                    raise Detached('HID devenu inaccessible') from e
                raise
            if not b:
                raise Detached('Fin de flux HID')
            return b
    return None


def observe(target, hid, expected=None, timeout=None):
    end = None if timeout is None else time.monotonic() + timeout
    mode = None
    count = 0
    while end is None or time.monotonic() < end:
        check(target, hid)
        b = read_packet(hid, .25)
        if b is None:
            continue
        m = act.classify(b)
        if m is None:
            continue
        if mode is not None and m != mode:
            raise RuntimeError('Modes HID melanges: arret de securite')
        mode = m
        count += 1
        if count == 3:
            if expected and mode != expected:
                raise RuntimeError('Mode natif non confirme apres activation')
            log('Mode confirme: ' + mode)
            return mode
    raise RuntimeError('Confirmation native expiree; aucune nouvelle tentative')


def quiet(target, hid, seconds=.65, timeout=20, monitor=None):
    end = time.monotonic() + timeout
    last = time.monotonic()
    while time.monotonic() < end:
        if monitor is not None: monitor.check()
        check(target, hid)
        try:
            b = read_packet(hid, .1)
        except Detached:
            if monitor is not None: monitor.check()
            raise
        if monitor is not None: monitor.check()
        if b is not None:
            act.classify(b)
            last = time.monotonic()
        if time.monotonic() - last >= seconds:
            return
    raise RuntimeError('Flux HID non calme; operation annulee')


def activate(target, hid):
    p, _, usbpath, _ = target
    check(target, hid)
    usb = os.open(usbpath, os.O_RDWR | os.O_CLOEXEC)
    try:
        check(target, hid, usb)
        libc = C.CDLL(None, use_errno=True)
        libc.ioctl.argtypes = [C.c_int, C.c_ulong, C.c_void_p]
        libc.ioctl.restype = C.c_int

        def command(req, value=0, index=0, size=1):
            time.sleep(.1)
            check(target, hid, usb)
            b = (C.c_uint8 * size)()
            c = act.USBControl(0xC1, req, value, index, size, 1000, C.addressof(b))
            n = libc.ioctl(usb, act.USBDEVFS_CONTROL, C.byref(c))
            if n < 0:
                err = C.get_errno()
                raise OSError(err, os.strerror(err))
            out = bytes(b[:n])
            log(f'C1 {req:02X} {value:04X} {index:04X} -> {out.hex(" ")}')
            time.sleep(.1)
            return out

        act.activate(command)
        # Discard packets queued during the known transition only.
        for _ in range(512):
            if read_packet(hid, 0) is None:
                break
        else:
            raise RuntimeError('File HID non vide apres 512 rapports')
        log('ACK complets; mode natif a confirmer au premier contact.')
    finally:
        os.close(usb)


def existing_virtual():
    for node in Path('/sys/class/input').glob('event*'):
        try:
            if (node / 'device/name').read_text().strip() in (
                mt.NAME, 'ATIV ELAN 0740 Experimental Mouse'):
                return True
        except OSError:
            continue
    return False


def bridge(target, hid, monitor):
    if existing_virtual():
        raise RuntimeError('Un prototype ATIV est deja actif; arrete-le avant HID-25')
    a = SimpleNamespace(max_x=2659, max_y=1399, width=86, height=50, reanchor_limit=100)
    ui = d = None
    try:
        monitor.check()
        ui = mt.UInput(a)
        d = mt.Decoder(ui.emit, a)
        monitor.check()
        log('TOUCHPAD CREE AU REPOS. Confirmation native au premier contact; aucun delai maximal.')
        pending = []
        confirmed = False
        last = time.monotonic()
        next_check = last
        while True:
            monitor.check()
            now = time.monotonic()
            if now >= next_check:
                check_live(target, hid)
                next_check = now + .5
            # A longer timeout does not delay a readable HID fd. Keep the
            # original cadence for any contact, pending confirmation or click.
            idle = not (d.mask or d.published or d.button or pending)
            try:
                b = read_packet(hid, 1.0 if idle else .2)
            except Detached:
                monitor.check()
                raise
            # Check again after poll, before interpreting a stale mouse report
            # or forwarding any contacts from the pre-suspend generation.
            monitor.check()
            if b is not None:
                # The longer idle wait may cross the identity-check deadline.
                # Validate before dispatching that report, not after it.
                if idle and time.monotonic() >= next_check:
                    check_live(target, hid)
                    next_check = time.monotonic() + .5
                    monitor.check()
                mode = act.classify(b)
                if mode == 'mouse':
                    if not confirmed:
                        raise RuntimeError('Rapport souris apres ACK avant confirmation native; arret de securite')
                    raise ModeLost('Rapport souris 0x01 pendant le mode natif')
                if not confirmed:
                    if mode != 'native':
                        continue
                    pending.append(b)
                    if len(pending) < 3:
                        continue
                    confirmed = True
                    log('FIRST CONTACT ACTIF. Mode natif confirme par 3 rapports.')
                    for packet in pending:
                        d.feed(packet)
                    pending.clear()
                else:
                    d.feed(b)
                if b[0] in (0x81, 0x82, 0x83):
                    last = time.monotonic()
            elif d.mask and time.monotonic() - last > 1:
                d.stats['watchdog_resets'] += 1
                d.reset()
    finally:
        try:
            if d is not None:
                try:
                    d.reset()
                finally:
                    mt.report(d)
        finally:
            if ui is not None:
                ui.close()
                log('Touchpad virtuel retire')


def session(target, allow_activation):
    _, _, usbpath, rawpath = target
    log(f'Dock detecte: {usbpath} / {rawpath}')
    monitor = ResumeMonitor()
    hid = os.open(rawpath, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        monitor.check()
        check(target, hid)
        if not allow_activation:
            raise RuntimeError('--activate-idle requis')
        log('Attente de 3 s sans rapport HID avant activation autonome.')
        quiet(target, hid, seconds=3, timeout=30, monitor=monitor)
        monitor.check()
        log('Repos observe; mode initial inconnu, sequence connue une seule fois.')
        # Do not retry a partially failed USB transaction. If it completes
        # successfully but suspend happened meanwhile, recover from scratch.
        activate(target, hid)
        monitor.check()
        bridge(target, hid, monitor)
    finally:
        os.close(hid)


def run_generation(target, allow_activation, budget):
    while True:
        try:
            session(target, allow_activation)
            return
        except (ResumeDetected, ModeLost) as e:
            log(str(e))
            # session() has already closed the old HID fd; bridge() cleaned uinput.
            if not same(target):
                raise Detached('Generation USB modifiee pendant la perte de mode') from e
            if not allow_activation:
                raise RuntimeError('Perte du mode natif; --activate-idle absent, aucune reactivation') from e
            budget.reserve()
            reason = 'reveil S3/suspend' if isinstance(e, ResumeDetected) else 'perte de mode'
            log(f'HID-25: {reason}; nouvelle activation au repos sur la meme generation USB')
            time.sleep(.5)
            if not same(target):
                raise Detached('Dock modifie avant la recuperation') from e
            # Reopen, wait for a quiet interval and issue the known sequence once.
            # Any activation error stops the process.


def supervise(allow_activation):
    budget = RecoveryBudget()
    log('HID-26C quinquies Efficiency | Integrity v0.8 | idle 1 s / active 200 ms | fast live sysfs')
    log('Attente du dock ELAN exact (04f3:0740 rev 0178)')
    while True:
        try:
            target = act.identify()
        except (OSError, RuntimeError):
            time.sleep(.5)
            continue
        try:
            run_generation(target, allow_activation, budget)
        except Detached as e:
            log(str(e))
            # Never reactivate repeatedly on a stale generation. Wait for absence/change.
            if same(target):
                log('Attente de disparition ou changement de generation USB.')
                while same(target):
                    time.sleep(.5)
            log('Attente de reconnexion du dock')
        except OSError:
            if same(target):
                raise
            log('Dock retire pendant une operation; attente de reconnexion')
        time.sleep(.5)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--activate-idle', action='store_true', required=True, help='autorise la sequence connue au repos, mode initial inconnu')
    a = p.parse_args()
    if os.geteuid() != 0:
        raise RuntimeError('Executer en root')
    lock = os.open('/run/lock/ativ-elan0740-activation.lock', os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if existing_virtual():
            raise RuntimeError('Arrete les prototypes ATIV precedents')
        supervise(a.activate_idle)
    finally:
        os.close(lock)


if __name__ == '__main__':
    def halt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, halt)
    try:
        main()
    except KeyboardInterrupt:
        log('Superviseur arrete. Aucune installation permanente.')
    except (OSError, RuntimeError) as e:
        log('ARRET DE SECURITE: ' + str(e))
        sys.exit(1)
