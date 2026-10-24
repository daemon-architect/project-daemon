"""Secret-free operation attribution from the authenticated server connection."""
import ipaddress
import uuid
from datetime import datetime, timezone

def context(peer):
    return {'source_ip': str(ipaddress.ip_address(peer)), 'actor': 'shared-dashboard-admin',
            'request_id': uuid.uuid4().hex}

def event(payload, request_context, outcome, allowed_actions, job_id=None, reason=None):
    payload = payload if isinstance(payload, dict) else {}
    action = payload.get('action')
    action = action if isinstance(action, str) and action in allowed_actions else 'invalid-or-missing'
    result = {'timestamp': datetime.now(timezone.utc).isoformat(), 'service': 'Phoenix',
              'event_action': 'operation_request', 'event_outcome': outcome,
              **request_context, 'operation_action': action,
              'message': 'Phoenix operation request '+outcome}
    vmid = payload.get('vmid')
    if type(vmid) is int and 100 <= vmid <= 999999:
        result['target_vmid'] = vmid
    vmids = payload.get('vmids')
    if isinstance(vmids, list) and len(vmids) <= 100 and all(type(v) is int and 100 <= v <= 999999 for v in vmids):
        result['target_vmids'] = vmids
    if job_id is not None:
        result['job_id'] = job_id
    if reason in {'invalid_origin', 'authorization_denied', 'validation_rejected'}:
        result['reason'] = reason
    return result
