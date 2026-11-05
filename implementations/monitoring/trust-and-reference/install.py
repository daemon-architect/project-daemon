#!/usr/bin/python3
"""Guarded existing-owner installation and owned-file rollback. Dry run by default."""
import argparse,hashlib,json,os,pathlib,shutil,stat,subprocess,time
HERE=pathlib.Path(__file__).parent
BASELINE=pathlib.Path('/var/lib/aide/aide.daemon.db.gz')
WORKER_SHA='a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82'
TRIAGE_BEFORE='37012aa59e49f2c8b722cbb0406d189a98ccf702730192cc1a1a4802795a8d7d'
SERVICE='[Service]\nExecCondition=/usr/bin/python3 /usr/local/libexec/daemon-provenance-ready\n'
TIMER='[Timer]\nOnUnitInactiveSec=15min\nRandomizedDelaySec=120\nAccuracySec=30\n'
REFERENCE={'/usr/local/libexec/daemon-provenance-ready':'provenance_ready.py','/etc/systemd/system/daemon-media-provenance.service.d/40-dependency-recovery.conf':None,'/etc/systemd/system/daemon-media-provenance.timer.d/40-dependency-recovery.conf':None}
TRUST={'/usr/local/lib/daemon/trust_policy.py':'trust_policy.py','/usr/local/sbin/daemon-integrity-triage':'integrity_triage.py','/etc/daemon/trust-policy-pins.json':None}
def digest(b):return hashlib.sha256(b).hexdigest()
def protected(p):
 st=p.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>2*1024**2:raise ValueError('Unsafe installation input')
 return p.read_bytes()
def prop(u,k):return subprocess.check_output(['systemctl','show',u,'-p',k,'--value'],text=True).strip()
def put(p,b,mode=0o644,uid=0,gid=0):
 p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix(p.suffix+'.pending');q.write_bytes(b);q.chmod(mode);os.chown(q,uid,gid);q.replace(p)
def inputs(role,pins):
 if role=='reference':
  if digest(protected(pathlib.Path('/usr/local/sbin/daemon-media-provenance')))!=WORKER_SHA:raise ValueError('Unknown reference worker')
  return {'/usr/local/libexec/daemon-provenance-ready':(HERE/'provenance_ready.py').read_bytes(),'/etc/systemd/system/daemon-media-provenance.service.d/40-dependency-recovery.conf':SERVICE.encode(),'/etc/systemd/system/daemon-media-provenance.timer.d/40-dependency-recovery.conf':TIMER.encode()}
 if pins is None:raise ValueError('An independently verified public pin profile is required')
 cfg=json.loads(protected(pins));anchors=cfg.get('expected_public_anchor_sha256')
 import re
 if set(cfg)!={'schema','expected_public_anchor_sha256'} or cfg['schema']!='daemon.public-trust-pins.v1' or not isinstance(anchors,list) or not 1<=len(anchors)<=32 or len(set(anchors))!=len(anchors) or any(not isinstance(x,str) or not re.fullmatch('[0-9a-f]{64}',x) for x in anchors):raise ValueError('Invalid public pin profile')
 return {'/usr/local/lib/daemon/trust_policy.py':(HERE/'trust_policy.py').read_bytes(),'/usr/local/sbin/daemon-integrity-triage':(HERE/'integrity_triage.py').read_bytes(),'/etc/daemon/trust-policy-pins.json':(json.dumps(cfg,indent=2)+'\n').encode()}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--role',choices=['trust','reference'],required=True);ap.add_argument('--pins',type=pathlib.Path);ap.add_argument('--apply',action='store_true');ap.add_argument('--rollback',type=pathlib.Path);a=ap.parse_args();assert os.geteuid()==0,'Run as root';unit='daemon-integrity-triage' if a.role=='trust' else 'daemon-media-provenance';assert prop(unit+'.service','ActiveState') not in ['active','activating'],'Owner is busy';assert prop(unit+'.timer','UnitFileState')=='enabled','Existing enabled timer required';baseline=digest(BASELINE.read_bytes());active=prop(unit+'.timer','ActiveState')=='active'
 if a.rollback:
  cp=a.rollback.resolve();assert cp.parent==pathlib.Path('/var/backups/daemon') and cp.name.startswith('trust-reference-');m=json.loads(protected(cp/'ownership.json'));assert m['role']==a.role and set(m['files'])==set(TRUST if a.role=='trust' else REFERENCE)
  for n,r in m['files'].items():assert digest(protected(pathlib.Path(n)))==r['installed_sha256'],'Successor changed; stop rollback'
  if not a.apply:print(json.dumps({'rollback_ready':True,'changed':False}));return
  subprocess.run(['systemctl','stop',unit+'.timer'],check=True)
  try:
   for n,r in m['files'].items():
    p=pathlib.Path(n)
    if r['existed']:
     before=cp/r['before'];assert before.parent==cp and digest(protected(before))==r['before_sha256'];put(p,before.read_bytes(),r['mode'],r['uid'],r['gid'])
    else:p.unlink()
   subprocess.run(['systemctl','daemon-reload'],check=True)
  finally:
   if m['timer_was_active']:subprocess.run(['systemctl','start',unit+'.timer'],check=True)
  assert digest(BASELINE.read_bytes())==baseline;print(json.dumps({'rolled_back':True,'baseline_unchanged':True}));return
 desired=inputs(a.role,a.pins)
 if all(pathlib.Path(n).exists() and protected(pathlib.Path(n))==b for n,b in desired.items()):print(json.dumps({'already_installed':True,'changed':False}));return
 for n,b in desired.items():
  p=pathlib.Path(n)
  if p.exists():
   assert a.role=='trust' and n=='/usr/local/sbin/daemon-integrity-triage' and digest(protected(p))==TRIAGE_BEFORE,'Unknown existing destination'
 if not a.apply:print(json.dumps({'ready':True,'changed':False,'owned_files':len(desired)}));return
 cp=pathlib.Path('/var/backups/daemon')/('trust-reference-'+str(time.time_ns()));cp.mkdir(mode=0o700);m={'role':a.role,'timer_was_active':active,'baseline_sha256':baseline,'files':{}}
 for n,b in desired.items():
  p=pathlib.Path(n);r={'existed':p.exists(),'installed_sha256':digest(b)}
  if p.exists():st=p.stat();r.update(before='before-'+p.name,before_sha256=digest(protected(p)),mode=stat.S_IMODE(st.st_mode),uid=st.st_uid,gid=st.st_gid);shutil.copy2(p,cp/r['before'])
  m['files'][n]=r
 put(cp/'ownership.json',(json.dumps(m,indent=2)+'\n').encode(),0o600);subprocess.run(['systemctl','stop',unit+'.timer'],check=True)
 try:
  for n,b in desired.items():put(pathlib.Path(n),b,0o600 if n.endswith('.json') else 0o700 if n.endswith('daemon-integrity-triage') else 0o755 if n.endswith('daemon-provenance-ready') else 0o644)
  subprocess.run(['systemctl','daemon-reload'],check=True);q=subprocess.run(['systemd-analyze','verify',unit+'.service',unit+'.timer'],capture_output=True);assert q.returncode==0,'Unit validation failed; use checkpoint'
 finally:
  if active:subprocess.run(['systemctl','start',unit+'.timer'],check=True)
 assert digest(BASELINE.read_bytes())==baseline;print(json.dumps({'installed':True,'checkpoint':str(cp),'baseline_unchanged':True}))
if __name__=='__main__':main()
