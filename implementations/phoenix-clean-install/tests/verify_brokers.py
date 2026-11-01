"""Run only in the owned clean guest; never prints broker credentials."""
import json,pathlib,secrets,socket,subprocess,time,urllib.request,urllib.error
def main():
 checks=[]
 def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
 for service,port,path in [('terminal',9401,'/guest'),('console',9402,'/session')]:
  def request(token):
   req=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=b'{}',headers={'Content-Type':'application/json','X-Phoenix-Broker-Authorization':token})
   try:
    with urllib.request.urlopen(req,timeout=5) as r:return r.status
   except urllib.error.HTTPError as error:return error.code
  check(service+' denies incorrect token',request(secrets.token_hex(32))==403)
  token=pathlib.Path('/opt/daemon/phoenix/broker-auth',service+'.token').read_text().strip();check(service+' accepts identity but denies invalid operation',request(token)==400);del token
  p=subprocess.run(['systemctl','is-active','phoenix-'+service+'.service'],capture_output=True,text=True,timeout=5);check(service+' transport process active',p.stdout.strip()=='active')
 s=socket.socket(socket.AF_UNIX);s.settimeout(5);s.connect('/run/phoenix-staging.sock');s.sendall(b'{"action":"invalid"}\n');body=s.recv(4096);s.close();check('Staging socket rejects unsupported action',json.loads(body).get('kind')=='validation')
 script="import socket;s=socket.socket(socket.AF_UNIX);s.connect('/run/phoenix-staging.sock')";p=subprocess.run(['runuser','-u','nobody','--','python3','-c',script],capture_output=True,text=True,timeout=5);check('Staging socket denies unrelated OS identity',p.returncode!=0 and 'PermissionError' in p.stderr)
 check('No external provider mapping configured',json.loads(pathlib.Path('/etc/daemon/phoenix-console-nodes.json').read_text())=={})
 return {'observed_at':time.time(),'checks':checks,'passed':all(x['passed'] for x in checks),'scope':'Actual installed loopback brokers and Unix socket: process readiness, token boundaries, invalid-operation denial and OS peer access. No console/terminal session, media action, external provider query or production operation was created.'}
if __name__=='__main__':print(json.dumps(main()))
