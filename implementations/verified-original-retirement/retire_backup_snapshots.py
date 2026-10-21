"""Remove four superseded source migration snapshots; retain matched scheduled recovery baseline."""
import json,subprocess,sys,pathlib,time
v=json.load(sys.stdin);root='Datastore00/encrypted/BACKUP';names=['encrypted-working-20261019T193449Z','encrypted-catchup-20261020T133738Z','encrypted-final-20261020T204833Z','production-recovery-20261020T232056Z']
def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE,timeout=180).strip()
b=pathlib.Path('/var/lib/daemon/arrakis-local-encryption/retirement');r=json.loads((b/'receipt.json').read_text());assert r['state']=='ORIGINALS_RETIRED'
assert v['gate']['state']=='RECOVERY_METADATA_VERIFIED' and v['gate']['scheduled_recovery']['state']=='PASS' and 0<=time.time()-v['gate']['observed_at']<600
assert v['backup_counts_verified'];baseline=v['gate']['scheduled_recovery']['expected_snapshot'];assert baseline.startswith('auto-')
assert cmd('zfs','get','-Hp','-o','value','guid',root+'@'+baseline)==v['recovery_guid']
assert cmd('zpool','list','-H','-o','health','Datastore00')=='ONLINE'
assert cmd('zfs','get','-Hp','-o','value','keystatus',root)=='available'
assert cmd('zfs','get','-Hp','-o','value','mounted',root)=='yes'
existing=set(cmd('zfs','list','-Hr','-t','snapshot','-o','name',root).splitlines());candidates=[root+'@'+n for n in names if root+'@'+n in existing]
for s in candidates:assert cmd('zfs','holds','-H',s)=='','Protected snapshot'
assert not any(x in candidates for x in cmd('zfs','get','-H','-t','filesystem,volume','-o','value','origin').splitlines()),'Dependent clone'
result={'observed_at':time.time(),'apply':v['apply'],'candidate_count':len(candidates),'retained_common_baseline':baseline,'deleted':0,'destination_modified':False}
if v['apply']:
 for s in candidates:
  cmd('zfs','destroy',s);result['deleted']+=1
  p=b/'backup-snapshot-retirement.json';p.write_text(json.dumps(result,indent=2));p.chmod(0o600)
 assert cmd('zfs','get','-Hp','-o','value','guid',root+'@'+baseline)==v['recovery_guid']
result['snapshot_held_bytes_after']=int(cmd('zfs','get','-Hp','-o','value','usedbysnapshots',root));print(json.dumps(result))
