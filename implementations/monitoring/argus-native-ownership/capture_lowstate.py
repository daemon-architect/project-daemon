#!/opt/saltstack/salt/bin/python3.10
"""Save native compiled state privately; never print state contents."""
import argparse,json,pathlib,os,tempfile,time,posixpath
import salt.client
p=argparse.ArgumentParser();p.add_argument('phase',choices=['baseline','enforced']);a=p.parse_args();assert os.geteuid()==0
b=pathlib.Path('/var/lib/daemon/argus-native-reconcile-20261028');b.mkdir(mode=0o700,parents=True,exist_ok=True)
c=salt.client.LocalClient();v=c.cmd('argus-01_standalone','state.show_lowstate',timeout=600).get('argus-01_standalone')
assert isinstance(v,list) and len(v)>100 and all(isinstance(x,dict) for x in v),'Native compile is incomplete or contains errors'
admin=[x for x in v if x.get('state')=='file' and x.get('fun') in ['recurse','managed','directory'] and isinstance(x.get('name'),str) and (posixpath.normpath(x['name'])=='/usr/sbin' or posixpath.normpath(x['name']).startswith('/usr/sbin/'))];assert admin
if a.phase=='enforced':assert all(x.get('user') in [0,'root'] and x.get('group') in [0,'root'] for x in admin),'Ownership policy did not compile'
name='compiled-lowstate-private.json' if a.phase=='baseline' else 'overlay-compiled-lowstate-private.json';fd,tmp=tempfile.mkstemp(dir=b)
with os.fdopen(fd,'w') as f:os.fchmod(f.fileno(),0o600);json.dump(v,f);f.flush();os.fsync(f.fileno())
os.replace(tmp,b/name)
print(json.dumps({'phase':a.phase,'state_count':len(v),'administrative_states':len(admin),'native_execution':False,'raw_state_exported':False,'recorded_at':time.time()}))
