#!/usr/bin/env python3
"""HID-20: controlled idle activation experiment, not a service.
Keep HID-15 and HID-17 and HID-11 in the same directory. No uinput or reset.
Only the four previously validated USB requests; explicit opt-in required.
"""
import argparse
import ctypes as C
import fcntl
import importlib.util
import os
from pathlib import Path
import signal
import sys
import time
from collections import Counter

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('hid17', HERE/'hid17-supervisor.py')
sup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sup)
act = sup.act


def command_sequence(target, hid):
    p, _, usbpath, _ = target
    sup.check(target, hid)
    usb = os.open(usbpath, os.O_RDWR | os.O_CLOEXEC)
    try:
        libc = C.CDLL(None, use_errno=True)
        libc.ioctl.argtypes = [C.c_int, C.c_ulong, C.c_void_p]
        libc.ioctl.restype = C.c_int
        def command(req, value=0, index=0, size=1):
            time.sleep(.1)
            sup.check(target, hid, usb)
            b = (C.c_uint8 * size)()
            c = act.USBControl(0xC1, req, value, index, size, 1000, C.addressof(b))
            n = libc.ioctl(usb, act.USBDEVFS_CONTROL, C.byref(c))
            if n < 0:
                err = C.get_errno()
                raise OSError(err, os.strerror(err))
            out = bytes(b[:n])
            sup.log(f'C1 {req:02X} {value:04X} {index:04X} -> {out.hex(" ")}')
            time.sleep(.1)
            return out
        act.activate(command)
    finally:
        os.close(usb)


def idle(target, hid, seconds, strict=False):
    end = time.monotonic() + seconds
    counts = Counter()
    while time.monotonic() < end:
        sup.check(target, hid)
        b = sup.read_packet(hid, min(.2, max(0, end-time.monotonic())))
        if b is None:
            continue
        m = act.classify(b)
        counts[f'{b[0]:02x}'] += 1
        sup.log(f'Rapport pendant repos: {b.hex(" ")} ({m or "autre"})')
        if strict:
            raise RuntimeError('Rapport avant activation: essai au repos invalide; aucune commande envoyee')
        if m == 'mouse':
            raise RuntimeError('Rapport souris apres ACK: activation non confirmee; ne pas relancer en boucle')
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--activate-idle', action='store_true', required=True,
                   help='autorise une seule sequence connue, meme si le mode initial est inconnu')
    p.add_argument('--idle-seconds', type=int, default=45, choices=range(35,121), metavar='35..120')
    a = p.parse_args()
    if os.geteuid() != 0:
        raise RuntimeError('Executer en root')
    lock = os.open('/run/lock/ativ-elan0740-activation.lock', os.O_CREAT|os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        if sup.existing_virtual():
            raise RuntimeError('Arreter tous les prototypes et le service avant HID-20')
        target = act.identify()
        _, _, usb, raw = target
        sup.log(f'USB: {usb} HID: {raw}')
        hid = os.open(raw, os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
        try:
            sup.check(target, hid)
            sup.log('NE PAS TOUCHER: controle de repos 3 s. Mode initial inconnu par lecture passive.')
            idle(target, hid, 3, strict=True)
            sup.log('Repos confirme; sequence connue envoyee une seule fois sans mouvement.')
            command_sequence(target, hid)
            sup.log(f'ACK complets; NE PAS TOUCHER pendant {a.idle_seconds} s. Mode natif encore non confirme.')
            counts = idle(target, hid, a.idle_seconds)
            sup.log(f'Rapports pendant attente: {dict(counts)}')
            sup.log('MAINTENANT: pose et bouge un doigt (15 s).')
            sup.observe(target, hid, expected='native', timeout=15)
            sup.log('HID-20 PASS: mode natif confirme apres activation au repos et attente prolongee.')
        finally:
            os.close(hid)
    finally:
        os.close(lock)


if __name__ == '__main__':
    def halt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, halt)
    try:
        main()
    except (OSError, RuntimeError, sup.Detached, KeyboardInterrupt) as e:
        sys.exit(f'ARRET HID-20: {e}; aucun retry automatique.')
