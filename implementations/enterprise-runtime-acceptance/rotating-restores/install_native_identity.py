#!/usr/bin/python3
"""Existing Forge installation only; native source/copy/backup guards and rollback."""
import argparse,os,pathlib

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-worker-sha256',required=True);a=p.parse_args()
 if os.geteuid()!=0 or len(a.expected_worker_sha256)!=64 or any(c not in '0123456789abcdef' for c in a.expected_worker_sha256):raise PermissionError('Forge root and a reviewed prior worker digest required')
 directory=pathlib.Path(__file__).resolve().parent
 v={'worker':(directory/'enterprise_restore.py').read_text(),'helper':(directory/'controller_identity_recovery.py').read_text(),'expected_worker_sha256':a.expected_worker_sha256}
 import pathlib,json,sys,subprocess,hashlib,time,shutil,os
 worker=pathlib.Path('/usr/local/sbin/daemon-enterprise-restore-assurance');helper=pathlib.Path('/usr/local/lib/daemon/controller_identity_recovery.py');assert hashlib.sha256(worker.read_bytes()).hexdigest()==v['expected_worker_sha256'];assert not helper.exists();assert not any(pathlib.Path('/etc/pve/qemu-server/'+n+'.conf').exists() for n in ['9910','9911']);assert subprocess.run(['systemctl','is-active','--quiet','daemon-enterprise-restore.service']).returncode!=0;assert not json.loads(subprocess.check_output(['pvesh','get','/nodes/forge-01/tasks','--source','active','--output-format','json'],text=True));cfg=json.loads(pathlib.Path('/etc/daemon/enterprise-restore-assurance.json').read_text());profile=next(x for x in cfg['profiles'] if x['id']=='ctrl');assert profile['source_vmid']==523 and cfg['test_vmid']==9910;sys.path.insert(0,'/usr/local/lib/daemon');from config_archive_coverage import plan;paths,coverage=plan();assert 'usr/local/lib/daemon' in paths and 'usr/local/sbin/daemon-enterprise-restore-assurance' in paths
 ns={'__name__':'identity_preflight'};exec(compile(v['helper'],'reviewed-controller-identity','exec'),ns)
 def command(args,timeout):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=timeout)
 reference=ns['current_reference'](command,profile);assert len(reference)==64;del reference
 compile(v['worker'],str(worker),'exec');cp=pathlib.Path('/var/backups/daemon')/('native-identity-rotation-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(worker,cp/'enterprise_restore.py');written=[]
 try:
  for p,source in [(helper,v['helper']),(worker,v['worker'])]:
   st=p.stat() if p.exists() else None;tmp=p.with_suffix('.identity-native-pending');assert not tmp.exists();tmp.write_text(source);tmp.chmod(st.st_mode&0o777 if st else 0o644);os.chown(tmp,st.st_uid if st else 0,st.st_gid if st else 0);tmp.replace(p);written.append(p)
  q=subprocess.run(['python3',str(worker),'status'],capture_output=True,text=True,check=True,timeout=35);status=json.loads(q.stdout);assert status['automation']['healthy'];print(json.dumps({'deployed':True,'observed_at':time.time(),'worker_sha256':hashlib.sha256(worker.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),'current_source_reference_available':True,'key_material_or_reference_returned':False,'existing_rotation_and_expiry_healthy':True,'new_timer':False,'worker_schedule_changed':False,'backup_selection_includes_worker_and_shared_modules':True,'checkpoint':cp.name,'actual_new_native_restore_accepted':False}))
 except Exception as e:
  if worker in written:shutil.copy2(cp/'enterprise_restore.py',worker)
  if helper in written:helper.unlink()
  print(json.dumps({'deployed':False,'rollback':True,'error_type':type(e).__name__}));raise SystemExit(1)

if __name__=='__main__':main()
