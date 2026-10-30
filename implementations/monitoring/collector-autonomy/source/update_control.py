#!/usr/bin/python3
"""Observe update owners and issue short-lived permits; never change appliance firmware."""
import fcntl,json,os,pathlib,shlex,subprocess,time,urllib.request,sys
sys.path.insert(0,'/usr/local/lib/daemon')
from update_hold_policy import installation_policy
BASE=pathlib.Path('/var/lib/daemon/internet-updates')
STATE=pathlib.Path('/opt/daemon/state/phoenix')
REMOTE=r'''import pathlib,json,subprocess,sys,time
v=json.loads(INPUT); machine=pathlib.Path('/etc/machine-id').read_text().strip()
p=pathlib.Path('/etc/daemon/update-permit.json');p.parent.mkdir(exist_ok=True,mode=0o700)
data={'allowed':v['allowed'],'machine_id':machine,'issued_at':time.time(),'expires_at':time.time()+1500,'reason':v['reason']}
t=p.with_suffix('.tmp');t.write_text(json.dumps(data));t.chmod(0o600);t.replace(p)
r={'permit':v['allowed'],'reason':v['reason'],'units':{},'receipts':{},'plex_scanner_available':False}
for unit in v['units']:
 q=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','UnitFileState','-p','NextElapseUSecRealtime'],capture_output=True,text=True)
 r['units'][unit]=dict(line.split('=',1) for line in q.stdout.splitlines() if '=' in line)
for label,name in v['receipts'].items():
 p=pathlib.Path(name)
 if p.exists():
  try:
   d=json.loads(p.read_text());r['receipts'][label]={k:d[k] for k in ['state','phase','observed_at','started_at','finished_at','completed_at','running_version','latest_version','reboot_required','update_available','reason','error_type'] if k in d}
  except Exception:r['receipts'][label]={'state':'unreadable'}
 else:r['receipts'][label]={'state':'missing'}
import shutil
r['plex_scanner_available']=bool(shutil.which('clamscan'))
if v.get('live_reboot'):
 sys.path.insert(0,'/usr/local/libexec');import daemon_reboot_status;r['reboot_status']=daemon_reboot_status.collect()
print(json.dumps(r))
'''
def atomic(p,data,mode=0o600):
 if pathlib.Path(p).name=='security-improvements-current.json':
  try:
   data['hypervisor_updates']=json.loads(pathlib.Path('/opt/daemon/state/phoenix/hypervisor-updates-current.json').read_text())
  except (OSError,ValueError):
   data['hypervisor_updates']={'observed_at':0,'hosts':[],'cycle':{'state':'unavailable'}}
 p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix('.pending');t.write_text(json.dumps(data,indent=2));t.chmod(mode);t.replace(p)
def remote(addr,code,timeout=35):
 a=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@'+addr,'python3 -c '+shlex.quote(code)] if addr else ['python3','-c',code]
 p=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Remote observation unavailable')
 return json.loads(p.stdout)
def recovery_ok(d,now):
 return d.get('state')=='verified' and d.get('source_set')==d.get('latest_set') and set(d.get('verified_vmids',[]))=={500,501,521,522,523,525,540} and 0<=now-d.get('source_completed_at',0)<48*3600

