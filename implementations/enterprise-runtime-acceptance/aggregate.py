#!/usr/bin/python3
"""Fixed read-only collection of autonomous recovery receipts."""
import concurrent.futures,json,pathlib,subprocess,shlex,time,os,re,datetime
TARGETS=[('CTRL-01',None,None),('DAEMON-LOG-01','192.168.80.21',None),('DAEMON-MON-01','192.168.80.22',None),('DAEMON-CA-ISSUING','192.168.80.20',None),('FORGE-01','192.168.80.10',None),('PLEX-01','192.168.20.25',None),('MEDIA-OPS-01','192.168.20.26',None),('MEDIA-DOWNLOAD-01','192.168.70.26',None),('DAEMON-OPS-01','192.168.80.10',540),('DAEMON-GIT-01','192.168.80.10',541)]
READ="import pathlib;print(pathlib.Path('/var/lib/daemon/coverage-guard/current.json').read_text())"
def collect(target):
 name,address,vmid=target;args=['python3','-c',READ]
 if vmid:args=['qm','guest','exec',str(vmid),'--timeout','10','--',*args]
 if address:args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=4','root@'+address,shlex.join(args)]
 try:
  r=subprocess.run(args,capture_output=True,text=True,timeout=18);assert r.returncode==0 and len(r.stdout)<65536;v=json.loads(r.stdout)
  if vmid:assert v.get('exitcode')==0;v=json.loads(v['out-data'])
  stale=not 0<=time.time()-v.get('observed_at',0)<1200
  return {'name':name,'state':'stale' if stale else v.get('state','unknown'),'observed_at':v.get('observed_at'),'configuration_valid':v.get('configuration_valid'),'agent_state':v.get('agent_state'),'reason':v.get('reason'),'changes':v.get('changes',[]),'actions':v.get('actions',[])[-10:],'delivery_probe':v.get('delivery_probe',{})}
 except Exception:return {'name':name,'state':'unavailable','reason':'Recovery receipt unavailable; no remote action attempted'}
def prepare_delivery(rows,previous,now):
 pending={};old={x['name']:x for x in previous.get('hosts',[])}
 for row in rows:
  row['collection_state']=row['state'];probe=row.pop('delivery_probe',{});age=now-probe.get('started_at',0);prior=old.get(row['name'],{}).get('delivery',{})
  delivery={'state':'not-submitted','started_at':probe.get('started_at'),'last_verified_at':prior.get('last_verified_at')}
  if probe.get('submitted') and re.fullmatch(r'[a-f0-9]{32}',probe.get('probe_id','')):
   delivery['probe_id']=probe['probe_id']
   if not 0<=age<1800:delivery['state']='stale'
   elif prior.get('probe_id')==probe['probe_id'] and prior.get('state')=='verified' and probe['started_at']<=prior.get('last_verified_at',0)<=now:delivery={**prior,'cached':True}
   else:
    delivery['state']='pending';pending[row['name']]=probe
  row['delivery']=delivery
 return pending
def query_delivery(probes):
 if not probes:return {}
 try:
  worker=pathlib.Path('/usr/local/libexec/daemon-delivery-query.py').read_text()
  args=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=4','root@192.168.80.12','python3 -c '+shlex.quote(worker)]
  r=subprocess.run(args,input=json.dumps(probes),capture_output=True,text=True,timeout=20);assert r.returncode==0 and len(r.stdout)<65536
  v=json.loads(r.stdout);assert isinstance(v.get('sources'),dict);return v
 except Exception:return {'checked_at':time.time(),'sources':{name:{'state':'query-failed'} for name in probes}}
def finish_delivery(rows,result):
 for row in rows:
  delivery=row['delivery'];found=result.get('sources',{}).get(row['name'])
  if found:
   delivery.update(found,checked_at=result['checked_at'],cached=False)
   age=result['checked_at']-delivery.get('started_at',0)
   if found['state']=='unverified' and found.get('indexed_count')==0 and not found.get('partial',True) and 0<=age<120:
    delivery['state']='pending';delivery['index_grace_seconds_remaining']=round(120-age,1)
   if found['state']=='verified':delivery['last_verified_at']=result['checked_at']
  if row['collection_state']=='healthy':
   if delivery['state']=='verified':
    stamp=datetime.datetime.fromtimestamp(delivery['last_verified_at'],datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    row['reason']='Agent and subscriptions healthy; test log delivery to Security Onion verified '+stamp+'. Checks every 15 minutes; evidence expires after 30 minutes. This does not prove every event type.'
   else:
    row['state']='review'
    if delivery.get('index_grace_seconds_remaining') is not None:
     row['reason']='New Security Onion test log is awaiting indexing within the 120-second grace period. Delivery is pending, not verified; the next scheduled check will confirm arrival. No restart is triggered.'
    else:row['reason']='Agent and subscriptions healthy; Security Onion test log delivery '+delivery['state']+'. No automatic restart is triggered by a missing test log.'
def main():
 p=pathlib.Path('/opt/daemon/state/phoenix/coverage-remediation-current.json')
 try:previous=json.loads(p.read_text())
 except (OSError,ValueError):previous={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(collect,TARGETS))
 pending=prepare_delivery(rows,previous,time.time());finish_delivery(rows,query_delivery(pending))
 d={'available':True,'observed_at':time.time(),'hosts':rows,'delivery_summary':{state:sum(x['delivery']['state']==state for x in rows) for state in ['verified','pending','unverified','stale','not-submitted','query-failed','identity-review']},'policy':{'interval_seconds':300,'jitter_seconds':60,'delivery_probe_interval_seconds':900,'delivery_evidence_max_age_seconds':1800,'delivery_index_grace_seconds':120,'cooldown_seconds':1800,'max_attempts_per_day':3,'maintenance_override':'/etc/daemon/coverage-maintenance','excluded_actions':['Passwords','Firewall or routes','Appliance or manager restarts','Operating-system updates','Guest power changes']}}
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d));t.chmod(0o640);os.replace(t,p)
 print(json.dumps({'checked':len(rows),'healthy':sum(x['state']=='healthy' for x in rows),'delivery_summary':d['delivery_summary']}))
if __name__=='__main__':main()
