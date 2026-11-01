#!/usr/bin/python3
"""Publish bounded Forge lab-baseline status for Phoenix."""
import json
import os
import subprocess
import time
from pathlib import Path


STATE = Path('/opt/daemon/state/phoenix/lab-recovery-current.json')
SSH = [
    'ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
    '-o', 'ConnectTimeout=5', 'root@192.168.80.10',
]


def write(value):
    temporary = STATE.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, sort_keys=True))
    temporary.chmod(0o640)
    os.replace(temporary, STATE)


def main():
    try:
        result = subprocess.run(
            SSH + ['/usr/bin/python3 /var/lib/daemon/lab-recovery/forge_lab_recovery.py --status'],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode:
            raise RuntimeError('Forge recovery status command failed')
        value = json.loads(result.stdout)
        assert value.get('model') == 'daemon.lab-recovery.status.v1'
        value['collected_at'] = time.time()
        value['stale'] = False
        write(value)
    except Exception as exc:
        previous = json.loads(STATE.read_text()) if STATE.exists() else {
            'available': False, 'groups': [], 'history': []
        }
        previous.update(stale=True, collection_error=type(exc).__name__,
                        collection_failed_at=time.time())
        write(previous)


if __name__ == '__main__':
    main()
