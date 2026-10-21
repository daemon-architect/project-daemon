"""Bounded read-only NAS retention and encryption evidence; no secrets or content paths."""
import json,subprocess,time,pathlib
from truenas_api_client import Client
def z(*args):return subprocess.check_output(['zfs',*args],text=True,stderr=subprocess.PIPE,timeout=10).strip()
def collect():
 root='Datastore00/encrypted';backup=root+'/BACKUP'
 props=dict(x.split('\t') for x in z('get','-Hp','-o','property,value','encryption,keystatus,used,available,quota',root).splitlines())
 b=dict(x.split('\t') for x in z('get','-Hp','-o','property,value','usedbydataset,usedbysnapshots',backup).splitlines())
 with Client(log_py_exceptions=False) as c:
  policies=[{'id':x['id'],'enabled':x['enabled'],'lifetime_value':x['lifetime_value'],'lifetime_unit':x['lifetime_unit']} for x in c.call('pool.snapshottask.query') if x['dataset'] in ['Datastore00',root,backup]]
 receipt=pathlib.Path('/var/lib/daemon/arrakis-local-encryption/retirement/receipt.json');r=json.loads(receipt.read_text()) if receipt.exists() else {}
 return {'available':True,'observed_at':time.time(),'production_encrypted':props['encryption']!='off','key_available':props['keystatus']=='available','encrypted_used_bytes':int(props['used']),'quota_available_bytes':int(props['available']),'quota_bytes':int(props['quota']),'backup_live_bytes':int(b['usedbydataset']),'backup_snapshot_bytes':int(b['usedbysnapshots']),'snapshot_policies':policies,'retirement_state':r.get('state','NOT_OBSERVED'),'original_roots_remaining':r.get('remaining_roots'),'scope':'Encrypted production tree and backup dataset only; pool free space includes all datasets. Snapshot-held allocation is not an automatic deletion estimate.'}
if __name__=='__main__':
 try:r=collect()
 except Exception as e:r={'available':False,'observed_at':time.time(),'error_type':type(e).__name__}
 print('RETENTION_JSON='+json.dumps(r))
