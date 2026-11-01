#!/usr/bin/python3
"""Publish only the curated read-only restore status; never raw backup/config data."""
import json,pathlib,subprocess,time,shlex
def main():
 cfg=json.loads(pathlib.Path('/etc/daemon/restore-assurance-publisher.json').read_text());out=pathlib.Path('/opt/daemon/state/phoenix/restore-assurance-current.json')
 try:
  helper=pathlib.Path('/usr/local/lib/daemon/restore_identity_status.py').read_text()
  remote="import pathlib,json,subprocess,time;namespace={'__name__':'restore_identity_status'};exec(compile("+repr(helper)+",'reviewed_identity_status','exec'),namespace);root=pathlib.Path('/var/lib/daemon/enterprise-restore-assurance');read=lambda name:json.loads((root/name).read_text()) if (root/name).exists() and (root/name).stat().st_size<1048576 else {};status=json.loads(subprocess.check_output(['python3','/usr/local/sbin/daemon-enterprise-restore-assurance','status'],text=True,timeout=20));print(json.dumps(namespace['attach'](status,read('inventory-identity-recovery-current.json'),read('profiles.json'),read('active.json'),time.time())))"
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','StrictHostKeyChecking=yes','root@'+cfg['host'],'python3 -c '+shlex.quote(remote)],capture_output=True,text=True,timeout=30,check=True);value=json.loads(p.stdout);assert value.get('available') is True and type(value.get('observed_at')) in [int,float] and 0<=time.time()-value['observed_at']<60
 except Exception as error:value={'available':False,'observed_at':time.time(),'state':'unavailable','profiles':[],'error_type':type(error).__name__}
 temp=out.with_suffix('.restore-pending');temp.write_text(json.dumps(value,indent=2));temp.chmod(0o644);temp.replace(out);print(json.dumps({'state':value['state'],'profiles':len(value.get('profiles',[]))}))
if __name__=='__main__':main()
