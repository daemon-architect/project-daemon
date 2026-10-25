#!/usr/bin/env python3
"""Constrain two reviewed Phoenix reporting collectors; rollback drop-ins on failure."""
import hashlib,json,os,subprocess,time
from pathlib import Path
TARGETS={
 'phoenix-feed-coverage.service':('/opt/daemon/phoenix/execution/feed_coverage_monitor.py','b391924fe61c0897c58dc0b07ac3cf80af4156025e4508686db7254ff3281acf','feed-coverage-current.json'),
 'phoenix-enterprise-journal.service':('/opt/daemon/phoenix/execution/enterprise_journal_relay.py','8342c31c33bd11ecaf20003a79ed605403473273c2d50ca54d29e832700dd13a','enterprise-journal-current.json')}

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
