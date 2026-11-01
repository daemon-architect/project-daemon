"""Unprivileged Phoenix client for the fixed staging-control socket."""
import json,socket

def request(action):
 if action not in ('cleanup','recover','encrypted','verify'):raise ValueError('Unsupported staging action')
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
  sock.settimeout(30);sock.connect('/run/phoenix-staging.sock');sock.sendall(json.dumps({'action':action}).encode()+b'\n')
  data=b''
  while not data.endswith(b'\n'):
   part=sock.recv(4096)
   if not part:raise RuntimeError('Staging controller closed the connection')
   data+=part
   if len(data)>8192:raise RuntimeError('Invalid staging controller response')
  result=json.loads(data)
  if result.get('error'):
   if result.get('kind')=='validation':raise ValueError(result['error'])
   raise RuntimeError(result['error'])
  return result
