#!/usr/bin/python3
"""Fixed read-only collection of autonomous recovery receipts."""
import concurrent.futures,json,pathlib,subprocess,shlex,time,os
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
  return {'name':name,'state':'stale' if stale else v.get('state','unknown'),'observed_at':v.get('observed_at'),'configuration_valid':v.get('configuration_valid'),'agent_state':v.get('agent_state'),'reason':v.get('reason'),'changes':v.get('changes',[]),'actions':v.get('actions',[])[-10:]}
 except Exception:return {'name':name,'state':'unavailable','reason':'Recovery receipt unavailable; no remote action attempted'}
def main():
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(collect,TARGETS))
 d={'available':True,'observed_at':time.time(),'hosts':rows,'policy':{'interval_seconds':300,'jitter_seconds':60,'cooldown_seconds':1800,'max_attempts_per_day':3,'maintenance_override':'/etc/daemon/coverage-maintenance','excluded_actions':['Passwords','Firewall or routes','Appliance or manager restarts','Operating-system updates','Guest power changes']}}
 p=pathlib.Path('/opt/daemon/state/phoenix/coverage-remediation-current.json');t=p.with_suffix('.tmp');t.write_text(json.dumps(d));t.chmod(0o640);os.replace(t,p)
 print(json.dumps({'checked':len(rows),'healthy':sum(x['state']=='healthy' for x in rows)}))
if __name__=='__main__':main()
