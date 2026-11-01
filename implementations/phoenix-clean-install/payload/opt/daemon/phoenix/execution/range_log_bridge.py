"""Bounded, redacted RANGE journal transport through Forge QGA; no network uplink."""
import json,subprocess,shlex,time,hashlib,sys,os
from pathlib import Path
sys.path.insert(0,'/opt/daemon/phoenix/api')
from alert_details import redact
ROOT=Path('/opt/daemon/state/phoenix')
TARGETS=(530,620,621,622,630,642,650,660,680,702)
PROBE=r'''import subprocess,json
args=['journalctl','--no-pager','-o','json','--output-fields=__CURSOR,__REALTIME_TIMESTAMP,_HOSTNAME,SYSLOG_IDENTIFIER,PRIORITY,MESSAGE','-n','40']
if CURSOR:args+=['--after-cursor',CURSOR]
else:args+=['--since','10 minutes ago']
p=subprocess.run(args,capture_output=True,text=True,timeout=8)
if p.returncode and CURSOR:
 args=['journalctl','--no-pager','-o','json','--output-fields=__CURSOR,__REALTIME_TIMESTAMP,_HOSTNAME,SYSLOG_IDENTIFIER,PRIORITY,MESSAGE','-n','40','--since','10 minutes ago'];p=subprocess.run(args,capture_output=True,text=True,timeout=8)
rows=[]
for l in p.stdout.splitlines():
 try:
  x=json.loads(l);m=x.get('MESSAGE','');x['MESSAGE']=m[:2048] if isinstance(m,str) else '[non-text journal message]';rows.append(x)
 except ValueError:pass
print(json.dumps({'available':p.returncode==0,'records':rows}))
'''
RECEIVER=r'''import json,sys,os,time
from pathlib import Path
x=json.load(sys.stdin);assert len(x)<=400
p=Path('/var/log/daemon-range-bridge.jsonl');data=''.join(json.dumps(v,separators=(',',':'))+'\n' for v in x)
assert len(data.encode())<1048576
# Rotate only this bridge's file; preserve up to four prior bounded files.
if p.exists() and p.stat().st_size+len(data.encode())>16*1024*1024:
 old=p.with_name(p.name+'.4')
 if old.exists():old.unlink()
 for i in (3,2,1):
  a=p.with_name(p.name+'.'+str(i))
  if a.exists():os.replace(a,p.with_name(p.name+'.'+str(i+1)))
 os.replace(p,p.with_name(p.name+'.1'))
with p.open('a') as f:f.write(data);f.flush();os.fsync(f.fileno())
p.chmod(0o640);print(json.dumps({'accepted':len(x)}))
'''
def forge(code,payload=None,timeout=30):
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10','python3 -c '+shlex.quote(code)],input=json.dumps(payload) if payload is not None else None,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Forge transport unavailable')
 return json.loads(p.stdout)
def guest(vmid,code,payload=None):
 remote='import subprocess,json,sys;print(subprocess.check_output('+repr(['qm','guest','exec',str(vmid),'--timeout','15']+(['--pass-stdin','1'] if payload is not None else [])+['--','python3','-c',code])+',input=sys.stdin.read() if '+repr(payload is not None)+' else None,text=True))'
 d=forge(remote,payload)
 if not d.get('exited') or d.get('exitcode') or d.get('out-truncated'):raise RuntimeError('Guest journal transport unavailable')
 return json.loads(d['out-data'])
def category(x):
 msg=x.get('MESSAGE','').lower();program=x.get('SYSLOG_IDENTIFIER','')
 if program=='daemon-lab-pipeline-validation':return 'pipeline-validation'
 if any(v in msg for v in ('authentication failure','failed password','invalid user')):return 'authentication-failure'
 if any(v in msg for v in ('failed to start','main process exited','failed with result')):return 'service-failure'
 try:priority=int(x.get('PRIORITY',6))
 except (TypeError,ValueError):priority=6
 return 'system-warning' if priority<=4 else 'activity'
def atomic(p,v):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(v));t.chmod(0o640);os.replace(t,p)
def main():
 ROOT.mkdir(exist_ok=True)
 statepath=ROOT/'range-log-bridge-cursors.json'
 try:state=json.loads(statepath.read_text())
 except (OSError,ValueError):state={}
 guests=forge("import subprocess,json;print(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'],text=True))")
 guests={g['vmid']:g for g in guests};events=[];coverage=[];pending={}
 for vmid in TARGETS:
  g=guests.get(vmid,{});item={'vmid':vmid,'hostname':g.get('name'),'route':'Forge guest-agent journal bridge','records':0}
  if not str(g.get('name','')).startswith('RANGE-') or g.get('template') or g.get('status')!='running':item['status']='not-running-or-ineligible';coverage.append(item);continue
  try:
   d=guest(vmid,'CURSOR='+repr(state.get(str(vmid)))+'\n'+PROBE)
   if not d['available']:raise RuntimeError('Journal unavailable')
   for x in d['records']:
    cursor=x.get('__CURSOR');identity=str(vmid)+':'+str(cursor)
    events.append(redact({'daemon':{'environment':'lab','hostname':g['name'],'vmid':vmid,'source':'journald','transport':'Forge guest agent','compartment':'sandbox' if vmid in (650,702) else 'dmz' if vmid==630 else 'enterprise-lab','event_id':hashlib.sha256(identity.encode()).hexdigest(),'source_time_us':x.get('__REALTIME_TIMESTAMP'),'program':x.get('SYSLOG_IDENTIFIER'),'category':category(x),'message':x.get('MESSAGE','')}}))
    if cursor:pending[str(vmid)]=cursor
   item.update(status='collected',records=len(d['records']),observed_at=time.time())
  except Exception:item['status']='guest-agent-or-journal-unavailable'
  coverage.append(item)
 if events:
  result=guest(670,RECEIVER,events)
  assert result.get('accepted')==len(events)
  state.update(pending);atomic(statepath,state)
 atomic(ROOT/'range-log-bridge-current.json',{'observed_at':time.time(),'accepted_records':len(events),'coverage':coverage,'native_agent_vmids':[700,701],'gaps':['VM703 requires a separate supported collection method'],'scope':'Bounded recent Linux journals; original guest logs retained; no sandbox uplink added'})
 print(json.dumps({'accepted_records':len(events),'reporting_guests':sum(v['status']=='collected' for v in coverage),'unavailable_guests':sum(v['status']=='guest-agent-or-journal-unavailable' for v in coverage)}))
if __name__=='__main__':main()
