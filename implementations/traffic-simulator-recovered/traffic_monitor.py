"""Read real GHOSTS process evidence and execute two bounded lab-only controls."""
import json,os,shlex,subprocess,time,argparse,fcntl
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
PROBE=r'''
import json,subprocess,time,re,socket,os
from pathlib import Path
root=Path('/opt/daemon/traffic');unit='daemon-ghosts-traffic.service'
text=Path('/etc/systemd/system/'+unit).read_text();rules={l.split('=',1)[0]:l.split('=',1)[1] for l in text.splitlines() if l.startswith(('IPAddressAllow=','IPAddressDeny='))};assert rules.get('IPAddressDeny')=='any' and set(rules.get('IPAddressAllow','').split())=={'<RANGE_DESTINATION_1>/32','<RANGE_WEB_IP>/32'},'Lab-only destination policy mismatch'
profiles={'balanced':['/','/api/assets','/health'],'browsing':['/'],'inventory':['/api/assets'],'health':['/health'],'mixed':['/','/api/assets','/health'],'files':['/health'],'database':['/health']};pace={'gentle':3000,'normal':1200,'busy':300}
assert POLICY['profile'] in profiles and POLICY['intensity'] in pace
urls=['http://<RANGE_WEB_IP>'+path for path in profiles[POLICY['profile']]]
timeline={'Status':'Run','TimeLineHandlers':[{'HandlerType':'BrowserFirefox','Initial':'','UtcTimeOn':'00:00:00','UtcTimeOff':'24:00:00','Loop':True,'TimeLineEvents':[{'Command':'browse','CommandArgs':urls,'DelayAfter':pace[POLICY['intensity']],'DelayBefore':0}]}]}
p=root/'ghosts/config/timeline.json';applied=root/'timeline-applied.json';desired={'profile':POLICY['profile'],'intensity':POLICY['intensity']}
try:previous=json.loads(applied.read_text())
except (OSError,ValueError):previous={}
changed=previous!=desired
active=subprocess.run(['systemctl','is-active','--quiet',unit]).returncode==0
if changed:
 subprocess.run(['systemctl','stop',unit],check=True)
 p.write_text(json.dumps(timeline));applied.write_text(json.dumps(desired));active=False
recoveryfile=root/'recovery-state.json'
try:recovery=json.loads(recoveryfile.read_text())
except (OSError,ValueError):recovery={'attempts':[]}
recovery['attempts']=[v for v in recovery.get('attempts',[]) if v>=time.time()-3600];recovery_limited=False
if ACTION=='start':recovery['attempts']=[]
if POLICY['should_run']:
 if not active and ACTION not in ('start','configure') and len(recovery['attempts'])>=3:recovery_limited=True
 else:
  if not active and ACTION not in ('start','configure'):recovery['attempts'].append(time.time())
  subprocess.run(['systemctl','enable','--now',unit],check=True,capture_output=True)
else:subprocess.run(['systemctl','disable','--now',unit],check=True,capture_output=True)
recoveryfile.write_text(json.dumps(recovery))
protocol_unit='daemon-protocol-traffic.service'
protocol_required=bool(POLICY['should_run'] and POLICY['profile'] in ('mixed','files','database'))
protocol_policy=root/'protocol-policy.json'
protocol_policy.write_text(json.dumps({'profile':POLICY['profile'],'intensity':POLICY['intensity']}));protocol_policy.chmod(0o640)
protocol_active=subprocess.run(['systemctl','is-active','--quiet',protocol_unit]).returncode==0
protocol_recovery=root/'protocol-recovery.json'
try:protocol_attempts=json.loads(protocol_recovery.read_text())
except (OSError,ValueError):protocol_attempts=[]
protocol_attempts=[v for v in protocol_attempts if v>=time.time()-3600]
if ACTION=='start':protocol_attempts=[]
if protocol_required:
 if not protocol_active and ACTION not in ('start','configure') and len(protocol_attempts)>=3:recovery_limited=True
 else:
  if not protocol_active and ACTION not in ('start','configure'):protocol_attempts.append(time.time())
  subprocess.run(['systemctl','start',protocol_unit],check=True,capture_output=True)
else:subprocess.run(['systemctl','stop',protocol_unit],check=True,capture_output=True)
protocol_recovery.write_text(json.dumps(protocol_attempts))
protocol_active=subprocess.run(['systemctl','is-active','--quiet',protocol_unit]).returncode==0

props=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','-p','SubState','-p','MainPID','-p','MemoryCurrent','-p','CPUUsageNSec','-p','ExecMainStartTimestampMonotonic','-p','User','-p','CPUQuotaPerSecUSec','-p','MemoryMax','-p','IPAddressAllow','-p','IPAddressDeny'],text=True)
props=dict(l.split('=',1) for l in props.splitlines() if '=' in l)
def number(v):
 try:return int(v)
 except (ValueError,TypeError):return None
now=time.time();start=number(props.get('ExecMainStartTimestampMonotonic'));uptime=float(Path('/proc/uptime').read_text().split()[0]);started=now-uptime+start/1000000 if start else None
p=root/'ghosts/logs/app.log';text='';truncated=False
if p.exists():
 with p.open('rb') as f:
  size=p.stat().st_size;truncated=size>262144;f.seek(max(0,size-262144));text=f.read(262144).decode(errors='replace')
requests=[];failures=[]
from datetime import datetime,timezone
for line in text.splitlines():
 try:at=datetime.strptime(line[:23],'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=timezone.utc).timestamp()
 except ValueError:continue
 if started and at<started-2:continue
 m=re.search(r'Http request to (http://<RANGE_WEB_IP>/[^\s]*) is (.+)',line)
 if m:requests.append({'timestamp':at,'url':m.group(1)[:180],'result':m.group(2)[:100],'success':m.group(2).strip()=='OK'})
 if any(v in line for v in ('Fatal exception','Could not','UnauthorizedAccessException')):failures.append({'timestamp':at,'message':'Simulator reported a startup or request failure; review its local service journal.'})
slice_props=dict(line.split('=',1) for line in subprocess.check_output(['systemctl','show','daemon-simulator.slice','-p','MemoryCurrent','-p','CPUUsageNSec'],text=True).splitlines() if '=' in line)
props.update(slice_props)
protocol_events=[]
protocol_log=Path('/var/lib/daemon-protocol-traffic/events.jsonl')
if protocol_log.exists():
 with protocol_log.open('rb') as stream:
  size=protocol_log.stat().st_size;stream.seek(max(0,size-131072));lines=stream.read(131072).decode(errors='replace').splitlines()
 for line in lines:
  try:event=json.loads(line)
  except ValueError:continue
  if started and event.get('timestamp',0)<started-2:continue
  if event.get('type') in ('smb','postgresql'):protocol_events.append(event)
requests.extend(protocol_events);requests.sort(key=lambda event:event['timestamp'])

proof={}
try:proof=json.loads((root/'confinement-verification.json').read_text())
except (OSError,ValueError):pass
print(json.dumps({'available':True,'vmid':642,'hostname':socket.gethostname(),'observed_at':now,'active':props.get('ActiveState')=='active' and (not protocol_required or protocol_active),'protocol_active':protocol_active,'protocol_required':protocol_required,'protocol_events':protocol_events[-12:],'traffic_types':['HTTP browsing','HTTP API reads']+(['SMB2 negotiation','PostgreSQL protocol negotiation'] if POLICY['profile']=='mixed' else ['SMB2 negotiation'] if POLICY['profile']=='files' else ['PostgreSQL protocol negotiation'] if POLICY['profile']=='database' else []),'process':props,'pid':number(props.get('MainPID')),'memory_bytes':number(props.get('MemoryCurrent')),'cpu_total_ns':number(props.get('CPUUsageNSec')),'started_at':started,'profile':'Lab web and protocol activity','requests_in_log_window':len(requests),'successes_in_log_window':sum(r['success'] for r in requests),'requests_last_minute':sum(r['timestamp']>=now-60 for r in requests),'recent_requests':requests[-12:][::-1],'recent_failures':failures[-5:],'log_window_truncated':truncated,'confinement':proof,'protocol_confinement':json.loads((root/'protocol-confinement.json').read_text()),'scope':'Simulator service only; whole-VM and upstream VLAN containment are not established here','allowed_destinations':['<RANGE_DESTINATION_1>','<RANGE_WEB_IP>']+(['<RANGE_DESTINATION_2>','<RANGE_DESTINATION_3>'] if protocol_required else []),'limits':{'cpu_quota_percent_of_one_core':25,'memory_max_bytes':536870912},'last_action':ACTION,'settings':POLICY,'recovery_limited':recovery_limited,'recovery_attempts_last_hour':len(recovery['attempts'])}))
'''
def collect(action=None,policy=None):
 probe='ACTION='+repr(action)+'\nPOLICY='+repr(policy)+'\n'+PROBE
 remote="import subprocess,json;g=json.loads(subprocess.check_output(['qm','config','642','--output-format','json'],text=True));assert g.get('name')=='RANGE-LNX001' and not g.get('template'),'Target identity changed';print(subprocess.check_output(['qm','guest','exec','642','--timeout','20','--','python3','-c',"+repr(probe)+"],text=True))"
 # qm config has no JSON option on some releases; use the supported pvesh configuration endpoint.
 remote=remote.replace("['qm','config','642','--output-format','json']","['pvesh','get','/nodes/forge-01/qemu/642/config','--output-format','json']")
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes','root@<FORGE_MANAGEMENT_IP>','python3 -c '+shlex.quote(remote)],capture_output=True,text=True,timeout=30)
 if p.returncode:raise RuntimeError('Forge traffic transport unavailable')
 result=json.loads(p.stdout)
 if not result.get('exited') or result.get('exitcode'):raise RuntimeError('Traffic probe or control rejected; verify guest availability and lab-only policy')
 return json.loads(result['out-data'])
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['start','pause','configure']);parser.add_argument('--job');args=parser.parse_args();ROOT.mkdir(exist_ok=True)
 with (ROOT/'traffic-requests'/'traffic-control.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  pending=ROOT/'traffic-requests'/'traffic-control-pending.json'
  if not args.action and pending.exists():
   request=json.loads(pending.read_text());assert request.get('action') in ('start','pause','configure') and isinstance(request.get('id'),str),'Invalid fixed traffic action';args.action=request['action'];args.job=request['id']
  try:old=json.loads((ROOT/'traffic-current.json').read_text())
  except (OSError,ValueError):old={}
  settingsfile=ROOT/'traffic-policy.json'
  try:policy=json.loads(settingsfile.read_text())
  except (OSError,ValueError):policy={'profile':'balanced','intensity':'normal','duration_minutes':0,'business_hours':False,'enabled':True,'ends_at':None}
  if args.action=='configure':policy.update(request.get('settings',{}));policy['ends_at']=time.time()+policy['duration_minutes']*60 if policy['enabled'] and policy['duration_minutes'] else None
  if args.action=='start':policy['enabled']=True;policy['ends_at']=time.time()+policy['duration_minutes']*60 if policy['duration_minutes'] else None
  if args.action=='pause':policy['enabled']=False;policy['ends_at']=None
  expired=bool(policy.get('ends_at') and time.time()>=policy['ends_at'])
  if expired:policy['enabled']=False
  from datetime import datetime
  from zoneinfo import ZoneInfo
  local=datetime.now(ZoneInfo('America/New_York'));hours=local.weekday()<5 and 9<=local.hour<17
  policy['should_run']=bool(policy['enabled'] and (not policy['business_hours'] or hours));policy['schedule_state']='Timed run finished' if expired else 'Paused by operator' if not policy['enabled'] else 'Waiting for New York business hours' if not policy['should_run'] else 'Running'
  try:
   data=collect(args.action,policy);settingsfile.write_text(json.dumps(policy));settingsfile.chmod(0o640);elapsed=data['observed_at']-old.get('observed_at',data['observed_at']);delta=(data.get('cpu_total_ns') or 0)-(old.get('cpu_total_ns') or 0);data['cpu_percent_of_one_core']=round(delta/elapsed/10000000,2) if elapsed>0 and delta>=0 and old.get('pid')==data.get('pid') else None
   if args.action:data['control_result']={'id':args.job,'action':args.action,'status':'succeeded','at':time.time()}
   elif old.get('control_result'):data['control_result']=old['control_result']
  except Exception as exc:
   data={**old,'available':False,'error':str(exc),'attempted_at':time.time()}
   if args.action:data['control_result']={'id':args.job,'action':args.action,'status':'failed','at':time.time(),'error':str(exc)}
  tmp=ROOT/'traffic-current.tmp';tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.replace(tmp,ROOT/'traffic-current.json')
  if args.action:
   pending.unlink(missing_ok=True)
   with (ROOT/'traffic-audit.jsonl').open('a') as f:f.write(json.dumps(data['control_result'])+'\n')
if __name__=='__main__':main()
