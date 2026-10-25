#!/usr/bin/python3
"""Serialized Proxmox updates, independently verified configuration replicas, no reboot."""
import base64,fcntl,os,stat,hashlib,json,pathlib,shlex,subprocess,sys,time
STATE=pathlib.Path('/opt/daemon/state/phoenix');CONFIG=pathlib.Path('/etc/daemon/hypervisor-update-targets.json');SECRET=pathlib.Path('/opt/daemon/secrets/hypervisor-updates')
def atomic(path,data):
 p=path.with_name(path.name+'.'+str(time.time_ns())+'.tmp');p.write_text(json.dumps(data,indent=2))
 if path.exists():
  st=path.stat();p.chmod(stat.S_IMODE(st.st_mode));os.chown(p,st.st_uid,st.st_gid)
 else:p.chmod(0o644)
 p.replace(path)
def remote(target,data,timeout=60):
 args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-o','UserKnownHostsFile='+str(SECRET/'known_hosts'),'-i',str(SECRET/'id_ed25519'),'root@'+target['address']]
 r=subprocess.run(args,input=json.dumps(data),capture_output=True,text=True,timeout=timeout)
 if r.returncode:raise RuntimeError('Host action held or failed; inspect protected host receipt')
 return json.loads(r.stdout)
def replicate(target,receipt):
 assert receipt.get('success') and receipt.get('decryption_verified') and receipt.get('archive_integrity_verified'),'Configuration backup not verified'
 assert 0<=time.time()-receipt['observed_at']<3600,'Configuration backup stale'
 name=receipt['backup_file'];assert pathlib.Path(name).name==name and name.endswith('.cms')
 source=pathlib.Path('/opt/daemon/state/host-config-backups')/target['id']/name
 blob=source.read_bytes();assert hashlib.sha256(blob).hexdigest()==receipt['sha256']
 code=r'''import sys,json,pathlib,base64,hashlib,subprocess,os,re
os.umask(0o077);v=json.load(sys.stdin);assert v['host'] in ['forge01','forge02'];assert re.fullmatch(v['host']+r'-config-\d{8}T\d{6}Z.cms',v['name'])
base=pathlib.Path('/mnt/Datastore00/encrypted');fs=subprocess.check_output(['findmnt','-n','-o','FSTYPE','-T',str(base)],text=True).strip();assert fs=='zfs'
p=base/'host-config-recovery'/v['host'];p.mkdir(parents=True,exist_ok=True,mode=0o700);p.chmod(0o700);blob=base64.b64decode(v['blob'],validate=True);assert hashlib.sha256(blob).hexdigest()==v['sha256']
t=p/(v['name']+'.tmp')
with t.open('wb') as f:f.write(blob);f.flush();os.fsync(f.fileno())
t.chmod(0o600);dest=p/v['name'];t.replace(dest);assert hashlib.sha256(dest.read_bytes()).hexdigest()==v['sha256']
for old in sorted(p.glob(v['host']+'-config-*.cms'),reverse=True)[5:]:old.unlink()
print(json.dumps({'verified':True,'sha256':v['sha256'],'copies':len(list(p.glob(v['host']+'-config-*.cms')))}))'''
 import shlex
 r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@192.168.80.11','python3 -c '+shlex.quote(code)],input=json.dumps({'host':target['id'],'name':name,'blob':base64.b64encode(blob).decode(),'sha256':receipt['sha256']}),capture_output=True,text=True,timeout=90)
 assert r.returncode==0,'Independent encrypted configuration replica failed'
 result=json.loads(r.stdout);assert result.get('verified') and result.get('sha256')==receipt['sha256'];return result
