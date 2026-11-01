#!/usr/bin/env python3
"""Loopback-only guest command transport; web service never receives SSH keys."""
import base64,json,shlex,subprocess,threading
import broker_auth
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
SSH=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10']
SLOTS=threading.BoundedSemaphore(4)

def terminal_node_ssh(node):
    import pathlib
    import re
    mapping = json.loads(pathlib.Path('/etc/daemon/phoenix-console-nodes.json').read_text())
    if node not in ('forge-01',) or node not in mapping:
        raise ValueError('Terminal host is not accepted')
    destination = mapping[node]
    if not isinstance(destination, str) or not re.fullmatch(r'root@[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}', destination):
        raise ValueError('Invalid terminal host configuration')
    return SSH[:-1] + [destination]

def call(argv, node=None):
    p = subprocess.run((SSH if node is None else terminal_node_ssh(node)) + [shlex.join(argv)], capture_output=True, text=True, timeout=38)
    if p.returncode:
        raise ValueError('Forge guest transport unavailable')
    return json.loads(p.stdout)
def execute(payload):
    if not isinstance(payload, dict) or set(payload) - {'argv', 'expected_name'}:
        raise ValueError('Invalid transport request')
    argv = payload.get('argv')
    if not isinstance(argv, list) or not all((isinstance(a, str) for a in argv)):
        raise ValueError('Invalid command shape')
    resource = ['pvesh', 'get', '/cluster/resources', '--type', 'vm', '--output-format', 'json']
    if argv == resource:
        return call(argv)
    if argv[:3] not in [['qm', 'guest', 'exec'], ['qm', 'guest', 'exec-status'], ['qm', 'guest', 'cmd']]:
        raise ValueError('Transport action denied')
    if len(argv) < 5 or not argv[3].isdigit():
        raise ValueError('Invalid guest ID')
    vmid = int(argv[3])
    name = payload.get('expected_name')
    gs = call(resource)
    matches = [g for g in gs if g.get('vmid') == vmid and g.get('name') == name and (g.get('type') == 'qemu') and (g.get('status') == 'running') and (not g.get('template'))]
    if len(matches) != 1:
        raise ValueError('Guest identity changed or is unavailable')
    node = matches[0].get('node')
    terminal_node_ssh(node)
    if argv[2] == 'cmd':
        if len(argv) != 5 or argv[4] != 'network-get-interfaces':
            raise ValueError('Guest query denied')
    elif argv[2] == 'exec-status':
        if len(argv) != 5 or not argv[4].isdigit():
            raise ValueError('Invalid process ID')
    else:
        if argv[4:7] != ['--timeout', '1', '--']:
            raise ValueError('Invalid guest execution flags')
        tail = argv[7:]
        if len(tail) == 3 and tail[:2] == ['/bin/bash', '-lc']:
            if not 1 <= len(tail[2]) <= 4096:
                raise ValueError('Command too long')
        elif len(tail) == 6 and tail[:5] == ['powershell.exe', '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand']:
            if len(tail[5]) > 16000:
                raise ValueError('Command too long')
            base64.b64decode(tail[5], validate=True)
        else:
            raise ValueError('Guest program denied')
    return call(argv, node)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  result={};status=200
  try:
   if self.path!='/guest' or self.client_address[0]!='127.0.0.1':raise ValueError('Transport denied')
   if not broker_auth.authorized('terminal',self.headers):raise PermissionError('Broker authorization required')
   size=int(self.headers.get('Content-Length','0'))
   if not 2<=size<=24000:raise ValueError('Invalid transport size')
   if not SLOTS.acquire(blocking=False):raise ValueError('Transport busy')
   try:result=execute(json.loads(self.rfile.read(size)))
   finally:SLOTS.release()
  except PermissionError:result={'error':'Broker authorization required'};status=403
  except (ValueError,TypeError,KeyError,OSError,subprocess.TimeoutExpired):result={'error':'Guest transport unavailable or request denied'};status=400
  body=json.dumps(result).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',9401),Handler).serve_forever()
