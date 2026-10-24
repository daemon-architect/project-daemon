"""Private service-to-service authorization; never expose these tokens to clients."""
import hmac
import re
from pathlib import Path
ROOT = Path('/opt/daemon/phoenix/broker-auth')
HEADER = 'X-Phoenix-Broker-Authorization'

def credential(service):
    if service not in {'terminal','console'}:
        raise ValueError('Unknown broker')
    value = (ROOT / (service + '.token')).read_text().strip()
    if not re.fullmatch('[0-9a-f]{64}',value):
        raise ValueError('Broker authorization unavailable')
    return value

def headers(service):
    return {HEADER: credential(service)}

def authorized(service, incoming):
    value = incoming.get(HEADER, '')
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):
        return False
    try:
        return hmac.compare_digest(value,credential(service))
    except (OSError,ValueError):
        return False
