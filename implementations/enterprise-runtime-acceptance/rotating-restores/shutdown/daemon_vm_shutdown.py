#!/usr/bin/python3
"""Graceful Forge guest shutdown. Never powers off a physical host."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

BASE = Path('/var/lib/daemon/vm-shutdown')
STATE = BASE / 'state.json'
UNIT = 'daemon-vm-shutdown'
SCRIPT = '/usr/local/sbin/daemon-vm-shutdown'
NODE = 'forge-01'
# Applications first; logging remains available late; operator/controller last.
LATE = {532: 0, 531: 1, 529: 2, 501: 60, 525: 70, 100: 75,
        522: 80, 521: 85, 523: 90, 540: 100}

def run(args, timeout=45):
    p = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError('Command failed: ' + ' '.join(args[:5]) + '\n' + p.stderr[-600:])
    return p.stdout

def api(path, *args):
    return json.loads(run(['pvesh', 'get', path, *args, '--output-format', 'json']))

def guests():
    return [v for v in api('/cluster/resources', '--type', 'vm')
            if v.get('node') == NODE and v.get('type') in ('qemu', 'lxc')]

def order(items):
    return sorted(items, key=lambda v: (LATE.get(int(v['vmid']), 30), int(v['vmid'])))

def save(state):
    state['updated_at'] = time.strftime('%Y-%m-%d %H:%M:%S %z')
    p = BASE / 'state.tmp'
    p.write_text(json.dumps(state, indent=2) + '\n')
    p.chmod(0o600)
    os.replace(p, STATE)

def read_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}

def active_units():
    units = run(['systemctl', 'list-units', '--type=timer', '--state=active',
                 '--no-legend', '--plain']).splitlines()
    result = [line.split()[0] for line in units if line.strip()]
    for name in ('pvescheduler.service', 'cron.service'):
        if run(['systemctl', 'show', name, '-p', 'ActiveState', '--value']).strip() == 'active':
            result.append(name)
    return result

def preflight():
    if socket.gethostname().split('.')[0].lower() != NODE:
        raise RuntimeError('This script must run directly on Forge-01.')
    if api('/cluster/ha/resources'):
        raise RuntimeError('HA-managed resources exist; review HA maintenance before shutdown.')
    tasks = api('/nodes/' + NODE + '/tasks', '--source', 'active')
    if tasks:
        raise RuntimeError('Active Proxmox tasks: ' + ', '.join(t.get('type', 'unknown') for t in tasks))
    services = run(['systemctl', 'list-units', '--type=service', '--state=running,activating',
                    '--plain', '--no-legend'])
    blockers = ('replica', 'restore-verification', 'enterprise-restore', 'native-copy', 'rocky10-backup',
                'apt-daily', 'dpkg', 'vzdump', 'sandbox-maintenance')
    busy = [s.split()[0] for s in services.splitlines()
            if any(b in s.split()[0] for b in blockers)]
    # Catch manually launched backup, copy, and package operations as well.
    names = run(['ps', '-eo', 'comm=']).splitlines()
    busy += [n.strip() for n in names if n.strip() in
             ('vzdump', 'vma', 'rsync', 'apt', 'apt-get', 'dpkg', 'proxmox-backup-client')]
    if busy:
        raise RuntimeError('Maintenance still active: ' + ', '.join(sorted(set(busy))))
    items = [v for v in guests() if v.get('status') != 'stopped']
    for v in items:
        if v.get('status') != 'running':
            raise RuntimeError('Unexpected guest state: ' + str(v['vmid']) + ' ' + v.get('status', '?'))
        cfg = api('/nodes/' + NODE + '/' + v['type'] + '/' + str(v['vmid']) + '/config')
        if cfg.get('lock'):
            raise RuntimeError('Guest locked: ' + str(v['vmid']) + ' ' + cfg['lock'])
    return order(items)

def status():
    s = read_state()
    print('Phase:', s.get('phase', 'not run'))
    print('Updated:', s.get('updated_at', 'never'))
    if s.get('error'):
        print('STOPPED:', s['error'])
    print('Schedules held:', ', '.join(s.get('held_units', [])) or 'none')
    remaining = [v for v in guests() if v.get('status') != 'stopped']
    print('Guests still active:', ', '.join(v.get('name', str(v['vmid'])) for v in remaining) or 'none')
    print('Forge and both NAS hosts are not powered off by this script.')

def worker(timeout):
    BASE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (BASE / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = read_state()
        if old.get('held_units'):
            raise RuntimeError('A previous run holds schedules; inspect --status and restore with --resume-schedules first.')
        plan = preflight()
        s = {'phase': 'preparing', 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
             'plan': [{'vmid': v['vmid'], 'name': v.get('name'), 'type': v['type']} for v in plan],
             'held_units': [], 'stopped': []}
        save(s)
        try:
            for unit in active_units():
                # Record intent before mutation, so recovery survives interruption.
                s['held_units'].append(unit)
                save(s)
                run(['systemctl', 'stop', unit])
            plan = preflight()  # Check for jobs that began during the initial preflight.
            s['phase'] = 'stopping-guests'
            save(s)
            for v in plan:
                name = v.get('name', str(v['vmid']))
                s['current'] = name
                save(s)
                print('Graceful shutdown:', name, flush=True)
                cmd = 'qm' if v['type'] == 'qemu' else 'pct'
                run([cmd, 'shutdown', str(v['vmid']), '--timeout', str(timeout), '--forceStop', '0'], timeout + 30)
                # Query actual process state, not the cached cluster inventory.
                actual = run([cmd, 'status', str(v['vmid'])]).strip()
                if actual != 'status: stopped':
                    raise RuntimeError(name + ' did not stop: ' + actual)
                s['stopped'].append(v['vmid'])
                save(s)
            for v in guests():
                cmd = 'qm' if v['type'] == 'qemu' else 'pct'
                if run([cmd, 'status', str(v['vmid'])]).strip() != 'status: stopped':
                    raise RuntimeError('Guest remains active: ' + str(v['vmid']))
            s['phase'] = 'complete'
            s.pop('current', None)
            save(s)
            print('COMPLETE: all guests stopped. Forge remains ON. Schedules remain held until resume or host reboot.', flush=True)
        except Exception as e:
            s['phase'] = 'blocked'
            s['error'] = str(e)
            save(s)
            raise

def resume():
    BASE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (BASE / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        s = read_state()
        for unit in list(s.get('held_units', [])):
            run(['systemctl', 'start', unit])
            s['held_units'].remove(unit)
            save(s)
        s['phase'] = 'schedules-restored'
        save(s)
    print('Schedules restored. No guests were explicitly started; scheduled maintenance can run again.')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument('--execute', action='store_true', help='launch a detached graceful shutdown of all guests')
    g.add_argument('--status', action='store_true')
    g.add_argument('--resume-schedules', action='store_true', help='restore suspended schedules after checking storage is online')
    g.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--timeout', type=int, default=600, help='graceful timeout per guest, seconds (60-1800)')
    a = p.parse_args()
    if os.geteuid() != 0 or socket.gethostname().split('.')[0].lower() != NODE:
        p.error('Run as root on Forge-01.')
    if not 60 <= a.timeout <= 1800:
        p.error('Timeout must be 60-1800 seconds.')
    if a.status:
        return status()
    if a.resume_schedules:
        return resume()
    if a.worker:
        return worker(a.timeout)
    plan = preflight()
    print('VM-only shutdown plan (physical hosts stay ON):')
    for v in plan:
        print('  ' + v.get('name', '?') + ' [' + str(v['vmid']) + ']')
    print('Timeout per guest:', a.timeout, 'seconds. No forced stops. Boot settings unchanged.')
    if not a.execute:
        print('DRY RUN ONLY. To begin: ' + SCRIPT + ' --execute')
        return
    if read_state().get('held_units'):
        raise RuntimeError('Previous schedule hold exists; use --status before resuming schedules or retrying.')
    run(['systemd-run', '--unit=' + UNIT, '--collect', '--property=Type=exec',
         '--property=UMask=0077', SCRIPT, '--worker', '--timeout', str(a.timeout)])
    print('Started on Forge independently of this terminal. Phoenix and daemon-ops stop last.')
    print('On Forge: ' + SCRIPT + ' --status')
    print('Log: journalctl -u ' + UNIT + ' -f')

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('STOPPED SAFELY:', e, file=sys.stderr)
        sys.exit(1)
