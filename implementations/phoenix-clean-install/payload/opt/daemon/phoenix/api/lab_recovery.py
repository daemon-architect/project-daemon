"""Read the collected lab recovery state and validate reset requests."""
from evidence_time import observation_stale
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
    value['stale'] = observation_stale({'observed_at':observed,'available':value.get('available',True),'stale':value.get('stale',False)},180,time.time())
    return value


def group(group_id):
    return next((row for row in read().get('groups', []) if row.get('id') == group_id), None)
