#!/usr/bin/python3
"""Delegate manual CTRL acceptance to the same guarded identity-integrated native worker."""
import argparse,hashlib,json,os,pathlib,subprocess
WORKER=pathlib.Path('/usr/local/sbin/daemon-enterprise-restore-assurance')
EXPECTED_WORKER_SHA256='9126efdc94c1af52ca66e3b334fcf38f50f47dc0118581177faefedf3a9fc8bb'
EXPECTED_HELPER_SHA256='0ae8454cfa43a27d1f09186a6796cff0b548f875659748a741aeae089f45eed6'
def main():
 p=argparse.ArgumentParser();p.add_argument('--minimum-backup-created-at',required=True,type=int);choice=p.add_mutually_exclusive_group(required=True);choice.add_argument('--execute',action='store_true');choice.add_argument('--check',action='store_true');a=p.parse_args()
 if os.geteuid()!=0 or a.minimum_backup_created_at<=0:raise PermissionError('Forge root and a reviewed backup date floor required')
 assert hashlib.sha256(WORKER.read_bytes()).hexdigest()==EXPECTED_WORKER_SHA256
 assert hashlib.sha256(pathlib.Path('/usr/local/lib/daemon/controller_identity_recovery.py').read_bytes()).hexdigest()==EXPECTED_HELPER_SHA256
 cfg=json.loads(pathlib.Path('/etc/daemon/enterprise-restore-assurance.json').read_text());assert cfg['node']=='forge-01' and cfg['test_vmid']==9910;profile=next(x for x in cfg['profiles'] if x['id']=='ctrl');assert profile['source_vmid']==523
 rows=json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/storage/'+cfg['backup_storage']+'/content','--output-format','json'],text=True,timeout=20));latest=max((x for x in rows if x.get('content')=='backup' and x.get('vmid')==523),key=lambda x:x.get('ctime',0));assert latest['ctime']>=a.minimum_backup_created_at
 if a.check:print(json.dumps({'source_and_backup_preflight':True,'creates_test_guest':False,'native_admission_and_isolated_acceptance_proven':False}));return
 subprocess.run(['python3',str(WORKER),'run','ctrl'],check=True)
if __name__=='__main__':main()
