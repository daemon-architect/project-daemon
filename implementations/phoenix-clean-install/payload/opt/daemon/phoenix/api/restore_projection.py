"""Pure bounded recovery-status projection; no filesystem or network authority."""
import datetime,json,math,copy
"""Correlate a bounded identity receipt with the exact accepted native restore."""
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

PROFILE_IDS={'log':521,'ctrl':523,'wazuh':525,'mon':522}
LAST_TEXT={'state','cleanup','scope','inspection_transport','last_phase','failure_reason','error_type','scope_note'}
LAST_TIME={'verified_at','duration_seconds','backup_created_at'}
LAST_BOOL={'network_disconnected','onboot_disabled','loopback_binding_provided'}
def number(value):return type(value) in (int,float) and math.isfinite(value)
def clock(value):
 if number(value):return float(value)
 if isinstance(value,str):
  try:
   d=datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
   return d.timestamp() if d.tzinfo is not None else None
  except (ValueError,OverflowError):pass
 return None
def recent(value,now,ttl=180):
 at=clock(value);return at is not None and 0<=now-at<=ttl

def safe_text(value,limit=2000):
 if not isinstance(value,str) or len(value)>limit or any(ord(x)<32 and x not in '\n\t' for x in value):raise ValueError('Invalid recovery text')
 return value

def unavailable(reason,observed=None):
 value={'schema_version':1,'available':False,'state':'unavailable','profiles':[],'producer':'restricted_inventory_rpc','refresh_seconds':60,'max_age_seconds':180,'scope':'Native recovery evidence unavailable; no restore readiness is inferred.','error':reason}
 if clock(observed) is not None:value['observed_at']=clock(observed)
 return value

def timer(value):
 if not isinstance(value,dict):raise ValueError('Invalid timer result')
 return {**{k:value.get(k) is True for k in ['enabled','active','future_deadline']},'next_at':value.get('next_at') if number(value.get('next_at')) else None}

def project(status,now):
 """Copy only public native fields; unknown root receipt fields never cross RPC."""
 try:
  if not isinstance(status,dict) or type(status.get('schema_version')) is not int or status.get('schema_version')!=1 or status.get('available') is not True or not recent(status.get('observed_at'),now):raise ValueError('Missing or stale native status')
  if status.get('state') not in ['checking','healthy','attention','unavailable']:raise ValueError('Invalid native state')
  raw=status.get('profiles');ids=[p.get('id') for p in raw] if isinstance(raw,list) and all(isinstance(p,dict) for p in raw) else []
  if len(ids)!=4 or set(ids)!=set(PROFILE_IDS):raise ValueError('Unexpected native cohort')
  auto=status.get('automation') or {};a={'healthy':auto.get('healthy') is True,'rotation':timer(auto.get('rotation')),'expiry_guard':timer(auto.get('expiry_guard')),'guard_recent':auto.get('guard_recent') is True,'guard_checked_at':auto.get('guard_checked_at') if number(auto.get('guard_checked_at')) else None}
  if not a['guard_recent'] or not recent(a['guard_checked_at'],now):a['healthy']=False
  if not all(v[k] for v in [a['rotation'],a['expiry_guard']] for k in ['enabled','active','future_deadline']):a['healthy']=False
  profiles=[]
  for p in raw:
   ident=p['id']
   if type(p.get('source_vmid')) is not int or p['source_vmid']!=PROFILE_IDS[ident]:raise ValueError('Unexpected source identity')
   last=p.get('last_test') or {}
   if not isinstance(last,dict):raise ValueError('Invalid native test')
   out={k:safe_text(last[k]) for k in LAST_TEXT if k in last}
   out.update({k:last[k] for k in LAST_TIME if number(last.get(k))});out.update({k:last[k] for k in LAST_BOOL if type(last.get(k)) is bool})
   checks=last.get('checks',[])
   if not isinstance(checks,list) or len(checks)>64 or any(not isinstance(c,dict) or type(c.get('passed')) is not bool for c in checks):raise ValueError('Invalid local checks')
   out['checks']=[{'name':safe_text(c.get('name'),200),'passed':c['passed']} for c in checks]
   current=p.get('current') is True and out.get('state')=='verified' and out.get('cleanup')=='temporary_vm_removed' and recent(out.get('verified_at'),now,35*86400) and out.get('network_disconnected') is True and out.get('onboot_disabled') is True
   row={'id':ident,'name':safe_text(p.get('name'),160),'source_vmid':p['source_vmid'],'last_test':out,'current':current}
   if ident=='ctrl':
    value=p.get('identity_recovery') or {};identity={'available':value.get('available') is True,'state':value.get('state') if value.get('state') in ['verified','failed','unverified'] else 'unverified','reason':safe_text(value.get('reason','No matching identity proof.'),600),'scope':safe_text(value.get('scope','Current identity in an owned isolated copy; remote authentication and full rebuild are separate.'),1000),'checks':{k:value['checks'][k] for k in CHECKS if isinstance(value.get('checks'),dict) and type(value['checks'].get(k)) is bool}}
    for key in ['observed_at','backup_created_at']:
     if number(value.get(key)):identity[key]=value[key]
    if value.get('key_material_returned') is False:identity['key_material_returned']=False
    good=identity['available'] and identity['state']=='verified' and len(identity['checks'])==7 and all(identity['checks'].values()) and identity.get('key_material_returned') is False and recent(identity.get('observed_at'),now,35*86400)
    if not good and identity['state']=='verified':identity['state']='unverified'
    row['identity_recovery']=identity;row['current']=current and good
   profiles.append(row)
  active=status.get('active');safe_active=None
  if active:
   if not isinstance(active,dict) or active.get('name') not in PROFILE_IDS or not number(active.get('started_at')) or not 0<=now-active['started_at']<=6000:raise ValueError('Invalid active native lease')
   safe_active={'name':active['name'],'phase':safe_text(active.get('phase','Checking'),80),'started_at':active['started_at']}
  state='checking' if safe_active else 'healthy' if status['state']=='healthy' and a['healthy'] and status.get('cleanup_attention') is not True and all(p['current'] for p in profiles) else 'attention'
  return {'schema_version':1,'available':True,'observed_at':status['observed_at'],'state':state,'profiles':profiles,'active':safe_active,'automation':a,'schedule':safe_text(status.get('schedule','Native rotation schedule unavailable.'),600),'cleanup_attention':status.get('cleanup_attention') is True,'producer':'restricted_inventory_rpc','refresh_seconds':60,'max_age_seconds':180}
 except (ValueError,TypeError,KeyError,AttributeError,OverflowError):return unavailable('Native recovery status failed the bounded projection contract.',status.get('observed_at') if isinstance(status,dict) else None)

def correlate(status,receipt,history,active,now):
 try:return project(attach(status,receipt,history,active,now),now)
 except (ValueError,TypeError,KeyError,AttributeError,OverflowError):return unavailable('Native identity correlation unavailable.')

def from_inventory(payload,now):
 if not isinstance(payload,dict) or payload.get('status')!='current' or payload.get('available') is not True or payload.get('error') or not recent(payload.get('observed_at'),now):return unavailable('Inventory transport is unavailable or stale.')
 return project(payload.get('restore_assurance'),now)
