"""Bounded, trust-preserving readiness checks for Grafana certificate renewal."""
import json
import time
import urllib.request
from urllib.parse import urlsplit

def wait_for_health(url, context, timeout=90, *, fetch=urllib.request.urlopen,
                    monotonic=time.monotonic, sleep=time.sleep):
    if urlsplit(url).scheme != 'https' or context is None:
        raise ValueError('A trusted HTTPS context is required')
    if not 0 < timeout <= 180:
        raise ValueError('Invalid readiness deadline')
    started = monotonic(); deadline = started + timeout
    result = {'healthy':False,'attempts':0,'last_error_type':'NotReady','http_status':None}
    while monotonic() < deadline:
        result['attempts'] += 1
        try:
            with fetch(url, context=context, timeout=min(2, deadline-monotonic())) as response:
                result['http_status'] = response.status
                body = json.load(response)
                if response.status == 200 and isinstance(body,dict) and body.get('database') == 'ok':
                    result.update(healthy=True,last_error_type=None)
                    break
                result['last_error_type'] = 'UnhealthyResponse'
        except Exception as error:
            result['last_error_type'] = type(error).__name__
        remaining = deadline-monotonic()
        if remaining > 0: sleep(min(1,remaining))
    result['elapsed_seconds'] = round(monotonic()-started,3)
    return result
