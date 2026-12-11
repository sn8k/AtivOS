#!/usr/bin/env python3
"""ATIV OS HID-26C v0.8 experimental (processing candidate) — five-contact MT type B clickpad.
Read-only hidraw, temporary uinput device, no USB activation or installation.
--replay LOG: offline validation, no access to devices. No invented anchors.
"""
import argparse
from collections import Counter
import fcntl
import os
from pathlib import Path
import re
import select
import signal
import struct
import sys
import time

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
BTN_LEFT, BTN_TOOL_FINGER, BTN_TOUCH, BTN_TOOL_DOUBLETAP, BTN_TOOL_TRIPLETAP = 0x110, 0x145, 0x14a, 0x14d, 0x14e
ABS_X, ABS_Y, SLOT, MX, MY, TRACK = 0, 1, 0x2f, 0x35, 0x36, 0x39
NAME = 'ATIV ELAN 0740 Experimental Touchpad'
# The exact reference controller has demonstrated five distinct contacts.
SLOT_COUNT = 5
# HID-21 reports geometry 2660 x 1400; allow the boundary itself
# because dimension vs inclusive maximum is not fully established.
NATIVE_MAX_X, NATIVE_MAX_Y = 2660, 1400
BTN_TOOL_QUADTAP, BTN_TOOL_QUINTTAP = 0x14f, 0x148
TOOLS = (BTN_TOOL_FINGER, BTN_TOOL_DOUBLETAP, BTN_TOOL_TRIPLETAP,
         BTN_TOOL_QUADTAP, BTN_TOOL_QUINTTAP)
KEYS = (BTN_TOUCH, *TOOLS, BTN_LEFT)
FRAME_STATS = tuple(f'frames_{n}_contacts' for n in range(SLOT_COUNT+1))
EVENT_STRUCT = struct.Struct('@llHHi')
ABS_IDS = {0x31 + 0x20*s:s for s in range(SLOT_COUNT)}
REL_FIRST = {0x20 + 0x20*s:s for s in range(SLOT_COUNT)}
REL_SECOND = {0x32 + 0x20*s:s for s in range(SLOT_COUNT)}

def signed(b): return b if b < 128 else b-256

def find_hid():
    hits = []
    for h in Path('/sys/bus/hid/devices').glob('*:04F3:0740.*'):
        if not any(x.startswith('HID_PHYS=') and x.endswith('/input1')
                   for x in (h/'uevent').read_text().splitlines()): continue
        for p in h.resolve().parents:
            if not (p/'idVendor').is_file(): continue
            if tuple((p/n).read_text().strip() for n in ('idVendor','idProduct','bcdDevice')) == ('04f3','0740','0178'):
                hits.extend(Path('/dev')/r.name for r in (h/'hidraw').glob('hidraw*'))
            break
    if len(hits)!=1: raise RuntimeError('SmartPad 0740 rev 0178 interface 1 absent ou ambigu')
    return hits[0]

