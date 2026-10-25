#!/usr/bin/env python3
"""Constrain two reviewed read-only Phoenix collectors; rollback drop-ins on failure."""
import hashlib,json,os,subprocess,time
from pathlib import Path
TARGETS={
 'phoenix-arrakis.service':('/opt/daemon/phoenix/execution/arrakis_monitor.py','80388ed098d022a435d62a2e408c643affe615c0d27c5632f66df66591d07d7f','arrakis-current.json'),
 'phoenix-inventory.service':('/opt/daemon/phoenix/api/infrastructure_inventory.py','e55530704b4319ed700c50c10deaa4f685017d916114c8a331e59ff48b5b99d4','inventory-current.json')}
FLAGS=['ProtectKernelTunables','ProtectKernelModules','ProtectControlGroups','RestrictSUIDSGID','ProtectClock']
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=150).strip()
def main():
 assert os.geteuid()==0
 for unit,(source,digest,state) in TARGETS.items():
  assert hashlib.sha256(Path(source).read_bytes()).hexdigest()==digest,'Collector changed; re-review dependencies'
  assert run('systemctl','show',unit,'-p','Type','--value')=='oneshot'
  assert run('systemctl','show',unit,'-p','ActiveState','--value')=='inactive'
  assert not (Path('/etc/systemd/system')/(unit+'.d')/'70-kernel-isolation.conf').exists()
 before_api=run('systemctl','show','phoenix-api.service','-p','MainPID','--value');created=[];start=time.time()
 try:
  for unit in TARGETS:
   p=Path('/etc/systemd/system')/(unit+'.d')/'70-kernel-isolation.conf';p.parent.mkdir(exist_ok=True);p.write_text('[Service]\n'+''.join(x+'=yes\n' for x in FLAGS));p.chmod(0o644);created.append(p)
  run('systemctl','daemon-reload');results=[]
  for unit,(source,digest,state) in TARGETS.items():
   run('systemctl','start',unit)
   assert run('systemctl','show',unit,'-p','Result','--value')=='success'
   assert all(run('systemctl','show',unit,'-p',key,'--value')=='yes' for key in FLAGS)
   p=Path('/opt/daemon/state/phoenix')/state;assert p.stat().st_mtime>=start
   data=json.loads(p.read_text());assert data.get('available',True) is True
   results.append({'unit':unit,'result':'success','fresh_output':True,'flags_enabled':FLAGS})
  assert run('systemctl','show','phoenix-api.service','-p','MainPID','--value')==before_api
 except Exception:
  for p in created:p.unlink(missing_ok=True)
  run('systemctl','daemon-reload')
  raise
 print(json.dumps({'observed_at':time.time(),'collectors':results,'api_pid_unchanged':True,'console_services_restarted':False}))
if __name__=='__main__':main()
