#!/usr/bin/env python3
"""Read-only process baseline for ATIV SmartPad Fusion (Linux)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

UNIT = 'ativ-smartpad.service'
HZ = os.sysconf('SC_CLK_TCK')


def main_pid():
    p = int(subprocess.check_output(['systemctl', 'show', '-p', 'MainPID', '--value', UNIT], text=True).strip())
    if p <= 0:
        raise RuntimeError('Service sans MainPID actif')
    return p


def fields(path):
    return dict(line.split(':', 1) for line in path.read_text().splitlines() if ':' in line)


def snapshot(pid):
    p = Path('/proc') / str(pid)
    cmd = (p / 'cmdline').read_bytes().split(b'\0')
    variants = {b'hid25-fusion-supervisor.py': 'Fusion HID-25', b'hid26b-efficiency-supervisor.py': 'Efficiency HID-26B', b'hid26cter-efficiency-supervisor.py': 'Efficiency HID-26C ter / v0.8', b'hid26cquinquies-efficiency-supervisor.py': 'Efficiency HID-26C quinquies / v0.8 / fast sysfs'}
    found = [variants[x.rsplit(b'/', 1)[-1]] for x in cmd[1:] if x.rsplit(b'/', 1)[-1] in variants]
    if len(found) != 1:
        raise RuntimeError('Processus actif non reconnu')
    stat = (p / 'stat').read_text().rsplit(')', 1)[1].split()
    status = fields(p / 'status')
    def val(k):
        return int(status[k].split()[0])
    try:
        pss = int(fields(p / 'smaps_rollup')['Pss'].split()[0])
    except (OSError, KeyError):
        pss = None
    mono = time.monotonic()
    boot = time.clock_gettime(time.CLOCK_BOOTTIME)
    return dict(variant=found[0], t=mono, suspend_offset=boot-mono, start=int(stat[19]),
                user=int(stat[11]), system=int(stat[12]), rss_kib=val('VmRSS'),
                peak_rss_kib=val('VmHWM'), pss_kib=pss,
                voluntary=val('voluntary_ctxt_switches'), involuntary=val('nonvoluntary_ctxt_switches'),
                threads=val('Threads'))


def measure(label, duration):
    instructions = {'idle': 'Ne touche plus au SmartPad. Laisse la tablette eveillee.',
                    'active': 'Deplace le curseur, scrolle et fais des gestes de facon continue, sans veille ni deconnexion.'}
    print(f'\n{label.upper()} : {instructions[label]}', flush=True)
    input('Appuie sur Entree lorsque tu es pret (depuis SSH de preference). ')
    pid = main_pid()
    a = snapshot(pid)
    print(f'Mesure en cours : {duration} s.', flush=True)
    time.sleep(duration)
    b = snapshot(pid)
    if main_pid() != pid or a['start'] != b['start'] or a['variant'] != b['variant']:
        raise RuntimeError('Processus remplace pendant la mesure : resultat invalide')
    if abs(b['suspend_offset']-a['suspend_offset']) > .5:
        raise RuntimeError('Suspension detectee pendant la mesure : resultat invalide')
    dt = b['t']-a['t']
    user = (b['user']-a['user'])/HZ
    system = (b['system']-a['system'])/HZ
    return dict(phase=label, variant=a['variant'], pid=pid, duration_s=round(dt,3), cpu_user_s=round(user,3), cpu_system_s=round(system,3), cpu_pct_one_logical_cpu=round(100*(user+system)/dt,3),
                voluntary_switches=b['voluntary']-a['voluntary'], involuntary_switches=b['involuntary']-a['involuntary'],
                switches_per_s=round((b['voluntary']-a['voluntary']+b['involuntary']-a['involuntary'])/dt,3),
                rss_start_kib=a['rss_kib'], rss_end_kib=b['rss_kib'], peak_rss_lifetime_kib=b['peak_rss_kib'], pss_start_kib=a['pss_kib'], pss_end_kib=b['pss_kib'], threads=b['threads'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seconds', type=int, default=60)
    args = ap.parse_args()
    if args.seconds < 10:
        ap.error('--seconds >= 10')
    print('HID-26 Efficiency | comparaison Fusion / Efficiency | lecture seule', flush=True)
    print('Dock connecte, service actif, protocole natif confirme ; meme alimentation et luminosite pour les deux phases.', flush=True)
    results = []
    for phase in ('idle','active'):
        result = measure(phase,args.seconds)
        results.append(result)
        print(json.dumps(result, indent=2),flush=True)
    print('\n# BILAN\n'+json.dumps(results,indent=2),flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError) as e:
        raise SystemExit('ERREUR: '+str(e))