class Decoder:
    def __init__(self, emit, a):
        self.emit, self.a = emit, a
        self.mask = None
        self.pos = {}
        self.published = {}
        self.tracking = {}
        self.next_id = 0
        self.keys = dict.fromkeys(KEYS, 0)
        self.button = False
        self.await_abs = False
        self.stats = Counter()
        self.errors = []
        self.blocked = False

    def frame(self, desired):
        # Same EVDEV order and tracking semantics as Integrity v0.7.
        positions = {}
        max_x, max_y = self.a.max_x, self.a.max_y
        for s in desired:
            x, y = self.pos[s]
            if not (0 <= x <= max_x and 0 <= y <= max_y):
                x, y = min(max_x, max(0, x)), min(max_y, max(0, y))
                self.stats['clipped_contact_frames'] += 1
            positions[s] = (x, max_y-y)
        n = len(positions)
        keys = self.keys
        e = []
        touch = int(n > 0)
        if keys[BTN_TOUCH] != touch:
            e.append((EV_KEY, BTN_TOUCH, touch))
            keys[BTN_TOUCH] = touch
        tool = TOOLS[n-1] if n else None
        # Clear previous tool count before asserting the new count.
        for k in TOOLS:
            if k != tool and keys[k]:
                e.append((EV_KEY, k, 0))
                keys[k] = 0
        if tool is not None and not keys[tool]:
            e.append((EV_KEY, tool, 1))
            keys[tool] = 1
        published, tracking = self.published, self.tracking
        for s in sorted(published.keys()-positions.keys()):
            e.extend([(EV_ABS,SLOT,s),(EV_ABS,TRACK,-1)])
            tracking.pop(s)
        for s,p in sorted(positions.items()):
            if s not in published:
                self.next_id = self.next_id%65535+1
                tracking[s] = self.next_id
                e.extend([(EV_ABS,SLOT,s),(EV_ABS,TRACK,self.next_id),(EV_ABS,MX,p[0]),(EV_ABS,MY,p[1])])
            elif published[s] != p:
                e.extend([(EV_ABS,SLOT,s),(EV_ABS,MX,p[0]),(EV_ABS,MY,p[1])])
        if positions:
            s = min(positions, key=tracking.__getitem__)
            x,y = positions[s]
            e.extend([(EV_ABS,ABS_X,x),(EV_ABS,ABS_Y,y)])
        button = int(self.button and n > 0)
        if keys[BTN_LEFT] != button:
            e.append((EV_KEY,BTN_LEFT,button))
            keys[BTN_LEFT] = button
        self.published = positions
        if e:
            self.emit(e)
            self.stats['frames'] += 1
            self.stats[FRAME_STATS[n]] += 1

    def reset(self):
        self.button=False; self.frame([]); self.mask=None
        self.pos.clear(); self.await_abs=False; self.blocked=False

    def feed(self,b):
        if not b: raise RuntimeError('HID deconnecte')
        rid=b[0]
        if rid==1: raise RuntimeError('Retour au mode souris: arret')
        if rid not in (0x81,0x82,0x83): return
        if len(b)!=8: raise RuntimeError('Longueur de rapport inattendue')
        self.stats[f'ID_{rid:02x}']+=1
        if rid==0x81:
            m=b[2]
            if m not in range(1 << SLOT_COUNT): self.reset(); self.stats['unknown_mask']+=1; return
            if m==0:
                self.reset(); self.mask=0; return
            if self.mask!=m:
                old=self.mask or 0
                # If an anchor was pending, a removed/re-added slot must not
                # retain a stale tracking ID. Release the old published slot first.
                readded=[s for s in self.published if m&(1<<s) and not old&(1<<s)]
                if readded:
                    hold=self.button; self.button=False
                    self.frame([s for s in self.published if s in self.pos and s not in readded])
                    self.button=hold
                self.pos={s:p for s,p in self.pos.items() if old&m&(1<<s)}
                self.await_abs=m.bit_count()==1
                self.mask=m
                if m.bit_count()==1: self.blocked=False
                self.stats['mask_transitions']+=1
                # Delay the frame until the next absolute anchor; no stale survivor jump.
            return
        if self.mask is None or self.mask==0:
            self.stats['unsynced_reports']+=1; return
        active=[s for s in range(SLOT_COUNT) if self.mask&(1<<s)]
        self.button=bool(b[1]&1)
        if rid==0x82:
            s=ABS_IDS.get(b[4])
            if s not in active:
                self.stats['unexpected_anchor']+=1; return
            p=(((b[2]&15)<<8)|b[3],((b[5]&15)<<8)|b[6])
            # Do not publish impossible absolute anchors or integrate from them.
            # Keep the hardware mask, but release all tracking IDs and wait for
            # fresh anchors. Relative packets cannot repair a missing anchor.
            # Native bounds are independent of user output calibration.
            if p[0] > NATIVE_MAX_X or p[1] > NATIVE_MAX_Y:
                self.stats['invalid_absolute_anchors'] += 1
                self.button = False
                self.frame([])
                self.pos.clear()
                self.await_abs = False
                self.blocked = True
                return
            if self.await_abs and s in self.pos:
                dx=p[0]-self.pos[s][0]; dy=p[1]-self.pos[s][1]
                self.errors.append((dx,dy))
                # A large correction can make libinput move the cursor abruptly.
                # End the old tracking session rather than introduce a fake motion.
                if max(abs(dx),abs(dy))>self.a.reanchor_limit:
                    self.stats['large_reanchors']+=1
                    hold=self.button; self.button=False; self.frame([]); self.button=hold
            self.pos[s]=p; self.await_abs=False
        elif rid==0x83:
            if len(active)<2:
                self.stats['unexpected_relative']+=1; return
            if not all(s in self.pos for s in active):
                self.stats['relative_without_anchors']+=1
                if not self.blocked:
                    self.frame([]); self.blocked=True
                return
            # First pair identifies its slot in b1[7:5]; second in b4.
            # Four/five contacts also use varying pairs; do not assume a fixed cycle.
            s1=REL_FIRST.get(b[1]&0xe0)
            s2=REL_SECOND.get(b[4])
            if s1 not in active or s2 not in active or s1==s2:
                self.stats['invalid_relative_pair']+=1
                self.reset(); return
            # ETD.sys 0x15177..0x15249: b1 bit 4 selects x5 for both pairs.
            scale = 5 if b[1] & 0x10 else 1
            if scale == 5: self.stats["scaled_relative_reports"] += 1
            for s,i in ((s1,2),(s2,5)):
                x,y=self.pos[s]; self.pos[s]=(x+scale*signed(b[i]),y+scale*signed(b[i+1]))
        if all(s in self.pos for s in active):
            self.blocked=False; self.frame(active)
        else:
            self.stats['waiting_for_anchor']+=1


