"""Read the collected lab recovery state and validate reset requests."""
import json
import time
from pathlib import Path


STATE = Path('/opt/daemon/state/phoenix/lab-recovery-current.json')


def read():
    try:
        value = json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {'available': False, 'stale': True, 'groups': [], 'history': []}
    observed = value.get('collected_at') or value.get('observed_at')
    value['stale'] = not observed or time.time() - observed > 180
    return value


def group(group_id):
    return next((row for row in read().get('groups', []) if row.get('id') == group_id), None)
