#!/usr/bin/python3
"""Stage stronger SSH MACs with an automatic rollback unless accepted.

Run as root on a reviewed host, then validate through a NEW SSH connection.
Only after successful validation, create the checkpoint's accepted file.
"""
import hashlib
import json
import pathlib
import subprocess
import time

PATH = pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-macs.conf')
MACS = 'hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com,umac-128-etm@openssh.com'
CONTENT = '# Managed SSH message authentication; login policy is unchanged.\nMACs ' + MACS + '\n'


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=15).strip()


def effective():
    return dict(line.split(' ', 1) for line in run('/usr/sbin/sshd', '-T').splitlines())


def wait_active(unit, show=run, sleep=time.sleep):
    states = []
    for attempt in range(50):
        state = show('systemctl', 'show', unit, '-p', 'ActiveState', '--value')
        states.append(state)
        if state == 'active':
            return states
        if state in ('failed', 'inactive'):
            raise RuntimeError('SSH service failed to remain active')
        if attempt < 49:
            sleep(0.2)
    raise TimeoutError('SSH service did not settle after reload')


def main():
    assert not PATH.exists(), 'Existing policy needs review, not overwrite'
    before = effective()
    unit = next((u for u in ['ssh.service', 'sshd.service']
                 if run('systemctl', 'show', u, '-p', 'ActiveState', '--value') == 'active'), None)
    assert unit, 'No active SSH service found'
    stamp = str(time.time_ns())
    checkpoint = pathlib.Path('/var/backups/daemon') / ('ssh-macs-' + stamp)
    checkpoint.mkdir(parents=True, mode=0o700)
    (checkpoint / 'before.json').write_text(json.dumps(before, indent=2))
    (checkpoint / 'before.json').chmod(0o600)
    rollback = checkpoint / 'rollback.py'
    rollback.write_text('import pathlib, subprocess\n'
        + 'p=pathlib.Path(' + repr(str(PATH)) + ')\n'
        + 'accepted=pathlib.Path(' + repr(str(checkpoint / 'accepted')) + ')\n'
        + 'if not accepted.exists() and p.exists():\n'
        + ' assert p.read_text()==' + repr(CONTENT) + '\n'
        + ' p.unlink()\n'
        + ' subprocess.run(["/usr/sbin/sshd","-t"],check=True)\n'
        + ' subprocess.run(["systemctl","reload",' + repr(unit) + '],check=True)\n')
    rollback.chmod(0o700)
    rescue = 'daemon-ssh-macs-rollback-' + stamp
    run('systemd-run', '--quiet', '--unit=' + rescue, '--on-active=120s', '/usr/bin/python3', str(rollback))
    try:
        PATH.write_text(CONTENT); PATH.chmod(0o644)
        run('/usr/sbin/sshd', '-t')
        after = effective()
        if after['macs'] != MACS:
            (checkpoint / 'diagnostic.json').write_text(json.dumps({'mismatch': 'MAC policy overridden'}))
        assert after['macs'] == MACS, 'Earlier configuration overrides policy'
        changes = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        (checkpoint / 'diagnostic.json').write_text(json.dumps({'changed_keys': changes}))
        assert changes == ['macs'], 'An unrelated effective SSH setting changed'
        run('systemctl', 'reload', unit)
        reload_states = wait_active(unit)
    except Exception:
        run('/usr/bin/python3', str(rollback))
        raise
    print(json.dumps({'staged': True, 'checkpoint': str(checkpoint), 'rollback_unit': rescue,
        'policy_sha256': hashlib.sha256(PATH.read_bytes()).hexdigest(), 'effective_changes': changes, 'reload_states': reload_states,
        'authentication_policy_unchanged': True, 'fresh_connection_acceptance_required': True}))


if __name__ == '__main__':
    main()
