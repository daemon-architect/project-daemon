#!/usr/bin/python3
"""Native checks for a fresh model with intentionally unprovisioned inputs."""
import argparse,hashlib,json,os,pathlib,pwd,subprocess,time
B=pathlib.Path(__file__).resolve().parent
def props(unit):
 raw=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','-p','UnitFileState','-p','NextElapseUSecRealtime','-p','User','-p','Group'],text=True)
 return dict(x.split('=',1) for x in raw.splitlines() if '=' in x)
def timer_future(unit,wait=12):
 deadline=time.monotonic()+wait
 while True:
  value=props(unit)
  if value.get('ActiveState')!='active' or value.get('UnitFileState')!='enabled':return False
  next_value=value.get('NextElapseUSecRealtime')
  if next_value:
   try:next_at=float(subprocess.check_output(['date','--date',next_value,'+%s.%N'],text=True))
   except (ValueError,subprocess.CalledProcessError):return False
   if next_at>time.time():return True
  if time.monotonic()>=deadline:return False
  time.sleep(.2)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--expected-current-source',action='append',choices=['services'],default=[]);args=parser.parse_args();expected=set(args.expected_current_source)
 rows=[]
 def check(name,ok):rows.append({'name':name,'passed':bool(ok)})
 manifest=json.loads((B/'SOURCE-PROVENANCE.json').read_text())['files'];check('All eight installed source hashes match reviewed Git inputs',all(hashlib.sha256(pathlib.Path(r['destination']).read_bytes()).hexdigest()==r['sha256'] and pathlib.Path(r['destination']).stat().st_uid==0 and not pathlib.Path(r['destination']).stat().st_mode&0o022 for r in manifest))
 unit=props('daemon-phoenix-model.service');timer=props('daemon-phoenix-model.timer');check('Dedicated unprivileged model identity and web reader group',unit['User']=='phoenix-model' and unit['Group']=='phoenix-web' and pwd.getpwnam('phoenix-model').pw_uid>0)
 check('Native calendar timer enabled with a future deadline',timer_future('daemon-phoenix-model.timer'))
 script="import json,sys,time;sys.path.insert(0,'/opt/daemon/phoenix/api');import environment_api;v=environment_api.payload();print(json.dumps({'available':v['available'],'stale':v['stale'],'sources':v['sources'],'actions_enabled':v['limits']['actions_enabled'],'observed_at':v['observed_at']}))";p=subprocess.run(['runuser','-u','phoenix-web','--','python3','-B','-c',script],capture_output=True,text=True,check=True,timeout=20);data=json.loads(p.stdout);check('Actual API reader can read fresh model without root',data['available'] is True and data['stale'] is False);check('Upstream states match the explicitly configured source set',len(data['sources'])==11 and all(x['status']==('current' if x['id'] in expected else 'unknown') for x in data['sources']));check('Model grants no operational actions',data['actions_enabled'] is False)
 state=pathlib.Path('/var/lib/phoenix-model');check('Model output is readable but not writable by web group',state.stat().st_uid==pwd.getpwnam('phoenix-model').pw_uid and state.stat().st_mode&0o777==0o750 and (state/'current.json').stat().st_mode&0o777==0o640)
 case_script="import json,sys;sys.path.insert(0,'/opt/daemon/phoenix/api');import environment_api;v=environment_api.cases();print(json.dumps({'available':v['available'],'stale':v.get('stale'),'cases':len(v['cases']),'sources':v.get('sources',[])}))";q=subprocess.run(['runuser','-u','phoenix-web','--','python3','-B','-c',case_script],capture_output=True,text=True,check=True,timeout=20);cases=json.loads(q.stdout);check('Actual case post-step is readable and absent evidence stays unverified',cases['available'] is True and cases['stale'] is False and cases['cases']==0 and len(cases['sources'])==3 and not any(x['current'] for x in cases['sources']))
 old=data['observed_at'];deadline=time.monotonic()+70
 while time.monotonic()<deadline:
  if json.loads((state/'current.json').read_text()).get('observed_at',0)>old:break
  time.sleep(1)
 check('A later run occurs through the native timer without a manual refresh',json.loads((state/'current.json').read_text()).get('observed_at',0)>old)
 print(json.dumps({'observed_at':time.time(),'passed':all(x['passed'] for x in rows),'checks':rows,'scope':'Real installed model and API reader on a NIC-free fresh controller, with missing upstream producers. Not end-to-end producer or operational-action acceptance.'}));assert all(x['passed'] for x in rows)
if __name__=='__main__':main()