def main():
 BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (BASE/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  cfg=json.loads(pathlib.Path('/etc/daemon/internet-update-policy.json').read_text());now=time.time()
  out={'available':True,'observed_at':now,'state':'checking','hosts':[],'advisories':[],'policy':{'check_interval_minutes':15,'plex_interval_hours':6,'automatic_reboot':False,'appliance_auto_updates':False},'issues':[]}
  installation=installation_policy(cfg,'/var/lib/daemon/environment-restart-20261027/schedule-holds')
  held=installation['held'];out['installation_holds']=installation['installation_holds']
  hold_reason='Maintenance hold; current recovery acceptance needs verification'
  try:
   migration=json.loads((STATE/'caladan-network-current.json').read_text());verification=migration.get('migration',{}).get('verification',{})
   if 0<=now-migration.get('observed_at',0)<=180 and verification.get('phase')=='production_recovery':
    scheduled=verification.get('scheduled_recovery',{});out['scheduled_recovery']=scheduled
    hold_reason='Encryption complete; first scheduled recovery verification pending' if scheduled.get('state')=='WAITING_FIRST_WINDOW' else 'Encryption complete; scheduled recovery verification failed' if scheduled.get('state')=='FAIL' else 'Encryption complete; installation maintenance hold still requires release'
  except Exception:pass
  if installation['installation_holds']:hold_reason=installation['reason']
  out['hold_reason']=hold_reason if held else None
  reason=hold_reason if held else 'Recovery validation pending'
  recovery=False
  try:
   code="import json,pathlib; b=pathlib.Path('/var/lib/daemon/off-arrakis-recovery'); s=(b/'latest').resolve(); m=json.loads((s/'manifest.json').read_text()); d=json.loads(pathlib.Path('/var/lib/daemon/caladan-replica/current.json').read_text()); d.update(source_completed_at=m['completed_at'],latest_set=s.name); print(json.dumps(d))"
   recovery=recovery_ok(remote(cfg['forge_address'],code),now)
  except Exception:pass
  out['recovery_verified']=recovery;out['maintenance_hold']=held
  if not recovery:out['issues'].append('Verified recovery gate is not satisfied; automatic installations are held.')
  if held:out['issues'].append(hold_reason+'. Checks continue; installations remain held.')
  permitted=recovery and not held
  reason='Verified recovery; no maintenance hold' if permitted else reason if held else 'Recovery validation unavailable or failed'
  media_recovery={}
  try:
   code="""import subprocess,json,pathlib,time
out={}
rows=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/storage/backup-caladan/content','--content','backup','--output-format','json'],text=True,timeout=20))
for vm in [529,531,532]:
 candidates=sorted([r for r in rows if r.get('vmid')==vm],key=lambda r:r.get('ctime',0),reverse=True)
 ok=False
 if candidates:
  x=candidates[0];path=pathlib.Path(subprocess.check_output(['pvesm','path',x['volid']],text=True,timeout=10).strip());log=pathlib.Path(str(path).split('.vma')[0]+'.log')
  ok=0<=time.time()-x.get('ctime',0)<48*3600 and path.is_file() and path.stat().st_size>1024*1024 and log.is_file() and ('Finished Backup of VM '+str(vm)) in log.read_text()[-12000:]
 out[str(vm)]=ok
print(json.dumps(out))"""
   media_recovery=remote(cfg['forge_address'],code,60)
  except Exception:pass
  out['media_backup_evidence']=media_recovery
  for h in cfg['hosts']:
   item={'name':h['name'],'role':h['role']}
   host_recovery=recovery if h['role']=='core' else media_recovery.get(str(h.get('vmid')),False)
   host_permitted=host_recovery and not held
   host_reason=hold_reason if held else 'Recent completed backup evidence unavailable' if not host_recovery else 'Recovery gates passed'
   item['backup_gate_passed']=host_recovery
   try:
    item.update(remote(h.get('address'),REMOTE.replace('INPUT',repr(json.dumps({'allowed':host_permitted,'reason':host_reason,'units':h['units'],'receipts':h['receipts'],'live_reboot':h['role']!='core'})))))
    item['state']='ready' if host_permitted else 'held'
    if any(v.get('ActiveState')!='active' for v in item['units'].values()):item['state']='attention';out['issues'].append(h['name']+': an update timer is not active.')
    if any(v.get('state',v.get('phase'))=='failed' for v in item['receipts'].values()):out['issues'].append(h['name']+': last update/check reported failure; inspect its receipt.')
    if item.get('reboot_status',{}).get('required') is True:out['issues'].append(h['name']+': reboot required; installed fixes may not be running.')
    if h['role']=='plex' and not item.get('plex_scanner_available'):out['issues'].append('Plex: package malware scanner unavailable; release installation cannot proceed.')
   except Exception:item.update(state='unavailable',reason='Host access failed; any earlier update permit expires within 25 minutes');out['issues'].append(h['name']+': current update state unavailable.')
   if h['role']=='core':
    try:
     import sys
     sys.path.insert(0,'/usr/local/libexec')
     from daemon_core_reboot_evidence import collect
     evidence=collect(remote)
     item['reboot_members']=evidence['members']
     item.setdefault('receipts',{}).update(evidence['receipts'])
     for member in evidence['members']:
      if member.get('required') is True:out['issues'].append(member['name'].upper()+': current reboot marker present; coordinate activation separately.')
      if member.get('error'):out['issues'].append(member['name'].upper()+': current activation evidence unavailable.')
    except Exception:out['issues'].append('Core member activation collector unavailable; do not infer healthy.')
   out['hosts'].append(item)
  # Runtime activation is independent of installed-package version and reboot markers.
  try:
   import sys
   sys.path.insert(0,'/usr/local/libexec')
   import daemon_library_observer
   activation=daemon_library_observer.observe(remote,cfg['forge_address'])
   out['library_activation']=activation
   out['issues'].extend(daemon_library_observer.notices(activation,time.time()))
  except Exception:
   out['issues'].append('Runtime library activation observation unavailable; no clean result inferred.')
  # Public vendor/advisory metadata only. Cached to avoid poll-time downloads.
  cache=BASE/'kev.json'
  try:
   if not cache.exists() or now-cache.stat().st_mtime>24*3600:
    with urllib.request.urlopen('https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json',timeout=25) as r:
     raw=r.read(10000001);assert len(raw)<=10000000;data=json.loads(raw)
    rows=[{k:x.get(k) for k in ['cveID','vendorProject','product','dateAdded','dueDate']} for x in data['vulnerabilities'] if any(t in (x.get('vendorProject','')+' '+x.get('product','')).lower() for t in ['plex','opnsense','mikrotik','routeros','truenas','nginx','openssh'])]
    atomic(cache,{'observed_at':now,'entries':rows[-60:]})
   out['advisories']=json.loads(cache.read_text())['entries'];out['advisory_feed_current']=now-cache.stat().st_mtime<30*3600
  except Exception:out['advisory_feed_current']=False;out['issues'].append('CISA advisory feed unavailable; no clean exposure result inferred.')
  out['advisory_scope']='Vendor matches require version/exposure review; not confirmed affected systems. Cerberus and RelayX remain manual-update only.'
  p=STATE/'enterprise-update-automation-current.json'
  try:d=json.loads(p.read_text());out['core_cycle']={k:d[k] for k in ['state','started_at','completed_at','message'] if k in d}
  except Exception:out['core_cycle']={'state':'unavailable'}
  try:
   alert={'labels':{'alertname':'EnterpriseUpdateReadiness','environment':'Enterprise','severity':'warning'},'annotations':{'summary':'Enterprise update automation has holds or pending activation','description':'Open Phoenix > Operate > Enterprise updates for current gates, receipts and reboot requirements.'},'startsAt':__import__('datetime').datetime.fromtimestamp(now,__import__('datetime').timezone.utc).isoformat(),'endsAt':__import__('datetime').datetime.fromtimestamp(now+(2100 if out['issues'] else 0),__import__('datetime').timezone.utc).isoformat()}
   code="import urllib.request,json; r=urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9093/api/v2/alerts',data="+repr(json.dumps([alert]).encode())+",headers={'Content-Type':'application/json'}),timeout=5); print(json.dumps({'delivered':r.status in [200,202]}))"
   out['notification_delivered']=remote(cfg['monitor_address'],code,15)['delivered']
  except Exception:out['notification_delivered']=False;out['issues'].append('Local alert delivery failed; dashboard remains the visible status source.')
  out['state']='held' if held else 'attention' if out['issues'] else 'ready'
  out['issues']=list(dict.fromkeys(out['issues']))
  atomic(STATE/'internet-updates-current.json',out,0o644)
  # Existing authenticated Records API; no new listener or API restart.
  p=STATE/'security-improvements-current.json'
  with (BASE/'publication.lock').open('a') as publication:
   fcntl.flock(publication,fcntl.LOCK_EX)
   d=json.loads(p.read_text());d['internet_updates']=out;atomic(p,d,0o644)
  print(json.dumps({'state':out['state'],'hosts':len(out['hosts']),'issue_count':len(out['issues']),'advisory_feed_current':out['advisory_feed_current']}))
if __name__=='__main__':main()
