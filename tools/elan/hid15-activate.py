#!/usr/bin/env python3
"""ATIV OS HID-15: guarded, interactive native-mode activation for ELAN 0740 rev 0178.
No uinput, driver detach, reset, firmware flash or installation. Root required.
"""
import argparse
import ctypes as C
import fcntl
import os
from pathlib import Path
import select
import signal
import stat
import time

class USBControl(C.Structure):
    _fields_ = [('bRequestType', C.c_uint8), ('bRequest', C.c_uint8),
                ('wValue', C.c_uint16), ('wIndex', C.c_uint16),
                ('wLength', C.c_uint16), ('timeout', C.c_uint32),
                ('data', C.c_void_p)]

USBDEVFS_CONTROL = (3 << 30) | (C.sizeof(USBControl) << 16) | (ord('U') << 8)
IDENTITY = ('04f3', '0740', '0178')


def read(p):
    return p.read_text().strip()


def identify():
    hits = []
    for h in Path('/sys/bus/hid/devices').glob('*:04F3:0740.*'):
        h = h.resolve(strict=True)
        if not any(s.startswith('HID_PHYS=') and s.endswith('/input1')
                   for s in read(h/'uevent').splitlines()):
            continue
        for p in h.parents:
            if not (p/'idVendor').is_file():
                continue
            if tuple(read(p/n) for n in ('idVendor','idProduct','bcdDevice')) == IDENTITY:
                for r in (h/'hidraw').glob('hidraw*'):
                    hits.append((p, r.resolve(strict=True)))
            break
    if len(hits) != 1:
        raise RuntimeError('SmartPad exact absent ou ambigu')
    p, r = hits[0]
    bus, dev = (int(read(p/n)) for n in ('busnum','devnum'))
    return p, r, Path(f'/dev/bus/usb/{bus:03d}/{dev:03d}'), Path('/dev')/r.name


def check_node(fd, sysfs):
    s = os.fstat(fd)
    expected = tuple(map(int, read(sysfs/'dev').split(':')))
    if not stat.S_ISCHR(s.st_mode) or (os.major(s.st_rdev), os.minor(s.st_rdev)) != expected:
        raise RuntimeError('Identite du noeud modifiee')


def classify(b):
    if not b:
        raise RuntimeError('HID deconnecte')
    if b[0] == 1:
        if len(b) != 6: raise RuntimeError('Longueur souris inattendue')
        return 'mouse'
    if b[0] in (0x81, 0x82, 0x83):
        if len(b) != 8: raise RuntimeError('Longueur native inattendue')
        return 'native'
    return None


def observe(fd, seconds=15):
    end = time.monotonic() + seconds
    seen = set()
    count = 0
    while time.monotonic() < end:
        if not select.select([fd], [], [], min(.2, max(0,end-time.monotonic())))[0]:
            continue
        try: b = os.read(fd,256)
        except BlockingIOError: continue
        mode = classify(b)
        if mode is None: continue
        seen.add(mode); count += 1
        if len(seen) > 1: raise RuntimeError('Rapports natifs et souris melanges')
        if count >= 3:
            print('Mode observe :', mode, '| 3 rapports concordants', flush=True)
            return mode
    raise RuntimeError('Mode non confirme : aucun changement automatique')


def activate(command):
    if command(0x06, size=3) != b'\x3c\x03\x00':
        raise RuntimeError('Signature non reconnue; aucune configuration envoyee')
    def ack(req, value=0, index=0):
        if command(req,value,index) != b'\x01':
            raise RuntimeError(f'ACK inattendu pour {req:02x}')
    try:
        ack(0x08)
        ack(0x04,0x0700,0x0100)
    except BaseException:
        # Known closing command, once only. No speculative recovery/reset.
        try: ack(0x07)
        except BaseException as e: print('Fermeture de sequence non confirmee:',e,flush=True)
        raise
    ack(0x07)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--probe-only',action='store_true',help='observe only; no USB control transfers')
    a=p.parse_args()
    if os.geteuid()!=0: raise RuntimeError('Executer en root')
    lock=os.open('/run/lock/ativ-elan0740-activation.lock',os.O_CREAT|os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        target=identify(); p,r,usbpath,rawpath=target
        print('USB:',usbpath,'HID:',rawpath,flush=True)
        hid=os.open(rawpath,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
        try:
            check_node(hid,r)
            print('Bouge un doigt maintenant (15 s maximum).',flush=True)
            mode=observe(hid)
            if mode=='native':
                print('Deja natif : aucune commande USB envoyee.',flush=True); return 0
            if a.probe_only:
                print('Mode souris confirme; lecture seule.',flush=True); return 0
            print('Retire les doigts. Appuie sur Entree pour activer le mode natif.',flush=True)
            input()
            if identify()!=target: raise RuntimeError('Peripherique modifie depuis la detection')
            check_node(hid,r)
            usb=os.open(usbpath,os.O_RDWR|os.O_CLOEXEC)
            try:
                check_node(usb,p)
                libc=C.CDLL(None,use_errno=True)
                libc.ioctl.argtypes=[C.c_int,C.c_ulong,C.c_void_p]; libc.ioctl.restype=C.c_int
                def command(req,value=0,index=0,size=1):
                    if identify()!=target: raise RuntimeError('Peripherique modifie')
                    check_node(usb,p); check_node(hid,r)
                    time.sleep(.1)
                    b=(C.c_uint8*size)()
                    c=USBControl(0xC1,req,value,index,size,1000,C.addressof(b))
                    n=libc.ioctl(usb,USBDEVFS_CONTROL,C.byref(c))
                    if n<0:
                        e=C.get_errno(); raise OSError(e,os.strerror(e))
                    out=bytes(b[:n]); print(f'C1 {req:02X} {value:04X} {index:04X} -> {out.hex(" ")}',flush=True)
                    time.sleep(.1); return out
                activate(command)
                # Drop mouse reports queued before/during activation; bound the drain.
                for _ in range(512):
                    if not select.select([hid],[],[],0)[0]: break
                    if not os.read(hid,256): raise RuntimeError('HID deconnecte')
                else: raise RuntimeError('File HID non vide apres 512 rapports')
                print('Bouge de nouveau un doigt pour confirmer (15 s).',flush=True)
                if observe(hid)!='native': raise RuntimeError('Activation non confirmee : mode souris')
                print('ACTIVATION CONFIRMEE. Aucun pilote virtuel cree.',flush=True)
            finally: os.close(usb)
        finally: os.close(hid)
    finally: os.close(lock)
    return 0

if __name__=='__main__':
    def halt(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,halt)
    try: raise SystemExit(main())
    except (OSError,RuntimeError,EOFError,KeyboardInterrupt) as e:
        raise SystemExit(f'ARRET : {e!s}. Ne pas relancer en boucle; verifier le mode.')
