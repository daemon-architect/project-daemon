"""Correlate a bounded identity receipt with the exact accepted native restore."""
import copy,math
CHECKS=('transport_configuration_valid','key_pair_matches','dedicated_non_login_identity','web_cannot_read_identity','consumer_link_preserved','dedicated_policy_restored','public_identity_matches_current')
def attach(status,receipt,history,active,now):
 out=copy.deepcopy(status);profile=next((p for p in out.get('profiles',[]) if p.get('id')=='ctrl'),None)
 if profile is None:return out
 info={'available':False,'state':'unverified','reason':'No identity receipt matches the latest accepted controller restore.','checks':{},'scope':'Read-only identity checks in an owned network-isolated copy; no live remote authentication or full rebuild is implied.'};native=(history or {}).get('ctrl') or {}
 if isinstance(receipt,dict) and receipt.get('run_id') and receipt.get('run_id')==native.get('run_id') and receipt.get('backup_created_at')==native.get('backup_created_at'):
  at=receipt.get('observed_at');start=native.get('started_at');finish=native.get('finished_at');valid=all(type(x) in [int,float] and math.isfinite(x) for x in [at,start,finish])
  valid=valid and start<=at<=finish<=now+5 and 0<=now-at<=35*86400 and native.get('state')=='verified' and native.get('cleanup')=='temporary_vm_removed' and native.get('network_disconnected') is True and native.get('onboot_disabled') is True
  if valid:
   raw=receipt.get('checks') or {};checks={k:raw[k] for k in CHECKS if type(raw.get(k)) is bool};passed=receipt.get('passed') is True and raw.get('key_material_returned') is False and len(checks)==len(CHECKS) and all(checks.values());info.update(available=True,state='verified' if passed else 'failed',reason='Current identity and protected configuration verified in the accepted isolated copy.' if passed else 'The matching identity receipt did not pass all required checks.',observed_at=at,backup_created_at=native['backup_created_at'],checks=checks,key_material_returned=False)
 elif isinstance(receipt,dict) and receipt.get('run_id') and receipt.get('run_id')==(active or {}).get('run_id') and not (active or {}).get('finished_at'):
  info['reason']='Identity inspection awaits native application acceptance and owned-copy cleanup.'
 profile['identity_recovery']=info
 if info['state']!='verified' and not out.get('active') and out.get('state')=='healthy':out['state']='attention'
 return out
