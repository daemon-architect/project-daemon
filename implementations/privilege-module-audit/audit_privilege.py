"""Add focused privilege-transition and kernel-module auditing with rollback."""
import json
import pathlib
import re
import shutil
import subprocess
import time


def apply():
    def run(*args):
        return subprocess.check_output(args, text=True, stderr=subprocess.PIPE).strip()

    assert run('uname', '-m') == 'x86_64'
    status = run('auditctl', '-s')
    assert re.search(r'^enabled\s+1$', status, re.M), 'Live audit changes unavailable'
    assert shutil.disk_usage('/var/log/audit').free > 1024**3
    current = run('auditctl', '-l')
    target = pathlib.Path('/etc/audit/rules.d/65-daemon-privilege-module.rules')
    assert not target.exists(), 'Existing managed rules require review'
    assert not re.search(r'(?:key=|-k )(?:user_emulation|kernel_modules)(?:\s|$)', current)
    rules = ['# Audit privilege transitions and module changes without changing authorization.']
    for arch in ('b64', 'b32'):
        rules.append('-a always,exit -F arch=' + arch +
                     ' -C euid!=uid -F auid!=unset -S execve -k user_emulation')
        rules.append('-a always,exit -F arch=' + arch +
                     ' -S init_module,delete_module,finit_module -k kernel_modules')
    kmod = pathlib.Path('/usr/bin/kmod')
    if kmod.is_file():
        rules.append('-a always,exit -F path=/usr/bin/kmod -F perm=x'
                     ' -F auid>=1000 -F auid!=unset -k kernel_modules')
    checkpoint = pathlib.Path('/var/lib/daemon/security-hardening') / ('privilege-module-' + str(time.time_ns()))
    checkpoint.mkdir(parents=True, mode=0o700)
    (checkpoint / 'rules-before.txt').write_text(current)
    (checkpoint / 'status-before.txt').write_text(status)
    try:
        target.write_text('\n'.join(rules) + '\n')
        target.chmod(0o600)
        subprocess.run(['augenrules', '--load'], check=True, capture_output=True, timeout=30)
        after = run('auditctl', '-l')
        assert 'key=user_emulation' in after and 'key=kernel_modules' in after
        assert run('systemctl', 'is-active', 'auditd') == 'active'
    except Exception:
        target.unlink(missing_ok=True)
        subprocess.run(['augenrules', '--load'], capture_output=True, timeout=30)
        raise
    return {'checkpoint': str(checkpoint), 'rules_added': len(rules)-1,
            'audit_active': True, 'module_execution_watch': kmod.is_file(),
            'observed_at': time.time()}


if __name__ == '__main__':
    print(json.dumps(apply()))
