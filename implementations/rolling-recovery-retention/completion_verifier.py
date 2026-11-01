"""Unattended read-only replication metadata gate. Never changes data or cuts over."""
import json,subprocess,time,os
from pathlib import Path
from truenas_api_client import Client
BASE=Path('/mnt/caladan/enterprise/operations/arrakis-migration')
TARGET='caladan/enterprise/arrakis-recovery/production/'
PROPS=['acltype','aclmode','aclinherit','recordsize','xattr','casesensitivity']
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=45).strip()

def scheduled_check(tasks,snapshots,relative_datasets,now):
 from datetime import datetime,timedelta
 from zoneinfo import ZoneInfo
 tz=ZoneInfo('America/New_York');local=datetime.fromtimestamp(now,tz)
 first=datetime(2026,10,21,1,50,tzinfo=tz)
 if local<first:return {'state':'WAITING_FIRST_WINDOW','first_due_at':first.isoformat(),'observed_at':now}
 deadline=datetime.combine(local.date(),datetime.min.time(),tzinfo=tz).replace(hour=1,minute=50,fold=0)
 day=local.date() if now>=deadline.timestamp() else (local-timedelta(days=1)).date()
 midnight=datetime.combine(day,datetime.min.time(),tzinfo=tz)
 snapshot='auto-'+midnight.strftime('%Y-%m-%d_%H-%M')
 missing=sum(TARGET+n+'@'+snapshot not in snapshots for n in relative_datasets)
 # Tasks are staggered 01:00 through 01:35. The existing acceptance deadline is 01:50.
 # A newer active copy must not erase evidence for the last completed midnight window.
 active_deadline=deadline.replace(fold=local.fold)
 window_start=active_deadline.replace(hour=1,minute=0)
 in_window=window_start.timestamp()<=now<active_deadline.timestamp()
 issues=[];active=0;completed=0
 for task in tasks:
  if not task.get('enabled') or not task.get('auto'):issues.append('schedule_disabled');continue
  state=task.get('state') or {};native=state.get('state')
  date=state.get('datetime')
  if isinstance(date,dict):stamp=date.get('$date',0)/1000
  elif hasattr(date,'timestamp'):stamp=date.timestamp()
  else:stamp=0
  if native in ['ERROR','FAILED','ABORTED','HOLD']:
   issues.append('scheduled_task_failed');continue
  if native in ['RUNNING','WAITING']:
   started=(task.get('job') or {}).get('time_started')
   if isinstance(started,dict):started_at=started.get('$date',0)/1000
   elif hasattr(started,'timestamp'):started_at=started.timestamp()
   else:started_at=0
   # During the repeated hour require a new native job; a carried-over first run is overdue.
   fresh_fold=not local.fold or window_start.timestamp()<=started_at<=now+60
   if in_window and fresh_fold and midnight.timestamp()+3600<=stamp<=now+60:active+=1
   else:issues.append('scheduled_task_overdue_or_unverified')
  elif native=='FINISHED' and midnight.timestamp()+3600<=stamp<=now+60:completed+=1
  else:issues.append('scheduled_task_not_completed')
 state='FAIL' if missing or issues else 'IN_PROGRESS' if active else 'PASS'
 return {'state':state,'observed_at':now,'expected_snapshot':snapshot,'expected_datasets':len(relative_datasets),'missing_snapshots':missing,'issues':sorted(set(issues)),'active_tasks':active,'completed_tasks':completed,'expected_tasks':len(tasks),'window_active':in_window,'completion_deadline_local':active_deadline.isoformat(),'scope':'Native scheduled task completion and expected midnight snapshot presence; not file-content or application restore verification.'}

def rolling_expected(properties, source_snapshots, snapshot):
 expected={}
 for n in properties:
  assert n.startswith('Datastore00/')
  live=n.replace('Datastore00/','Datastore00/encrypted/',1)+'@'+snapshot
  assert live in source_snapshots, 'Required current source snapshot missing'
  expected[n+'@'+snapshot]={'guid':source_snapshots[live]}
 assert len(expected)==13,'Expected thirteen production datasets'
 return expected

