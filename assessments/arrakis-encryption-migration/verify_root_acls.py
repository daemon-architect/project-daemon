"""Compare snapshot-root ACLs through native APIs without exporting identities."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
root=Path(__file__).parent
coverage=json.loads((root/'snapshot-coverage-verification.json').read_text())
names=[x['dataset'] for x in coverage['datasets'] if x['metadata_verification']=='PASS']
assert names
body=r'''import json,hashlib,os
from truenas_api_client import Client
names=NAMES;out={}
with Client(log_py_exceptions=False) as c:
 for name in names:
  path=PREFIX+name+'/.zfs/snapshot/migration-encryption-20261018T135052Z'
  try:
   c.call('filesystem.listdir',path)
   a=c.call('filesystem.getacl',path)
   # Numerical identity and ACL semantics only, never names or full ACL output.
   clean={k:a.get(k) for k in ['uid','gid','acltype','acl']}
   out[name]={'readable':a.get('acltype') in ['NFS4','POSIX1E'],'acltype':a.get('acltype'),'acl_sha256':hashlib.sha256(json.dumps(clean,sort_keys=True).encode()).hexdigest()}
  except Exception as e:out[name]={'readable':False,'error_type':type(e).__name__}
print(json.dumps(out))
'''.replace('NAMES',repr(names))
a=t.host('arrakis',body.replace('PREFIX',repr('/mnt/Datastore00/')),timeout=60)
b=access.run(body.replace('PREFIX',repr('/mnt/caladan/enterprise/arrakis-recovery/production/')),timeout=60)
r={'observed_at':time.time(),'scope':'Snapshot root ACLs only; not recursive file-content or full restore verification','results':[{'dataset':n,'source_readable':a[n]['readable'],'destination_readable':b[n]['readable'],'acltype':b[n].get('acltype'),'matches':a[n].get('acl_sha256')==b[n].get('acl_sha256') and a[n]['readable'] and b[n]['readable']} for n in names]}
(root/'root-acl-verification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
