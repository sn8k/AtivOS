#!/usr/bin/env python3
"""Offline comparison v0.7/v0.8. No USB, hidraw or uinput device opened."""
import argparse
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import time

HERE = Path(__file__).resolve().parent

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE/file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

bench = load('bench', 'hid26c-processing-bench.py')
old = load('v07', 'hid24quinquies-smartpad-v07.py')
new = load('v08', 'hid26c-smartpad-v08.py')


def state(d):
    return {k:v for k,v in vars(d).items() if k not in ('a','emit')}


def compare(reports, digest):
    frames = [[], []]
    ds = [m.Decoder(lambda e, i=i: frames[i].append(tuple(e)), bench.GEOMETRY)
          for i,m in enumerate((old,new))]
    ui = [m.UInput.__new__(m.UInput) for m in (old,new)]
    for u in ui: u.fd = -1
    count = 0
    real_write = os.write
    def encoded(u, e):
        output = []
        def capture(fd, data):
            if fd != -1: raise AssertionError('unexpected fd')
            output.append(bytes(data)); return len(data)
        try:
            os.write = capture
            u.emit(e)
        finally:
            os.write = real_write
        if len(output) != 1: raise AssertionError('unexpected write count')
        return output[0]
    for i,b in enumerate([*reports, None]):
        for d in ds:
            if b is None: d.reset()
            else: d.feed(b)
        if frames[0] != frames[1] or state(ds[0]) != state(ds[1]):
            raise AssertionError(f'Divergence report {i+1}: {b!r}')
        for e in frames[0]:
            a,c = encoded(ui[0], e),encoded(ui[1], e)
            if a != c: raise AssertionError(f'Divergence binaire report {i+1}')
            digest.update(a); count += 1
        for f in frames: f.clear()
    return count


def synthetic():
    # Deterministic stress of valid masks, all slots, relative packets, clipping,
    # invalid anchors, rapid releases, and invalid relative pair recovery.
    rng=random.Random(740)
    out=[]
    for _ in range(500):
        m=rng.randrange(1,32)
        out.append(bytes([0x81,4,m,0,16,0,0,0]))
        active=[s for s in range(5) if m&(1<<s)]
        for s in active:
            x,y=rng.randrange(2700),rng.randrange(1450)
            out.append(bytes([0x82,4|rng.randrange(2),x>>8,x&255,0x31+32*s,y>>8,y&255,0]))
        if len(active)>1:
            for i in range(10):
                s,t=rng.sample(active,2)
                out.append(bytes([0x83,0x20+32*s+(16 if i%2 else 0)+rng.randrange(2),rng.randrange(256),rng.randrange(256),0x32+32*t,rng.randrange(256),rng.randrange(256),0]))
        out.append(bytes([0x81,4,0,0,16,0,0,0]))
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('captures',nargs='+',type=Path)
    ap.add_argument('--rounds',type=int,default=5)
    a=ap.parse_args()
    if not 3<=a.rounds<=15: ap.error('--rounds 3..15')
    paths=sorted(set(p.resolve() for p in a.captures))
    captures=[bench.read_capture(p) for p in paths]
    digest=hashlib.sha256(); nf=0
    for p,r in zip(paths,captures):
        n=compare(r,digest); nf+=n
        print(json.dumps(dict(capture=p.name,reports=len(r),frames=n,equal=True)),flush=True)
    print(json.dumps(dict(reports=sum(map(len,captures)),frames=nf,encoded_sha256=digest.hexdigest(),identical=True)),flush=True)
    syn=synthetic(); print(json.dumps(dict(synthetic_reports=len(syn),frames=compare(syn,hashlib.sha256()),equal=True)),flush=True)
    fd=os.open('/dev/null',os.O_WRONLY|os.O_CLOEXEC)
    try:
        u=[]
        for m in (old,new):
            x=m.UInput.__new__(m.UInput);x.fd=fd;u.append(x)
        cases={}
        for label,m,x in zip(('v07','v08'),(old,new),u):
            cases[label+'_decode']=lambda m=m:bench.run_decoder(m,captures,lambda e:None)
            cases[label+'_decode_emit']=lambda m=m,x=x:bench.run_decoder(m,captures,x.emit)
        bench.measure(cases,a.rounds,{k:(sum(map(len,captures)),'report') for k in cases})
    finally: os.close(fd)
    print('COMPARE OK | service inchange',flush=True)

if __name__=='__main__':main()
