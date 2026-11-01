#!/usr/bin/python3
"""Socket-activated, peer-checked bridge for two fixed staging operations."""
import json,os,pwd,socket,struct
import staging_action,encrypted_cleanup_action,delivery_check_action

def main():
 if int(os.environ.get('LISTEN_FDS','0'))!=1:raise RuntimeError('Socket activation required')
 listener=socket.socket(fileno=3);allowed={0,pwd.getpwnam('phoenix-web').pw_uid}
 while True:
  conn,_=listener.accept()
  with conn:
   conn.settimeout(5)
   try:
    _,uid,_=struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
    if uid not in allowed:raise ValueError('Unauthorized peer')
    data=b''
    while not data.endswith(b'\n'):
     part=conn.recv(256)
     if not part:raise ValueError('Incomplete request')
     data+=part
     if len(data)>256:raise ValueError('Request too large')
    v=json.loads(data)
    if not isinstance(v,dict) or set(v)!={'action'} or v['action'] not in ('cleanup','recover','encrypted','verify'):raise ValueError('Invalid action')
    result=delivery_check_action.start() if v['action']=='verify' else encrypted_cleanup_action.start() if v['action']=='encrypted' else staging_action.start(v['action'])
    print(json.dumps({'event':'staging_control','action':v['action'],'peer_uid':uid,'outcome':'accepted'}),flush=True)
   except (ValueError,TypeError):result={'error':'Invalid request, recent action, or worker already running.','kind':'validation'}
   except Exception:result={'error':'Staging worker could not be reached.','kind':'unavailable'}
   try:conn.sendall(json.dumps(result).encode()+b'\n')
   except OSError:pass
if __name__=='__main__':main()
