#!/usr/bin/env python3
"""HID-10: calibration relative/absolute ELAN 0740. Read-only, no uinput or USB control."""
import argparse
from collections import Counter
from pathlib import Path
import os
import select
import time


def find_hid():
    hits = []
    for h in Path('/sys/bus/hid/devices').glob('*:04F3:0740.*'):
        lines = (h / 'uevent').read_text().splitlines()
        if not any(x.startswith('HID_PHYS=') and x.endswith('/input1') for x in lines):
            continue
        for p in h.resolve().parents:
            if not (p / 'idVendor').is_file():
                continue
            if tuple((p / n).read_text().strip() for n in ('idVendor','idProduct','bcdDevice')) == ('04f3','0740','0178'):
                hits.extend(Path('/dev') / r.name for r in (h / 'hidraw').glob('hidraw*'))
            break
    if len(hits) != 1:
        raise RuntimeError('SmartPad 0740 rev 0178 interface 1 absent ou ambigu')
    return hits[0]

# Keep the same contacts down across steps 01-05, 07-11.
steps = [
 ('A00', 'Retire tous les doigts', 3),
 ('A01', 'Pose INDEX GAUCHE au tiers gauche, mi-hauteur. Ne bouge plus.', 4),
 ('A02', 'Ajoute INDEX DROIT au tiers droit, meme hauteur. Garde les deux fixes.', 4),
 ('A03', 'GAUCHE seul : glisse vers la droite d environ 1 cm. DROIT fixe.', 5),
 ('A04', 'Souleve DROIT seulement. GAUCHE reste a sa nouvelle position.', 4),
 ('A05', 'GAUCHE reste immobile. Puis attends le signal suivant.', 3),
 ('A06', 'Retire tous les doigts', 3),
 ('B01', 'Pose INDEX DROIT au tiers droit, mi-hauteur. Ne bouge plus.', 4),
 ('B02', 'Ajoute INDEX GAUCHE au tiers gauche. Garde les deux fixes.', 4),
 ('B03', 'DROIT seul : glisse vers le haut d environ 1 cm. GAUCHE fixe.', 5),
 ('B04', 'Souleve GAUCHE seulement. DROIT reste a sa nouvelle position.', 4),
 ('B05', 'DROIT reste immobile. Puis attends le signal suivant.', 3),
 ('B06', 'Retire tous les doigts', 3),
 ('C01', 'Pose deux doigts cote a cote, separes de 2 a 3 cm. Immobiles.', 4),
 ('C02', 'Rapproche les deux doigts horizontalement UNE fois, sans les lever.', 4),
 ('C03', 'Garde les deux doigts immobiles.', 3),
 ('C04', 'Ecarte les deux doigts horizontalement UNE fois, sans les lever.', 4),
 ('C05', 'Retire tous les doigts', 3),
]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=Path(__file__).with_name('HID-10.log'))
    a = p.parse_args()
    h = find_hid()
    fd = os.open(h, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        with a.output.open('x', encoding='utf-8', buffering=1) as log:
            print('# HID-10', h, file=log)
            print('SmartPad:', h, '| Fichier:', a.output, flush=True)
            print('Lis chaque consigne puis effectue le geste. Pas de clic physique.', flush=True)
            origin = time.monotonic()
            for name, prompt, duration in steps:
                print(f'\n{name} ({duration}s) : {prompt}', flush=True)
                print(f'\n=== {name} | {prompt} ===', file=log)
                end = time.monotonic() + duration
                count = Counter()
                while time.monotonic() < end:
                    if not select.select([fd], [], [], min(.1, max(0,end-time.monotonic())))[0]:
                        continue
                    try:
                        b = os.read(fd, 256)
                    except BlockingIOError:
                        continue
                    if not b:
                        raise RuntimeError('HID deconnecte')
                    if b[0] == 1:
                        raise RuntimeError('Mode souris detecte: aucune reactivation automatique')
                    if b[0] not in (0x81,0x82,0x83):
                        continue
                    if len(b) != 8:
                        raise RuntimeError('Rapport natif de taille inattendue')
                    count[b[0]] += 1
                    print(f'{time.monotonic()-origin:.6f} {b.hex(" ")}', file=log)
                print('#', ' '.join(f'{k:02x}={v}' for k,v in sorted(count.items())), file=log)
                print('Rapports:', dict((hex(k),v) for k,v in sorted(count.items())), flush=True)
            print('\nCapture terminee :', a.output, flush=True)
    finally:
        os.close(fd)

if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError) as e:
        raise SystemExit('ERREUR: '+str(e))
    except KeyboardInterrupt:
        raise SystemExit('Capture interrompue ; fichier partiel conserve.')