def observe():
 cfg=json.loads(CONFIG.read_text());out={'observed_at':time.time(),'hosts':[],'scope':'Proxmox 9 / Debian 13, Forge-02 then Forge-01','automatic_reboot':False}
 for t in cfg['targets']:
  try:r=remote(t,{'action':'observe'});r['available']=True
  except Exception:r={'name':t['name'],'observed_at':time.time(),'available':False,'reason':'Host observation unavailable; no health inferred'}
  out['hosts'].append(r)
 out['available']=all(h['available'] for h in out['hosts'])
 p=subprocess.run(['systemctl','show','daemon-hypervisor-updates.timer','-p','ActiveState','-p','UnitFileState','-p','NextElapseUSecRealtime'],capture_output=True,text=True,timeout=15);out['timer']=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
 q=subprocess.run(['systemctl','show','daemon-hypervisor-updates.service','-p','Result','-p','ExecMainStatus'],capture_output=True,text=True,timeout=15);out['service_result']=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x)
 cycle=STATE/'hypervisor-update-cycle-current.json';out['cycle']=json.loads(cycle.read_text()) if cycle.exists() else {'state':'not_run'}
 atomic(STATE/'hypervisor-updates-current.json',out)
 with open('/var/lib/daemon/internet-updates/publication.lock','a') as publication:
  fcntl.flock(publication,fcntl.LOCK_EX)
  bundle=STATE/'security-improvements-current.json'
  if bundle.exists():
   data=json.loads(bundle.read_text());data['hypervisor_updates']=out;atomic(bundle,data)
 print(json.dumps({'observed':len(out['hosts']),'available':sum(h['available'] for h in out['hosts'])}))
def validate_recovery(d):
 assert d.get('state')=='verified' and set(d.get('verified_vmids',[]))=={500,501,521,522,523,525,540},'Critical recovery copies not verified'
 assert d.get('source_set')==d.get('latest_set'),'Recovery replica is not current'
 assert 0<=time.time()-d['source_completed_at']<48*3600,'Recovery set is stale'
def main():
 if sys.argv[1:]==['observe']:observe();return
 assert not sys.argv[1:]
 with open('/run/daemon-enterprise-updates.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  out={'started_at':time.time(),'state':'running','hosts':{},'automatic_reboot':False}
  def save():atomic(STATE/'hypervisor-update-cycle-current.json',out)
  save()
  try:
   assert not pathlib.Path('/etc/daemon/hypervisor-updates.pause').exists(),'Controller maintenance hold'
   code="import json,pathlib; b=pathlib.Path('/var/lib/daemon/off-arrakis-recovery'); s=(b/'latest').resolve(); m=json.loads((s/'manifest.json').read_text()); d=json.loads(pathlib.Path('/var/lib/daemon/caladan-replica/current.json').read_text()); d.update(source_completed_at=m['completed_at'],latest_set=s.name); print(json.dumps(d))"
   recovery=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@192.168.80.10','python3 -c '+shlex.quote(code)],capture_output=True,text=True,timeout=60)
   assert recovery.returncode==0,'Recovery evidence unavailable'
   validate_recovery(json.loads(recovery.stdout))
   for t in json.loads(CONFIG.read_text())['targets']:
    out['active_host']=t['name'];save()
    p=subprocess.run(['/usr/local/sbin/daemon-'+t['id']+'-config-backup'],capture_output=True,text=True,timeout=180);assert p.returncode==0,'Fresh configuration backup failed'
    receipt=json.loads((STATE/(t['id']+'-backup-current.json')).read_text());replica=replicate(t,receipt)
    result=remote(t,{'action':'update','backup_observed_at':receipt['observed_at'],'replica_verified':replica['verified']},timeout=2400)
    out['hosts'][t['name']]={'result':result,'independent_replica_verified':True};save();assert result.get('phase')=='healthy','Host update not healthy'
    if t['id']=='forge02':time.sleep(60);assert remote(t,{'action':'observe'}).get('available'),'Canary observation failed'
   out.update(state='healthy',completed_at=time.time());out.pop('active_host',None);save()
  except Exception as e:
   out.update(state='held_or_failed',completed_at=time.time(),reason=str(e) if isinstance(e,(AssertionError,RuntimeError)) else type(e).__name__);save();raise SystemExit(1)
  finally:observe()
if __name__=='__main__':main()