def collect():
 source=json.loads((BASE/'source-verification-manifest.json').read_text())
 with Client(log_py_exceptions=False) as c:
  tasks=c.call('replication.query',[['name','^','Arrakis encrypted recovery copy']])
  assert len(tasks)==8,'Expected eight tasks'
  pool=c.call('pool.query',[['name','=','caladan']])[0]
  assert pool['healthy'] and pool['status']=='ONLINE','Destination pool unhealthy'
 snapshots={}
 for line in run('zfs','list','-H','-p','-r','-t','snapshot','-o','name,guid',TARGET.rstrip('/')).splitlines():
  n,g=line.split('\t');snapshots[n]=g
 properties={}
 for line in run('zfs','get','-H','-p','-r','-t','filesystem,volume','-o','name,property,value',','.join(PROPS+['encryption','keystatus','readonly','receive_resume_token']),TARGET.rstrip('/')).splitlines():
  n,k,v=line.split('\t');properties.setdefault(n,{})[k]=('present' if v!='-' else 'absent') if k=='receive_resume_token' else v
 # Validate unchanged source/destination contracts even when acceptance waits for copying.
 for task in tasks:
  assert len(task['source_datasets'])==1,'Expected one source per recovery task'
  src=task['source_datasets'][0];assert src.startswith('Datastore00/')
  relative=src.removeprefix('Datastore00/encrypted/') if src.startswith('Datastore00/encrypted/') else src.removeprefix('Datastore00/')
  assert task['target_dataset']==TARGET+relative,'Unexpected recovery destination'
 rows=[];production=all(t['source_datasets'][0].startswith('Datastore00/encrypted/') for t in tasks)
 scheduled=scheduled_check(tasks,snapshots,[n.removeprefix('Datastore00/') for n in source['properties']],time.time()) if production else None
 if production:
  if scheduled['state']!='PASS':
   rows=[{'dataset':t['source_datasets'][0].removeprefix('Datastore00/encrypted/'),'state':'WAITING_FOR_TRANSFER' if t['state'].get('state') in ['RUNNING','WAITING'] else 'NOT_CHECKED_SCHEDULE_GATE'} for t in tasks]
   return {'observed_at':time.time(),'state':'WAITING_FOR_TRANSFER' if scheduled['state']=='IN_PROGRESS' else 'FAIL','phase':'production_recovery','verification_mode':'rolling_source_guid_v3','scheduled_recovery':scheduled,'datasets':rows,'cutover_approved':False,'reason_code':'scheduled_transfer_in_progress' if scheduled['state']=='IN_PROGRESS' else 'scheduled_recovery_gate_failed','scope':'Schedule and expected snapshot presence inspected. Source/destination GUID and property acceptance are deferred until scheduled jobs finish; not restore readiness.'}
  import logging
  logging.disable(logging.CRITICAL)
  from zettarepl.transport.create import create_transport
  with Client(log_py_exceptions=False) as c:
   definition,holds=c.call('zettarepl.get_definition')
  transport=create_transport(definition['replication-tasks']['task_'+str(tasks[0]['id'])]['transport'])
  shell=transport.shell(transport)
  try:
   current=dict(line.split('\t') for line in shell.exec(['zfs','list','-Hpr','-t','snapshot','-o','name,guid','Datastore00/encrypted']).strip().splitlines())
  finally:shell.close()
  source['snapshots']=rolling_expected(source['properties'],current,scheduled['expected_snapshot'])
 for task in tasks:
  assert len(task['source_datasets'])==1
  src=task['source_datasets'][0];assert src.startswith('Datastore00/')
  # Manifest describes the retained migration baseline; normalize only the known live prefix.
  name=src.removeprefix('Datastore00/encrypted/') if src.startswith('Datastore00/encrypted/') else src.removeprefix('Datastore00/')
  dst=TARGET+name;assert task['target_dataset']==dst,'Unexpected recovery destination'
  src='Datastore00/'+name
  expected={n:v for n,v in source['snapshots'].items() if n.startswith(src+'@') or n.startswith(src+'/')}
  assert expected and (production or src+'@'+source['migration_snapshot'] in expected)
  state=task['state'].get('state')
  if state!='FINISHED':
   rows.append({'dataset':name,'state':'TRANSFER_FAILED' if state in ['ERROR','FAILED','ABORTED','HOLD'] else 'WAITING_FOR_TRANSFER'});continue
  missing=sum(TARGET+n.removeprefix('Datastore00/') not in snapshots for n in expected)
  mismatched=sum(snapshots.get(TARGET+n.removeprefix('Datastore00/'))!=v['guid'] for n,v in expected.items() if TARGET+n.removeprefix('Datastore00/') in snapshots)
  differences=[]
  for n,values in source['properties'].items():
   if n!=src and not n.startswith(src+'/'):continue
   actual=properties.get(TARGET+n.removeprefix('Datastore00/'))
   if actual is None:differences.append('missing_dataset');continue
   differences.extend(k for k in PROPS if values[k]!=actual.get(k))
   if actual['encryption']=='off' or actual['keystatus']!='available':differences.append('encryption')
   if actual['readonly']!='on':differences.append('readonly')
   if actual['receive_resume_token']!='absent':differences.append('partial_receive')
  rows.append({'dataset':name,'state':'FAIL' if missing or mismatched or differences else 'PASS','expected_snapshots':len(expected),'missing_snapshots':missing,'mismatched_snapshot_guids':mismatched,'property_issues':sorted(set(differences))})
 state='FAIL' if any(x['state'] in ['FAIL','TRANSFER_FAILED'] for x in rows) else 'READY_FOR_CONTENT_VERIFICATION' if all(x['state']=='PASS' for x in rows) else 'WAITING_FOR_TRANSFER'
 if production and state=='READY_FOR_CONTENT_VERIFICATION':state='RECOVERY_METADATA_VERIFIED'
 scheduled=scheduled_check(tasks,snapshots,[n.removeprefix('Datastore00/') for n in source['properties']],time.time()) if production else None
 return {'scheduled_recovery':scheduled,'observed_at':time.time(),'phase':'production_recovery' if production else 'migration','verification_mode':'rolling_source_guid_v3' if production else 'historical_baseline','baseline_snapshot':scheduled['expected_snapshot'] if production else source['migration_snapshot'],'state':state,'datasets':rows,'cutover_approved':False,'scope':'Current scheduled source/destination snapshot GUIDs, filesystem properties, encryption, readonly and resume-state checks; immutable historical manifest retained for property baseline. Not file-content or application restore verification. Content and isolated restore acceptance remain separate.'}
def main():
 try:r=collect()
 except Exception as e:r={'observed_at':time.time(),'state':'CHECK_FAILED','error_type':type(e).__name__,'cutover_approved':False}
 p=Path('/var/run/daemon-arrakis-verification.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2)+'\n');tmp.chmod(0o644);os.replace(tmp,p)
if __name__=='__main__':main()
