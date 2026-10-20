"""Restore snapshot coverage after encrypted service cutover and verify NAS dependencies."""
import json,pathlib,time
from cutover_prepare import call,command
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');D=B/'cutover'
def main():
 d=json.loads((D/'private-checkpoint.json').read_text());assert d['state']=='SERVING_ENCRYPTED_PENDING_CLIENT_ACCEPTANCE' and d['writes_released']
 cfg=json.loads((B/'config.json').read_text());roots=[cfg['pool']+'/'+x for x in cfg['roots']]
 for row in d['sources']:
  assert command('zfs','get','-Hp','-o','value','readonly',row['source'])=='on'
  assert command('zfs','get','-Hp','-o','value','readonly',row['target'])=='off'
  assert command('zfs','get','-Hp','-o','value','mounted',row['target'])=='yes'
  assert command('zfs','get','-Hp','-o','value','encryptionroot',row['target'])==cfg['encrypted_parent']
  assert command('zfs','get','-Hp','-o','value','keystatus',row['target'])=='available'
 for row in d['shares']:
  current=call('sharing.'+row['kind']+'.query',[['id','=',row['id']]])[0]
  assert current['path']==row['new_path'] and current['enabled']==row['original']['enabled']
 for row in d['users']:assert call('user.query',[['id','=',row['id']]],{'select':['home']})[0]['home']==row['new_path']
 updated=[]
 for old in d['snapshot_tasks']:
  if old['dataset']!=cfg['pool'] or not old['recursive'] or not old['enabled']:continue
  current=call('pool.snapshottask.query',[['id','=',old['id']]])[0]
  assert current['dataset']==old['dataset'] and current['schedule']==old['schedule']
  exclude=sorted(set(x for x in old['exclude'] if x!=cfg['encrypted_parent'])|set(roots))
  call('pool.snapshottask.update',old['id'],{'exclude':exclude});updated.append(old['id'])
 tasks=call('pool.snapshottask.query')
 for row in d['sources']:
  assert any(x['enabled'] and (x['dataset']==row['target'] or x['recursive'] and row['target'].startswith(x['dataset']+'/')) and not any(row['target']==e or row['target'].startswith(e+'/') for e in x['exclude']) for x in tasks),'Active encrypted dataset lacks scheduled snapshots'
 assert all(x['state']=='RUNNING' for x in call('service.query') if x['service'] in ['cifs','nfs'])
 assert command('zpool','list','-H','-o','health',cfg['pool'])=='ONLINE'
 receipt={'state':'PASS_NAS_DEPENDENCIES','observed_at':time.time(),'encrypted_datasets':len(d['sources']),'shares':len(d['shares']),'user_home_paths':len(d['users']),'snapshot_tasks_updated':updated,'originals_retained_readonly':True,'legacy_and_system_datasets_excluded_from_encryption_claim':True}
 (D/'maintenance-acceptance.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
if __name__=='__main__':main()
