"""Read-only snapshot identity and dataset-property checks; never approves cutover."""
import json,sys,time,hashlib
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
ROOT=Path(__file__).parent
SOURCE='Datastore00/'
TARGET='caladan/enterprise/arrakis-recovery/production/'
NAMES=['BACKUP','MEDIA','TIME_MACHINE_X','VM','ISO','daemon-logs','HOME','DATA']
SNAP='migration-encryption-20261018T135052Z'
PROPS=['acltype','aclmode','aclinherit','recordsize','xattr','casesensitivity']
source_code=r'''import json,subprocess
roots=NAMES;out={'snapshots':{},'properties':{},'migration_snapshot':SNAP}
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=30).strip()
for name in roots:
 root='Datastore00/'+name
 rows=[line.split('\t') for line in run('zfs','list','-H','-p','-r','-t','snapshot','-o','name,guid,creation',root).splitlines()]
 cutoff=next(int(row[2]) for row in rows if row[0]==root+'@'+SNAP)
 out['snapshots'].update({n:{'guid':guid,'creation':int(created)} for n,guid,created in rows if int(created)<=cutoff})
 for line in run('zfs','get','-H','-p','-r','-t','filesystem,volume','-o','name,property,value',','.join(PROPS),root).splitlines():
  n,k,v=line.split('\t');out['properties'].setdefault(n,{})[k]=v
print(json.dumps(out))
'''.replace('NAMES',repr(NAMES)).replace('SNAP',repr(SNAP)).replace('PROPS',repr(PROPS))
source=t.host('arrakis',source_code,timeout=90)
manifest=ROOT/'source-verification-manifest.json'
manifest.write_text(json.dumps(source,sort_keys=True));manifest.chmod(0o600)
dest_code=r'''import json,subprocess
from truenas_api_client import Client
out={'snapshots':{},'properties':{}}
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=30).strip()
with Client(log_py_exceptions=False) as c:
 tasks=c.call('replication.query',[['name','^','Arrakis encrypted recovery copy']])
 out['tasks']=[{'id':x['id'],'source':x['source_datasets'][0],'target':x['target_dataset'],'state':x['state'].get('state')} for x in tasks]
 pool=c.call('pool.query',[['name','=','caladan']])[0];out['pool_healthy']=pool['healthy'] and pool['status']=='ONLINE'
for line in run('zfs','list','-H','-p','-r','-t','snapshot','-o','name,guid',TARGET.rstrip('/')).splitlines():
 n,g=line.split('\t');out['snapshots'][n]=g
for line in run('zfs','get','-H','-p','-r','-t','filesystem,volume','-o','name,property,value',','.join(PROPS+['encryption','keystatus','readonly','receive_resume_token']),TARGET.rstrip('/')).splitlines():
 n,k,v=line.split('\t')
 if k=='receive_resume_token':v='present' if v!='-' else 'absent'
 out['properties'].setdefault(n,{})[k]=v
print(json.dumps(out))
'''.replace('TARGET',repr(TARGET)).replace('PROPS',repr(PROPS))
dest=access.run(dest_code,timeout=90)
results=[]
for name in NAMES:
 src=SOURCE+name;dst=TARGET+name;task=next(x for x in dest['tasks'] if x['source']==src)
 expected={n:v for n,v in source['snapshots'].items() if n.startswith(src+'@') or n.startswith(src+'/')}
 missing=[];different=[]
 for n,v in expected.items():
  target=TARGET+n[len(SOURCE):]
  if target not in dest['snapshots']:missing.append(n)
  elif dest['snapshots'][target]!=v['guid']:different.append(n)
 props=[];not_readonly=[];not_encrypted=[];partial=[]
 for n,values in source['properties'].items():
  if n!=src and not n.startswith(src+'/'):continue
  target=TARGET+n[len(SOURCE):];dv=dest['properties'].get(target)
  if not dv:continue
  for k in PROPS:
   if values[k]!=dv.get(k):props.append({'dataset':n,'property':k,'source':values[k],'destination':dv.get(k)})
  if dv['readonly']!='on':not_readonly.append(n)
  if dv['encryption']=='off' or dv['keystatus']!='available':not_encrypted.append(n)
  if dv['receive_resume_token']=='present':partial.append(n)
 assert expected and src+'@'+SNAP in expected
 complete=task['state']=='FINISHED'
 passed=complete and not any([missing,different,props,not_readonly,not_encrypted,partial]) and dest['pool_healthy']
 results.append({'dataset':name,'task_state':task['state'],'expected_snapshots':len(expected),'matched_snapshot_guids':len(expected)-len(missing)-len(different),'missing_snapshots':len(missing),'mismatched_snapshot_guids':len(different),'property_differences':props,'not_readonly_datasets':len(not_readonly),'encryption_unavailable_datasets':len(not_encrypted),'partial_receive_datasets':len(partial),'metadata_verification':'PASS' if passed else 'FAIL' if complete else 'WAITING_FOR_TRANSFER'})
receipt={'observed_at':time.time(),'read_only':True,'source_manifest_sha256':hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest(),'destination_pool_healthy':dest['pool_healthy'],'datasets':results,'all_metadata_verified':all(x['metadata_verification']=='PASS' for x in results),'content_restore_verified':False,'cutover_approved':False,'limits':'Snapshot GUID/property checks do not replace representative content, ACL and isolated recovery checks. Source applications were not quiesced.'}
(ROOT/'snapshot-coverage-verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
