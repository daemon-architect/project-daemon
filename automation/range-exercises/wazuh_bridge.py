"""Local Range Wazuh collector bridge; accepts only synthetic exercise records."""
import pathlib,json,sys,time,hashlib,fcntl
ROOT=pathlib.Path('/var/lib/daemon-owasp-evidence');LOG=pathlib.Path('/var/log/daemon-owasp.jsonl');ALERTS=pathlib.Path('/var/ossec/logs/alerts/alerts.json')
def main(v):
 run=v['id']
 if len(run)!=32 or any(c not in '0123456789abcdef' for c in run):raise ValueError()
 if v['exercise'] not in ['access','injection','logging']:raise ValueError()
 ROOT.mkdir(mode=0o700,exist_ok=True)
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  p=ROOT/(run+'.json');seen=set(json.loads(p.read_text())) if p.exists() else set();count=0
  for e in v.get('events',[])[-200:]:
   if e.get('event')!='authentication_failure' or v['exercise']!='logging':continue
   # Do not replay historical events into a live time-based detector.
   if not 0<=time.time()-float(e['at'])<=120:continue
   item={'daemon_run_id':run,'daemon_exercise':'logging','daemon_event':'authentication_failure','daemon_target':'RANGE-SRV-APP01','daemon_transport':'hypervisor evidence relay','original_timestamp':e['at']}
   key=hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()
   if key in seen:continue
   with LOG.open('a') as f:f.write(json.dumps(item)+'\n')
   seen.add(key);count+=1
  # Explicit exercise correlation; distinct from native Wazuh frequency state.
  boundary=max([e.get('at',0) for e in v.get('events',[]) if e.get('event')=='reset'],default=0)
  failures=[e for e in v.get('events',[]) if e.get('event')=='authentication_failure' and e.get('at',0)>=boundary and 0<=time.time()-e.get('at',0)<=60]
  if v['exercise']=='logging' and len(failures)>=3:
   key='burst:'+str(boundary)+':'+str(int(failures[0]['at']//60))
   if key not in seen:
    item={'daemon_run_id':run,'daemon_exercise':'logging','daemon_event':'authentication_burst','daemon_target':'RANGE-SRV-APP01','daemon_transport':'hypervisor evidence relay','failure_count':len(failures),'window_seconds':60,'correlation_engine':'bounded exercise relay'}
    with LOG.open('a') as f:f.write(json.dumps(item)+'\n')
    seen.add(key);count+=1
  p.write_text(json.dumps(sorted(seen)));p.chmod(0o600)
 alerts=[];f=ALERTS
 if f.exists():
  with f.open('rb') as stream:stream.seek(max(0,f.stat().st_size-1024*1024));lines=stream.read().splitlines()
  for line in lines:
   try:
    a=json.loads(line)
    if a.get('data',{}).get('daemon_run_id')==run:alerts.append({'timestamp':a.get('timestamp'),'rule_id':a.get('rule',{}).get('id'),'level':a.get('rule',{}).get('level'),'description':a.get('rule',{}).get('description')})
   except (ValueError,TypeError):pass
 return {'available':True,'relayed_new_events':count,'alerts':alerts[-30:],'checked_at':time.time(),'transport':'hypervisor evidence relay; not native endpoint-agent coverage'}
if __name__=='__main__':print(json.dumps(main(json.loads(sys.argv[1]))))