def iow(n,size): return (1<<30)|(size<<16)|(ord('U')<<8)|n
class UInput:
    def __init__(self,a):
        p=next((x for x in ('/dev/uinput','/dev/input/uinput') if os.path.exists(x)),None)
        if not p: raise RuntimeError('/dev/uinput absent: modprobe uinput')
        self.fd=os.open(p,os.O_WRONLY|os.O_CLOEXEC); self.created=False
        try:
            for v in (EV_KEY,EV_ABS): fcntl.ioctl(self.fd,iow(100,4),v)
            for v in KEYS: fcntl.ioctl(self.fd,iow(101,4),v)
            for v in (0,2): fcntl.ioctl(self.fd,iow(110,4),v) # POINTER, BUTTONPAD
            rx=max(1,round(a.max_x/a.width)); ry=max(1,round(a.max_y/a.height))
            axes={ABS_X:(0,a.max_x,rx),ABS_Y:(0,a.max_y,ry),MX:(0,a.max_x,rx),MY:(0,a.max_y,ry),SLOT:(0,SLOT_COUNT-1,0),TRACK:(0,65535,0)}
            for c,(lo,hi,res) in axes.items():
                fcntl.ioctl(self.fd,iow(103,4),c)
                setup=struct.pack('=H2xiiiiii',c,0,lo,hi,0,0,res)
                fcntl.ioctl(self.fd,iow(4,len(setup)),setup)
            setup=struct.pack('=HHHH80sI',6,0x04f3,0x0740,7,NAME.encode(),0)
            fcntl.ioctl(self.fd,iow(3,len(setup)),setup)
            fcntl.ioctl(self.fd,(ord('U')<<8)|1); self.created=True
            print(f'Peripherique virtuel : {NAME} | resolution {rx} x {ry} unites/mm',flush=True)
            time.sleep(1)
        except BaseException:
            self.close(); raise
    def emit(self,e):
        data=b''.join(EVENT_STRUCT.pack(0,0,t,c,v) for t,c,v in [*e,(EV_SYN,0,0)])
        if os.write(self.fd,data)!=len(data): raise OSError('Ecriture uinput incomplete')
    def close(self):
        try:
            if self.created: fcntl.ioctl(self.fd,(ord('U')<<8)|2)
        finally: os.close(self.fd)


def report(d):
    print('Statistiques:',dict(d.stats),flush=True)
    print('Corrections absolues N->1 (dx,dy):',d.errors,flush=True)


