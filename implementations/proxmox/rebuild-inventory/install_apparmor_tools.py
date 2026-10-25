#!/usr/bin/env python3
"""Exact-plan Debian AppArmor diagnostics installation; no policy/profile changes."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

PACKAGES = {'python3-libapparmor', 'python3-apparmor', 'apparmor-utils'}
VERSION = '4.1.0-1'

def run(args, **kwargs):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=180, **kwargs).strip()

def main():
    assert os.geteuid() == 0
    assert Path('/sys/module/apparmor/parameters/enabled').read_text().strip() == 'Y'
    lock_path = Path('/var/lib/daemon/scheduled-updates/.lock')
    assert lock_path.parent.is_dir()
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before_boot = Path('/proc/sys/kernel/random/boot_id').read_text()
        units = ['ssh', 'auditd', 'wazuh-agent']
        run(['systemctl', 'is-active', *units])
        args = ['apt-get', '--no-install-recommends', '--no-remove', '--no-upgrade', 'install'] + [p+'='+VERSION for p in sorted(PACKAGES)]
        plan = run(args[:1]+['-s']+args[1:])
        installs = {line.split()[1] for line in plan.splitlines() if line.startswith('Inst ')}
        assert installs == PACKAGES and not any(line.startswith('Remv ') for line in plan.splitlines())
        assert not any('[' in line.split('(',1)[0] for line in plan.splitlines() if line.startswith('Inst ')), 'Existing-package upgrade'
        cp = Path('/var/lib/daemon/security-hardening') / ('apparmor-tools-'+str(time.time_ns()))
        cp.mkdir(parents=True, mode=0o700)
        (cp/'plan.txt').write_text(plan)
        before = run(['dpkg-query','-W','-f=${binary:Package}\t${Version}\t${db:Status-Abbrev}\n'])
        (cp/'packages-before.txt').write_text(before)
        env = dict(os.environ, DEBIAN_FRONTEND='noninteractive', NEEDRESTART_MODE='l')
        p = subprocess.run(args[:1]+['-y']+args[1:], capture_output=True, text=True, env=env, timeout=180)
        (cp/'apt.log').write_text(p.stdout+p.stderr)
        assert p.returncode == 0, 'Native install failed; inspect protected receipt'
        for package in PACKAGES:
            assert run(['dpkg-query','-W','-f=${Version} ${Status}',package]) == VERSION+' install ok installed'
        run(['systemctl','is-active',*units])
        assert Path('/proc/sys/kernel/random/boot_id').read_text() == before_boot
        status=json.loads(run(['aa-status','--json']))
        counts={}
        for mode in status.get('profiles',{}).values():counts[mode]=counts.get(mode,0)+1
        print(json.dumps({'observed_at':time.time(),'packages':sorted(PACKAGES),'version':VERSION,
            'services_active':True,'boot_unchanged':True,'profile_counts':counts,
            'profile_policy_changed':False,'plan_sha256':hashlib.sha256(plan.encode()).hexdigest()}))

if __name__ == '__main__': main()
