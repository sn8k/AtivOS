#!/usr/bin/env python3
"""HID-26D: read-only battery and optional package RAPL measurement.
No device opens, service changes, power settings changes or USB commands.
Battery power is whole-machine power; charge-based estimates are approximate.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time
import statistics
import os

SERVICE = 'ativ-smartpad.service'
FILES = {'fusion': 'hid25-fusion-supervisor.py',
         'efficiency': 'hid26cquinquies-efficiency-supervisor.py'}


def read(p):
    return p.read_text().strip()


def optional(p, cast=int):
    try:
        return cast(read(p))
    except (OSError, ValueError):
        return None


def service_pid():
    pid = int(subprocess.check_output(['systemctl', 'show', '-p', 'MainPID', '--value', SERVICE], text=True))
    if pid <= 0:
        raise RuntimeError('Service sans processus principal')
    return pid


def proc_stat(pid):
    # Strip comm including spaces, then field 3 is index 0.
    fields = read(Path(f'/proc/{pid}/stat')).rsplit(')', 1)[1].split()
    return (int(fields[19]), int(fields[11]), int(fields[12]))


def cpu_stat():
    f = read(Path('/proc/stat')).splitlines()[0].split()
    vals = list(map(int, f[1:9]))
    return sum(vals), vals[3] + vals[4]


def backlights():
    return {p.name: [optional(p/'brightness'), optional(p/'actual_brightness')]
            for p in Path('/sys/class/backlight').glob('*')}


def supplies():
    return {p.name: optional(p/'online') for p in Path('/sys/class/power_supply').glob('*')
            if (p/'online').exists()}


def package_zones():
    # Deduplicate symlinks. Do not sum package and its child domains.
    result = {}
    for p in Path('/sys/class/powercap').glob('intel-rapl:*'):
        name = optional(p/'name', str)
        if name and name.startswith('package-'):
            real = p.resolve()
            if optional(real/'energy_uj') is not None and (optional(real/'max_energy_range_uj') or 0) > 0:
                result[str(real)] = (name, optional(real/'max_energy_range_uj'))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('variant', choices=FILES)
    ap.add_argument('label')
    ap.add_argument('--seconds', type=int, default=300)
    ap.add_argument('--interval', type=int, default=15)
    a = ap.parse_args()
    if not (60 <= a.seconds <= 1800 and 5 <= a.interval <= 15 and a.seconds % a.interval == 0):
        ap.error('seconds 60..1800, interval 5..15, seconds multiple of interval')
    pid = service_pid()
    cmd = Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
    if not any(os.path.basename(os.fsdecode(c)) == FILES[a.variant] for c in cmd):
        raise RuntimeError(f'Variante inattendue: {cmd!r}')
    bats = [p for p in Path('/sys/class/power_supply').glob('*')
            if optional(p/'type', str) == 'Battery' and optional(p/'present') != 0]
    if len(bats) != 1:
        raise RuntimeError(f'Une batterie attendue, trouvees: {bats}')
    bat = bats[0]
    if optional(bat/'energy_now') is not None:
        field = 'energy_now'
    elif optional(bat/'charge_now') is not None and optional(bat/'voltage_now') is not None:
        field = 'charge_now'
    else:
        raise RuntimeError('Ni energy_now ni charge_now + voltage_now disponibles')
    zones = package_zones()
    tick = os.sysconf('SC_CLK_TCK')
    start_id = proc_stat(pid)[0]
    samples = []
    print(f'HID-26D Energy | {a.label} | {a.variant} | {bat.name} | {field} | {a.seconds} s', flush=True)
    print('Batterie debranchee du secteur, aucun contact, ecran et charge de fond constants.', flush=True)
    print('Mesure sans interaction. Ctrl+C pour annuler.', flush=True)
    t0 = time.monotonic()
    for i in range(a.seconds // a.interval + 1):
        deadline = t0 + i*a.interval
        time.sleep(max(0, deadline - time.monotonic()))
        t = time.monotonic()
        offset = time.clock_gettime(time.CLOCK_BOOTTIME) - t
        if read(bat/'status') != 'Discharging':
            raise RuntimeError('Batterie non dechargeante: mesure invalide')
        cap = optional(bat/'capacity')
        if cap is not None and cap <= 15:
            raise RuntimeError('Batterie <= 15 % : arret du test')
        ac = supplies()
        bl = backlights()
        ident, user, kernel = proc_stat(pid)
        if ident != start_id:
            raise RuntimeError('Processus remplace')
        val = int(read(bat/field))
        if val < 0:
            raise RuntimeError('Compteur batterie negatif')
        v = optional(bat/'voltage_now')
        p = optional(bat/'power_now')
        current = optional(bat/'current_now')
        if p is None and v is not None and current is not None:
            p = abs(v * current) / 1e6  # uW, product of uV and uA
        total, idle = cpu_stat()
        rapl = {path: optional(Path(path)/'energy_uj') for path in zones}
        s = dict(t=round(t-t0,3), counter=val, voltage_uV=v, power_uW=p,
                 capacity=cap, offset=offset, backlight=bl, supplies=ac,
                 cpu_user_ticks=user, cpu_system_ticks=kernel,
                 system_ticks=total, system_idle_ticks=idle, rapl=rapl)
        if samples:
            if abs(offset - samples[0]['offset']) > .5:
                raise RuntimeError('Suspension detectee: mesure invalide')
            if ac != samples[0]['supplies'] or bl != samples[0]['backlight']:
                raise RuntimeError('Alimentation ou luminosite modifiee: mesure invalide')
        samples.append(s)
    if service_pid() != pid:
        raise RuntimeError('Service redemarre: mesure invalide')
    f, l = samples[0], samples[-1]
    dt = l['t'] - f['t']
    drop = f['counter'] - l['counter']
    volt = [s['voltage_uV'] for s in samples if s['voltage_uV'] is not None]
    power = [s['power_uW']/1e6 for s in samples if s['power_uW'] is not None]
    wh = drop/1e6 if field == 'energy_now' else (drop/1e6*statistics.mean(volt)/1e6 if len(volt) == len(samples) else None)
    if drop < 0:
        raise RuntimeError('Compteur batterie en hausse pendant decharge: mesure invalide')
    package_w = {}
    for path, (name, rng) in zones.items():
        values = [s['rapl'][path] for s in samples]
        if all(x is not None and 0 <= x < rng for x in values):
            joules = sum((y-x) % rng for x,y in zip(values, values[1:]))/1e6
            package_w[name] = round(joules/dt,6)
    cpu_ticks = l['cpu_user_ticks'] + l['cpu_system_ticks'] - f['cpu_user_ticks'] - f['cpu_system_ticks']
    all_ticks = l['system_ticks'] - f['system_ticks']
    idle_ticks = l['system_idle_ticks'] - f['system_idle_ticks']
    result = dict(label=a.label, variant=a.variant, pid=pid, duration_s=dt,
                  battery=bat.name, counter_field=field, counter_start=f['counter'],
                  counter_end=l['counter'], counter_drop=drop,
                  capacity_start=f['capacity'], capacity_end=l['capacity'],
                  average_voltage_uV=round(statistics.mean(volt)) if volt else None,
                  battery_Wh=round(wh,6) if wh is not None else None,
                  battery_mean_W=round(wh*3600/dt,6) if wh is not None else None,
                  battery_power_samples_median_W=round(statistics.median(power),6) if power else None,
                  package_rapl_mean_W=package_w,
                  service_cpu_s=round(cpu_ticks/tick,4),
                  service_cpu_pct_one_logical=round(cpu_ticks/tick/dt*100,4),
                  system_busy_pct=round(100*(1-idle_ticks/all_ticks),3) if all_ticks > 0 else None,
                  backlight=f['backlight'], supplies=f['supplies'],
                  counter_samples=[s['counter'] for s in samples],
                  power_samples_W=[round(s['power_uW']/1e6,6) if s['power_uW'] is not None else None for s in samples])
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print('ENERGY OK | aucune modification du service')


if __name__ == '__main__':
    main()