def replay(a):
    # Model evdev state and check tracking IDs, slot bounds, contact counts, coordinates.
    slots={}; keys=dict.fromkeys(KEYS,0); selected=0
    def emit(e):
        nonlocal selected
        for t,c,v in e:
            if t==EV_KEY: keys[c]=v
            elif c==SLOT: assert 0<=v<SLOT_COUNT; selected=v
            elif c==TRACK:
                if v==-1: assert selected in slots; del slots[selected]
                else: assert selected not in slots; slots[selected]=[v,None,None]
            elif c in (MX,MY):
                assert selected in slots; assert 0<=v<=(a.max_x if c==MX else a.max_y)
                slots[selected][1 if c==MX else 2]=v
        n=len(slots)
        assert len({s[0] for s in slots.values()})==n
        assert all(None not in s for s in slots.values())
        assert (keys[BTN_TOUCH],*(keys[k] for k in TOOLS))==(int(n>0),*(int(n==i) for i in range(1,SLOT_COUNT+1)))
        assert not keys[BTN_LEFT] or n>0
    d=Decoder(emit,a)
    for l in Path(a.replay).read_text().splitlines():
        if re.fullmatch(r'\d+\.\d+ (?:[0-9a-fA-F]{2} ?)+',l.strip()):
            d.feed(bytes.fromhex(l.strip().split(' ',1)[1]))
    d.reset(); assert not slots and not any(keys.values()); report(d)
    print('REPLAY OK : invariants evdev verifies, aucun peripherique ouvert.')


def live(a):
    stop=False
    def halt(*_):
        nonlocal stop; stop=True
    signal.signal(signal.SIGINT,halt); signal.signal(signal.SIGTERM,halt)
    path=find_hid(); print('SmartPad:',path,'| Bouge un doigt pour confirmer le mode natif.',flush=True)
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC); ui=d=None
    try:
        end=time.monotonic()+15; confirmed=False
        while not stop and time.monotonic()<end:
            if not select.select([fd],[],[],.2)[0]: continue
            b=os.read(fd,256)
            if not b or b[0]==1: raise RuntimeError('HID absent ou mode souris: activer HID-05 d abord')
            if len(b)==8 and b[0] in (0x81,0x82,0x83): confirmed=True; break
        if stop:return
        if not confirmed:raise RuntimeError('Aucun rapport natif en 15 secondes')
        ui=UInput(a); d=Decoder(ui.emit,a)
        for _ in range(512):
            if not select.select([fd],[],[],0)[0]: break
            b=os.read(fd,256)
            if not b or b[0]==1: raise RuntimeError('HID deconnecte ou mode souris')
        print('ACTIF - retire tous les doigts puis repose-les. Ctrl+C pour arreter.',flush=True)
        last=time.monotonic()
        while not stop:
            if select.select([fd],[],[],.2)[0]:
                try:b=os.read(fd,256)
                except BlockingIOError:continue
                d.feed(b)
                if b and b[0] in (0x81,0x82,0x83):last=time.monotonic()
            elif d.mask and time.monotonic()-last>1.0:
                # Native reports are periodic during contact in both recordings.
                d.stats['watchdog_resets']+=1; d.reset()
    finally:
        try:
            if d:
                try:d.reset()
                finally:report(d)
        finally:
            try:
                if ui:ui.close()
            finally:os.close(fd)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replay'); p.add_argument('--max-x',type=int,default=2659); p.add_argument('--max-y',type=int,default=1399)
    p.add_argument('--width',type=float,default=86); p.add_argument('--height',type=float,default=50)
    p.add_argument('--reanchor-limit',type=int,default=100)
    a=p.parse_args()
    if not (1<=a.max_x<=4095 and 1<=a.max_y<=4095 and 10<=a.width<=300 and 10<=a.height<=300 and 1<=a.reanchor_limit<=1000):p.error('Calibration hors limites')
    try:
        if a.replay:replay(a)
        else:
            if os.geteuid()!=0: raise RuntimeError('Executer en root')
            lock=os.open('/run/lock/ativ-elan0740-activation.lock',os.O_CREAT|os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW,0o600)
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                for node in Path('/sys/class/input').glob('event*'):
                    try: name=(node/'device/name').read_text().strip()
                    except OSError: continue
                    if name in (NAME,'ATIV ELAN 0740 Experimental Mouse'):
                        raise RuntimeError('Arreter les prototypes ATIV actifs')
                live(a)
            finally: os.close(lock)
    except (OSError,RuntimeError) as e:
        print('ERREUR:',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
