#!/usr/bin/python3
"""Bounded autonomous Wazuh collection recovery; never changes credentials or routing."""
import fcntl,json,os,shutil,socket,subprocess,time,uuid,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path('/var/lib/daemon/coverage-guard');CONF=Path('/var/ossec/etc/ossec.conf')
LOG_PATHS=['/var/log/remote/caladan/*.log','/var/log/remote/arrakis.cx137.localdomain/*.log','/var/log/remote/RelayX/*.log','/var/log/remote/argus-01/*.log']
def command(*args,timeout=15):return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
def missing_paths(text,approved):
 root=ET.fromstring('<root>'+text+'</root>');present={x.text for x in root.findall('.//localfile/location')};return [x for x in approved if x not in present]
def candidate(text,missing):
 assert text.count('</ossec_config>')>=1
 addition=''.join('\n  <localfile><log_format>syslog</log_format><location>'+x+'</location></localfile>\n' for x in missing)
 return text.replace('</ossec_config>',addition+'</ossec_config>',1)
def permitted(history,now):
 recent=[x for x in history if now-x['at']<86400]
 return len(recent)<3 and (not recent or now-max(x['at'] for x in recent)>=1800)
def delivery_due(probe,now):
 try:age=now-float(probe['started_at'])
 except (KeyError,TypeError,ValueError):return True
 return age<0 or age>=900
def submit_delivery_probe(role,now):
 assert role in ['ctrl','log','mon','ca','forge','plex','media','download','git','ops']
 probe={'probe_id':uuid.uuid4().hex,'started_at':now,'expected_hostname':socket.gethostname(),'submitted':False}
 message='DAEMON_LOG_DELIVERY role='+role+' id='+probe['probe_id']+' sent='+str(int(now))
 try:probe['submitted']=command('logger','-p','authpriv.notice','-t','daemon-delivery-probe','--',message,timeout=5).returncode==0
 except (OSError,subprocess.TimeoutExpired):pass
 return probe
def atomic(path,text,mode=0o600,owner=None):
 t=path.with_suffix('.tmp');t.write_text(text);t.chmod(mode)
 if owner:os.chown(t,*owner)
 os.replace(t,path)
def run():
 now=time.time();ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  policy=json.loads(Path('/etc/daemon/coverage-guard.json').read_text());assert policy['machine_id']==Path('/etc/machine-id').read_text().strip(),'Host identity mismatch'
  try:old=json.loads((ROOT/'current.json').read_text())
  except (OSError,ValueError):old={}
  history=[x for x in old.get('actions',[]) if now-x['at']<30*86400];out={'observed_at':now,'host':policy['name'],'state':'review','actions':history[-90:],'changes':[],'delivery_probe':old.get('delivery_probe',{})}
  def save():
   atomic(ROOT/'current.json',json.dumps(out))
   if out['changes'] or out['state']!=old.get('state'):
    command('logger','-t','daemon-coverage-guard','--',policy['name']+': '+out['state']+'; '+('; '.join(out['changes']) or out.get('reason','Scheduled coverage check completed')))
   print(json.dumps(out))
  if Path('/etc/daemon/coverage-maintenance').exists():out.update(state='maintenance',reason='Explicit maintenance override present');save();return
  if delivery_due(out['delivery_probe'],now):out['delivery_probe']=submit_delivery_probe(policy['role'],now)
  if CONF.is_symlink() or not CONF.is_file():out.update(reason='Agent configuration missing or symlinked; no automatic replacement');save();return
  text=CONF.read_text();meta=CONF.stat()
  try:missing=missing_paths(text,LOG_PATHS if policy['role']=='log' else [])
  except ET.ParseError:out.update(reason='Invalid XML; retained configuration, no restart');save();return
  out['configuration_valid']=command('/var/ossec/bin/wazuh-logcollector','-t').returncode==0
  active=command('systemctl','is-active','wazuh-agent').stdout.strip();enabled=command('systemctl','is-enabled','wazuh-agent').stdout.strip();out.update(agent_state=active,boot_state=enabled,missing_approved_log_paths=missing)
  if not out['configuration_valid']:out.update(reason='Agent validation failed; no restart');save();return
  if enabled in ['masked','masked-runtime']:out.update(state='maintenance',reason='Agent is masked; respected operator override');save();return
  if active in ['activating','deactivating','reloading']:out.update(reason='Agent is transitioning; deferred');save();return
  needs=bool(missing) or active!='active' or enabled=='disabled'
  if needs and not permitted(history,now):out.update(state='held',reason='Recovery limited to three attempts per day, at least thirty minutes apart');save();return
  backup=None
  if needs:
   out['actions'].append({'at':now,'action':'bounded-agent-recovery','result':'attempted'});save()
   try:
    if missing:
     backup=ROOT/('ossec.conf.'+str(int(now)));shutil.copy2(CONF,backup);backup.chmod(0o600)
     atomic(CONF,candidate(text,missing),meta.st_mode&0o777,(meta.st_uid,meta.st_gid))
     if command('/var/ossec/bin/wazuh-logcollector','-t').returncode:raise RuntimeError('configuration validation')
     out['changes'].append('Restored approved source subscriptions')
    if enabled=='disabled':
     if command('systemctl','enable','wazuh-agent').returncode:raise RuntimeError('service enable')
     out['changes'].append('Enabled agent at boot')
    if missing or active!='active':
     if command('systemctl','restart' if missing else 'start','wazuh-agent',timeout=35).returncode:raise RuntimeError('agent recovery')
     out['changes'].append('Recovered Wazuh agent service')
    if command('systemctl','is-active','--quiet','wazuh-agent').returncode:raise RuntimeError('post-recovery validation')
    out['actions'][-1]['result']='verified';out['agent_state']='active';out['missing_approved_log_paths']=[]
   except Exception:
    if backup:
     atomic(CONF,text,meta.st_mode&0o777,(meta.st_uid,meta.st_gid));command('systemctl','restart','wazuh-agent',timeout=35)
    out['actions'][-1]['result']='failed';out.update(state='failed',reason='Recovery failed; configuration restored when changed');save();return
  out.update(state='healthy',reason='Agent running; configuration validates; approved source subscriptions present');save()
if __name__=='__main__':
 try:run()
 except Exception:
  print(json.dumps({'state':'failed','observed_at':time.time(),'reason':'Coverage guard could not complete; inspect the local unit'}));raise SystemExit(1)
