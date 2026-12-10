#!/usr/bin/env python3
"""ATIV OS HID-16: foreground hotplug supervisor for First Contact.
Requires unchanged HID-15 and HID-11 in the same directory. No service installation.
USB activation only with --activate, after observing mouse reports and a quiet period.
"""
import argparse
import ctypes as C
import errno
import fcntl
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
mt = load('ativ_first_contact', 'hid11-smartpad-v03.py')


class Detached(Exception):
    pass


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


def quiet(target, hid, seconds=.65, timeout=20):
    end = time.monotonic() + timeout
    last = time.monotonic()
    while time.monotonic() < end:
        check(target, hid)
        b = read_packet(hid, .1)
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
        log('Activation envoyee. Bouge un doigt pour confirmer (30 s).')
        observe(target, hid, expected='native', timeout=30)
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


def bridge(target, hid):
    if existing_virtual():
        raise RuntimeError('Un prototype ATIV est deja actif; arrete-le avant HID-16')
    a = SimpleNamespace(max_x=2659, max_y=1399, width=86, height=50, reanchor_limit=100)
    ui = d = None
    try:
        ui = mt.UInput(a)
        d = mt.Decoder(ui.emit, a)
        log('Retire les doigts pour synchroniser le nouveau touchpad.')
        quiet(target, hid)
        log('FIRST CONTACT ACTIF. Teste les gestes; Ctrl+C pour arreter.')
        last = time.monotonic()
        next_check = last
        while True:
            now = time.monotonic()
            if now >= next_check:
                check(target, hid)
                next_check = now + .5
            b = read_packet(hid, .2)
            if b is not None:
                if act.classify(b) == 'mouse':
                    # No in-place reactivation yet: reserved for HID-17.
                    raise RuntimeError('Retour mode souris sans reconnexion detectee; arret (HID-17)')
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
    hid = os.open(rawpath, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        check(target, hid)
        log('Bouge un doigt pour identifier le mode (attente sans limite).')
        mode = observe(target, hid)
        if mode == 'mouse':
            if not allow_activation:
                raise RuntimeError('Mode souris; relancer avec --activate si souhaite')
            log('Mode souris: retire les doigts pour activation autorisee.')
            quiet(target, hid)
            activate(target, hid)
        bridge(target, hid)
    finally:
        os.close(hid)


def supervise(allow_activation):
    log('Attente du dock ELAN exact (04f3:0740 rev 0178)')
    while True:
        try:
            target = act.identify()
        except (OSError, RuntimeError):
            time.sleep(.5)
            continue
        try:
            session(target, allow_activation)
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
    p.add_argument('--activate', action='store_true', help='autorise la sequence USB connue sur mode souris confirme')
    a = p.parse_args()
    if os.geteuid() != 0:
        raise RuntimeError('Executer en root')
    lock = os.open('/run/lock/ativ-elan0740-activation.lock', os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if existing_virtual():
            raise RuntimeError('Arrete les prototypes ATIV precedents')
        supervise(a.activate)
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
