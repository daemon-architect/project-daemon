#!/usr/bin/env python3
"""Bounded, autonomous power and service recovery for explicitly declared lab VMs."""
import fcntl,json,os,shlex,subprocess,time
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
TARGETS={620:('RANGE-SRV-APP01',['nginx','daemon-range-app']),621:('RANGE-SRV-DB01',['postgresql']),622:('RANGE-SRV-FILE01',['smbd']),630:('RANGE-DMZ-WEB01',['nginx']),642:('RANGE-LNX001',[]),650:('RANGE-RED01',[]),660:('RANGE-SENSOR01',['suricata'])}

def atomic(path,value):
 temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value));os.chmod(temp,0o640);os.replace(temp,path)

def reconcile():
 policy=json.loads((ROOT/'lab-policy.json').read_text())
 state_path=ROOT/'lab-reconciliation.json'
 try:state=json.loads(state_path.read_text())
 except (OSError,ValueError):state={'history':[],'attempts':{}}
 state.update(observed_at=time.time(),enabled=policy.get('enabled') is True)
 if not state['enabled']:
  atomic(state_path,state);return
 # One decision per target per observation; no production targets or network changes.
 payload={'targets':{str(k):{'name':v[0],'services':v[1]} for k,v in TARGETS.items()},'desired':policy['desired_power'],
          'attempts':state.get('attempts',{}),'now':time.time(),'holds':[v for ids in policy.get('maintenance_holds',{}).values() for v in ids]}
 code=r'''
import json,subprocess,time,concurrent.futures
payload=json.loads(PAYLOAD)
guests={g['vmid']:g for g in json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--type','vm','--output-format','json']))}
def reconcile(entry):
 textid,target=entry;vmid=int(textid);g=guests.get(vmid);events=[]
 if vmid in payload.get('holds',[]):return {'vmid':vmid,'status':'bulk-maintenance','events':[]}
 recent=[t for t in payload['attempts'].get(textid,[]) if t>payload['now']-3600]
 if len(recent)>=3:return {'vmid':vmid,'status':'retry-budget-exhausted','events':[]}
 if not g or g.get('name')!=target['name'] or g.get('type')!='qemu' or g.get('template'):return {'vmid':vmid,'status':'target-identity-mismatch','events':[]}
 if payload['desired'].get(textid)!='running':return {'vmid':vmid,'status':'intentionally-stopped','events':[]}
 if g['status']=='stopped':
  guard=subprocess.run(['python3','/var/lib/daemon/resource-policy/preflight.py',str(vmid),'--start'],capture_output=True,timeout=30)
  if guard.returncode:return {'vmid':vmid,'status':'fixed-resource-admission-failed','events':[]}
  if vmid==650 and subprocess.run(['python3','/var/lib/daemon/lab-security/preflight.py','650'],capture_output=True,timeout=30).returncode:return {'vmid':vmid,'status':'sandbox-boundary-unverified','events':[]}
  p=subprocess.run(['qm','start',str(vmid)],capture_output=True,timeout=40)
  events.append({'action':'start_guest','succeeded':p.returncode==0})
  return {'vmid':vmid,'status':'boot-requested','events':events}
 if g['status']!='running':return {'vmid':vmid,'status':'power-transition','events':[]}
 probe="""import json,subprocess
from pathlib import Path
p=Path('/opt/daemon/range/bootstrap-state.json')
if not p.exists() or json.loads(p.read_text()).get('status')!='ready':
 print(json.dumps({'status':'bootstrap-not-ready','events':[]}));raise SystemExit(0)
events=[]
for unit in SERVICES:
 if subprocess.run(['systemctl','is-active','--quiet',unit]).returncode:
  p=subprocess.run(['systemctl','restart',unit],capture_output=True,timeout=20)
  verified=p.returncode==0 and subprocess.run(['systemctl','is-active','--quiet',unit]).returncode==0
  events.append({'action':'restart_service','service':unit,'succeeded':verified})
print(json.dumps({'status':'verified' if not events or all(e['succeeded'] for e in events) else 'recovery-failed','events':events}))
""".replace('SERVICES',repr(target['services']))
 try:
  p=subprocess.run(['qm','guest','exec',str(vmid),'--timeout','25','--','python3','-c',probe],capture_output=True,text=True,timeout=30,check=True)
  result=json.loads(p.stdout)
  if result.get('exitcode') or not result.get('exited'):raise ValueError('Probe failed')
  return {'vmid':vmid,**json.loads(result['out-data'])}
 except Exception:return {'vmid':vmid,'status':'guest-agent-unavailable','events':[]}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:print(json.dumps(list(pool.map(reconcile,payload['targets'].items()))))
'''.replace('PAYLOAD',repr(json.dumps(payload)))
 try:
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10','python3 -c '+shlex.quote(code)],capture_output=True,text=True,timeout=70,check=True)
  decisions=json.loads(p.stdout);state['targets']=decisions;state.pop('error',None)
  for decision in decisions:
   key=str(decision['vmid'])
   state['attempts'][key]=[t for t in state['attempts'].get(key,[]) if t>time.time()-3600]
   if decision.get('events'):
    state['attempts'][key].append(time.time())
    record={'timestamp':time.time(),**decision};state['history'].append(record)
    with (ROOT/'lab-reconciliation-audit.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
  state['history']=state['history'][-50:]
 except Exception:state['error']='Forge reconciliation unavailable; no corrective result verified'
 atomic(state_path,state)
def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 with (ROOT/'control.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  reconcile()
if __name__=='__main__':main()
