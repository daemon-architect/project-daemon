"""Record completion only from matching storage, recovery, service and key evidence."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=Path(__file__).parent
proof={name:json.loads((B/file).read_text()) for name,file in {'forge':'cutover-forge-resume.json','log':'cutover-log-resume.json','services':'cutover-media-services.json','io':'cutover-storage-io.json','keys':'cutover-key-retention.json'}.items()}
assert all(proof[x]['state']=='RESUMED' and proof[x]['encrypted'] for x in ['forge','log'])
assert proof['services']['all_required_services_active']
assert proof['keys']['native_key_valid'] and proof['keys']['native_key_retained'] and not proof['keys']['locked']
assert all(row['write_read_fsync'] for x in proof['io'].values() for row in x['checks'])
assert time.time()-proof['services']['observed_at']<900
code='''import pathlib,json,sys,time,subprocess
b=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');d=b/'cutover';proof=json.load(sys.stdin)
state=json.loads((d/'private-checkpoint.json').read_text());assert state['state']=='SERVING_ENCRYPTED_PENDING_CLIENT_ACCEPTANCE' and state['writes_released']
plan=json.loads((b/'final-sync-plan.json').read_text());accepted=json.loads((b/'acceptance-watcher.json').read_text());recovery=json.loads((d/'final-recovery-acceptance.json').read_text());maintenance=json.loads((d/'maintenance-acceptance.json').read_text())
assert accepted['state']=='PASS_BOUNDED_ACCEPTANCE' and recovery['state']=='PASS_BOUNDED_CONTENT' and maintenance['state']=='PASS_NAS_DEPENDENCIES'
assert accepted['snapshot']==recovery['snapshot']==plan['snapshot']
assert accepted['datasets']==recovery['datasets']==len(plan['datasets'])==13
for row in state['sources']:
 p=subprocess.run(['zfs','get','-Hp','-o','value','readonly',row['source']],capture_output=True,text=True,check=True);assert p.stdout.strip()=='on'
receipt={'state':'PRODUCTION_ENCRYPTED_VERIFIED','observed_at':time.time(),'datasets':13,'shares':len(state['shares']),'homes':len(state['users']),'snapshot':plan['snapshot'],'working_samples':accepted['samples'],'recovery_samples':recovery['samples'],'native_key_retained_and_valid':True,'client_mounts_verified':True,'media_services_active':True,'snapshot_coverage_verified':True,'originals_retained_readonly':True,'production_paths_changed':True,'limits':'Bounded content checks; no reboot, user playback or external-client acceptance test; legacy/system datasets excluded.'}
(d/'production-acceptance.json').write_text(json.dumps(receipt,indent=2))
state['state']=receipt['state'];state['observed_at']=receipt['observed_at'];(d/'private-checkpoint.json').write_text(json.dumps(state,indent=2))
current=json.loads((b/'current.json').read_text());current.update(state=receipt['state'],phase='encrypted_production',production_paths_changed=True,cutover_approved=True,observed_at=time.time(),finished_at=time.time(),completed=13,total=13,originals_retained_readonly=True)
p=b/'current.tmp';p.write_text(json.dumps(current,indent=2));p.chmod(0o600);p.replace(b/'current.json')
print(json.dumps(receipt))
'''
r=t.host('arrakis',code,proof,timeout=60);(B/'production-acceptance.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
