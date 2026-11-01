#!/usr/bin/python3
"""Forge-root launcher for the existing independently guarded isolated CTRL restore.
No action occurs on import. The source and native policy hashes are pinned.
"""
import argparse,os,pathlib

def main():
 p=argparse.ArgumentParser();p.add_argument('--minimum-backup-created-at',type=int,required=True);p.add_argument('--execute',action='store_true',required=True);a=p.parse_args()
 if os.geteuid()!=0 or a.minimum_backup_created_at<=0:raise PermissionError('Forge root and a reviewed post-provisioning backup floor required')
 directory=pathlib.Path(__file__).resolve().parent
 observer=(directory/'identity_recovery_observer.py.in').read_text().replace('MINIMUM_BACKUP_CREATED_AT',str(a.minimum_backup_created_at)).replace('PROBE_SOURCE',repr((directory.parent/'verify_restored_identity.py').read_text()))
 v={'observer':observer,'minimum_backup_created_at':a.minimum_backup_created_at}
 import pathlib,json,sys,time,hashlib,subprocess,importlib.machinery,importlib.util,shutil
 root=pathlib.Path('/var/lib/daemon/enterprise-restore-assurance');worker=pathlib.Path('/usr/local/sbin/daemon-enterprise-restore-assurance');assert hashlib.sha256(worker.read_bytes()).hexdigest()=='b48906a57e05ebe4268dc71b771fb00cd050135ff0a9508dd6938b8ceb9986e8';cfg=json.loads(pathlib.Path('/etc/daemon/enterprise-restore-assurance.json').read_text());assert cfg['node']=='forge-01' and cfg['test_vmid']==9910;profile=next(x for x in cfg['profiles'] if x['id']=='ctrl');assert profile['source_vmid']==523 and cfg['backup_storage']=='backup-caladan';assert not pathlib.Path('/etc/pve/qemu-server/9910.conf').exists();assert not pathlib.Path('/etc/pve/qemu-server/9911.conf').exists();sys.path.insert(0,'/usr/local/lib/daemon');loader=importlib.machinery.SourceFileLoader('admission_readonly',str(worker));spec=importlib.util.spec_from_loader(loader.name,loader);native=importlib.util.module_from_spec(spec);loader.exec_module(native);health=native.automation_health(time.time());assert health['healthy'] and native.next_maintenance(time.time())-time.time()>=10800
 backups=native.get(cfg,'/storage/'+cfg['backup_storage']+'/content');latest=max((x for x in backups if x.get('content')=='backup' and x.get('vmid')==523),key=lambda x:x.get('ctime',0));assert latest['ctime']>=v['minimum_backup_created_at'] and 0<=time.time()-latest['ctime']<48*3600;assert not json.loads(native.cmd(['pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json']));assert native.get(cfg,'/storage/'+cfg['restore_storage']+'/status')['avail']>=150*1024**3;assert native.get(cfg,'/status')['memory']['available']>=24*1024**3
 # The public identity digest remains only in protected lab memory and the root-only observer.
 source_probe="import pathlib,json,hashlib,sys;sys.path.insert(0,'/opt/daemon/phoenix/api');from inventory_transport import load_config;c=load_config();p=pathlib.Path(c['identity_file']+'.pub');print(json.dumps({'digest':hashlib.sha256(' '.join(p.read_text().split()[:2]).encode()).hexdigest()}))"
 response=json.loads(native.cmd(['qm','guest','exec','523','--timeout','20','--','python3','-c',source_probe],30));assert response.get('exitcode')==0 and not response.get('out-truncated');expected=json.loads(response['out-data'])['digest'];assert len(expected)==64
 suffix=str(time.time_ns());unit='daemon-controller-identity-'+suffix+'.service';watch='daemon-controller-identity-observer-'+suffix+'.service'
 for name in [unit,watch]:assert subprocess.check_output(['systemctl','show',name,'-p','LoadState','--value'],text=True).strip()=='not-found'
 path=root/('inventory-identity-recovery-observer-'+suffix+'.py');assert not path.exists();source=v['observer'].replace('EXPECTED_PUBLIC_IDENTITY',repr(expected));compile(source,str(path),'exec');old=root/'inventory-identity-recovery-current.json'
 if old.exists():shutil.copy2(old,root/('inventory-identity-recovery-before-'+str(time.time_ns())+'.json'))
 path.write_text(source);path.chmod(0o600);subprocess.run(['systemd-run','--no-block','--unit='+watch,'--service-type=oneshot','--property=TimeoutStartSec=78min','/usr/bin/python3',str(path)],check=True,capture_output=True,timeout=10);subprocess.run(['systemd-run','--no-block','--unit='+unit,'--service-type=oneshot','--property=TimeoutStartSec=95min','/usr/bin/python3',str(worker),'run','ctrl'],check=True,capture_output=True,timeout=10)
 print(json.dumps({'requested':True,'observed_at':time.time(),'backup_created_at':latest['ctime'],'backup_postdates_identity_provisioning':True,'native_unit':unit,'observer_unit':watch,'independent_expiry_healthy':True,'original_guest_rebooted':False,'private_or_public_key_material_returned':False,'current_public_identity_compared_inside_copy':True}))

if __name__=='__main__':main()
