"""Controlled disk cutover retaining VM identity and the untouched original root disk."""
import pathlib,subprocess,json,time,shlex,os,re,shutil,signal
os.umask(0o077);R=pathlib.Path('/var/lib/daemon/controller-replacement');S=R/'source-mount';M=R/'mount';S.mkdir(exist_ok=True,mode=0o700);M.mkdir(exist_ok=True,mode=0o700)
SSH=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=15','-i','/var/lib/daemon/ctrl-management/id_ed25519','root@<CONTROLLER_MANAGEMENT_ADDRESS>']
d=json.loads((R/'current.json').read_text());assert d['state']=='staged_application_verified' and d['candidate_powered_off'];assert not (R/'cutover.json').exists()
c={'state':'preflight','started_at':time.time(),'production_vmid':523,'candidate_vmid':543,'automation_activated':False};mounted=[];stopped=False;moved=False;new_started=False;original=None;quiesced=False
ROOTS=['/opt','/usr/local','/etc','/var/lib/daemon','/var/lib/systemd','/var/lib/rsyslog','/var/lib/clamav','/var/log','/var/ossec','/root','/home','/srv','/var/spool/cron','/var/cache/daemon','/.cache']
def save():(R/'cutover.json').write_text(json.dumps(c,indent=2))
def run(a,timeout=120,input=None):
 p=subprocess.run(a,input=input,capture_output=True,text=True,timeout=timeout)
 if p.returncode:
  (R/'cutover-error.log').write_text(p.stdout+p.stderr);raise RuntimeError('Cutover command failed: '+a[0])
 return p.stdout

def source(code,timeout=120):return json.loads(run(SSH+['python3 -c '+shlex.quote(code)],timeout))
def config(vm):return json.loads(run(['pvesh','get','/nodes/forge-01/qemu/'+str(vm)+'/config','--output-format','json']))
def unmount_all():
 while mounted:
  mount,pidfile=mounted[-1];pid=int(pidfile.read_text()) if pidfile.exists() else None
  run(['guestunmount',str(mount)],90);mounted.pop()
  for _ in range(60):
   if pid is None or not pathlib.Path('/proc/'+str(pid)).exists():break
   time.sleep(1)
  else:raise RuntimeError('Offline mount still active')
def native(code,timeout=120):
 x=json.loads(run(['qm','guest','exec','523','--timeout',str(timeout),'--','python3','-c',code],timeout+20));assert x.get('exited') and x.get('exitcode')==0,'Native guest acceptance failed';return json.loads(x['out-data'])
def wait_agent():
 for _ in range(80):
  if subprocess.run(['qm','guest','cmd','523','ping'],capture_output=True,timeout=8).returncode==0:return
  time.sleep(3)
 raise RuntimeError('Replacement guest agent unavailable')
def interrupted(signum,frame):raise RuntimeError('Cutover interrupted; applying guarded recovery')
signal.signal(signal.SIGTERM,interrupted)
signal.signal(signal.SIGINT,interrupted)
save()
try:
 assert 'stopped' in run(['qm','status','543']);assert 'running' in run(['qm','status','523']);candidate=config(543);original=config(523)
 assert candidate['name']=='DAEMON-CTRL-STAGE' and not any(k.startswith('net') for k in candidate);assert original['name']=='DAEMON-CTRL-01';assert 'scsi1' not in original and original['scsi0'].startswith('local-lvm:')
 assert json.loads((R/'package-parity.json').read_text())['differences']==[]
 recovery=json.loads(pathlib.Path('/var/lib/daemon/caladan-replica/current.json').read_text());assert recovery['state']=='verified';manifest=json.loads((pathlib.Path('/var/lib/daemon/off-arrakis-recovery/latest').resolve()/'manifest.json').read_text());assert time.time()-manifest['completed_at']<48*3600
 (R/'production-config-before.json').write_text(json.dumps(original,indent=2));(R/'candidate-config-before.json').write_text(json.dumps(candidate,indent=2))
 olddisk=run(['pvesm','path',original['scsi0'].split(',')[0]]).strip();newdisk=run(['pvesm','path',d['target_volume']]).strip();assert olddisk!=newdisk
 check=source("import subprocess,json;names=['ssh','phoenix-api','phoenix-console','phoenix-terminal'];assert all(subprocess.run(['systemctl','is-active','--quiet',n]).returncode==0 for n in names);rows=subprocess.check_output(['systemctl','list-units','--type=service,timer,path','--state=active','--no-legend','--no-pager'],text=True);print(json.dumps({'active':[x.split()[0] for x in rows.splitlines() if x.split()]}))")
 (R/'production-active-units.json').write_text(json.dumps(check['active']))
 c['state']='quiescing_controller';save();quiesced=True
 source("import subprocess,time,json;subprocess.run(['systemctl','stop','phoenix-api','phoenix-console','phoenix-terminal','cron'],check=True,timeout=90);rows=subprocess.check_output(['systemctl','list-units','--type=timer,path','--state=active','--no-legend','--no-pager'],text=True);units=[x.split()[0] for x in rows.splitlines() if x.split()];subprocess.run(['systemctl','stop']+units,check=True,timeout=60);print(json.dumps({'timers_paused':len(units)}))",180)
 for _ in range(40):
  busy=source("import subprocess,json;s=subprocess.check_output(['systemctl','list-units','--type=service','--state=activating','--no-legend','--no-pager'],text=True);print(json.dumps({'busy':[x.split()[0] for x in s.splitlines() if x.split() and x.split()[0].startswith(('daemon-','phoenix'))]}))")
  if not busy['busy']:break
  time.sleep(3)
 else:raise RuntimeError('Controller jobs did not drain; shutdown refused')
 run(['qm','shutdown','523','--timeout','120'],140);assert 'stopped' in run(['qm','status','523']);stopped=True;c['state']='final_offline_sync';save()
 efidev=run(['pvesm','path',original['efidisk0'].split(',')[0]]).strip();assert int(run(['blockdev','--getsize64',efidev]).strip())==4*1024**2;shutil.copyfile(efidev,R/'original-efi.raw');assert (R/'original-efi.raw').stat().st_size==4*1024**2;c['efi_variables_preserved']=True;save()
 # Gather ACLs natively from the stopped original with a read-only appliance.
 acl=run(['guestfish','--ro','-a',olddisk,'-i','--','sh',shlex.join(['/usr/bin/python3','-c',(R/'collect_final_acl.py').read_text()])],240);a=json.loads(acl);(R/'final-acl.json').write_text(acl)
 for disk,mount,flag,label in [(olddisk,S,'--ro','source'),(newdisk,M,'--rw','target')]:
  pid=R/(label+'-mount.pid');run(['guestmount',flag,'-a',disk,'-i','--pid-file',str(pid),str(mount)],120);mounted.append((mount,pid))
 for root in ROOTS:
  src=S/root.lstrip('/');dest=M/root.lstrip('/')
  if not src.is_dir():continue
  dest.mkdir(parents=True,exist_ok=True);c['sync_root']=root;save();args=['rsync','-aHXSx','--numeric-ids','--delete','--filter=-x system.posix_acl_*']
  if root=='/etc':args+=['--exclude=/fstab','--exclude=/lvm/***','--exclude=/initramfs-tools/***','--exclude=/ld.so.cache','--exclude=*lvm2*','--exclude=*dm-event*']
  if root=='/var/lib/daemon':args+=['--exclude=/controller-replacement-staging/***']
  run(args+[str(src)+'/',str(dest)+'/'],900)
 critical=['/etc','/usr/local','/opt/daemon/phoenix','/opt/daemon/phoenix-next/releases/phoenix-R59','/opt/daemon/secrets']
 for root in critical:
  args=['rsync','-aHXSx','--numeric-ids','--delete','--filter=-x system.posix_acl_*','--checksum','--dry-run','--itemize-changes']
  if root=='/etc':args+=['--exclude=/fstab','--exclude=/lvm/***','--exclude=/initramfs-tools/***','--exclude=/ld.so.cache','--exclude=*lvm2*','--exclude=*dm-event*']
  changes=run(args+[str(S/root.lstrip('/'))+'/',str(M/root.lstrip('/'))+'/'],600)
  assert not changes.strip(),'Critical copied files differ; cutover refused'
 c['critical_checksum_roots_verified']=len(critical)
 marker=M/'var/lib/daemon/controller-replacement-staging';shutil.copy2(R/'production-active-units.json',marker/'production-active-units.json')
 policy=S/'usr/sbin/policy-rc.d';destpolicy=M/'usr/sbin/policy-rc.d'
 if policy.exists():shutil.copy2(policy,destpolicy)
 else:destpolicy.unlink(missing_ok=True)
 # Preserve policy source outside the appliance's temporary package guard.
 if policy.exists():shutil.copy2(policy,R/'production-policy-rc.d')
 c['source_policy_present']=policy.exists();c['final_acl_entries']=len(a['entries']);unmount_all();c['state']='preparing_final_boot';c.pop('sync_root',None);save()
 run(['virt-customize','--add',newdisk,'--upload',str(R/'final-acl.json')+':/var/tmp/controller-acl.json','--upload',str(R/'apply_final_acl.py')+':/var/tmp/daemon-final-acl.py','--upload',str(R/'mask_guest.py')+':/var/tmp/daemon-mask-controller.py','--upload',str(R/'activate_guest.py')+':/var/lib/daemon/controller-replacement-staging/activate_guest.py','--run-command','python3 /var/tmp/daemon-final-acl.py','--run-command','python3 /var/tmp/daemon-mask-controller.py','--run-command','cp /var/lib/daemon/controller-replacement-staging/production-hostname /etc/hostname','--run-command','ldconfig'],600)
 assert 'stopped' in run(['qm','status','523']) and 'stopped' in run(['qm','status','543'])
 assert config(523)['scsi0']==original['scsi0'] and config(523)['net0']==original['net0']
 run(['qm','disk','move','543','scsi1','--target-vmid','523','--target-disk','scsi1'],180);moved=True
 run(['qm','set','523','--delete','scsi0','--boot','order=scsi1']);now=config(523);assert now['net0']==original['net0'];assert any(k.startswith('unused') and v.split(',')[0]==original['scsi0'].split(',')[0] for k,v in now.items())
 c.update(state='booting_replacement',original_disk_retained=True,network_identity_preserved=True,new_volume=now['scsi1'].split(',')[0]);save();run(['qm','start','523']);new_started=True;wait_agent()
 c['ui_acceptance']=native("import subprocess;print(subprocess.check_output(['python3','/var/lib/daemon/controller-replacement-staging/activate_guest.py','ui'],text=True))",180)
 # Require strict existing SSH host-key verification before enabling automation.
 c['ssh_acceptance']=source("import subprocess,json;assert subprocess.check_output(['findmnt','-no','SOURCE','/'],text=True).strip()=='/dev/mapper/ctrlvg-root';print(json.dumps({'existing_ssh_identity_verified':True}))")
 c['state']='activating_single_controller';save();c['automation_activated']=True;save()
 c['automation_acceptance']=native("import subprocess;print(subprocess.check_output(['python3','/var/lib/daemon/controller-replacement-staging/activate_guest.py','all'],text=True))",600)
 c.update(state='cutover_verified',completed_at=time.time(),original_disk_retained=True,original_vm_identity_retained=True);save();d.update(state='promoted_to_production',production_changed=True,production_vmid=523,production_volume=c['new_volume'],rollback_volume=original['scsi0'].split(',')[0],promotion_completed_at=c['completed_at']);(R/'current.json').write_text(json.dumps(d,indent=2))
except Exception as e:
 c.update(state='failed',reason=str(e)[:180]);save();subprocess.run(['logger','-p','daemon.err','-t','daemon-controller-replacement','Cutover failed; inspect protected job receipt'],capture_output=True)
 try:unmount_all()
 except Exception:c['unmount_needs_review']=True;save();raise
 if not c['automation_activated']:
  stopped=stopped or 'stopped' in run(['qm','status','523'])
  if new_started and 'running' in run(['qm','status','523']):
   try:run(['qm','shutdown','523','--timeout','45'],60)
   except Exception:
    assert config(523).get('scsi1','').startswith(c.get('new_volume','NO_MATCH'));run(['qm','stop','523'])
  if new_started and (R/'original-efi.raw').exists():
   assert 'stopped' in run(['qm','status','523']);assert config(523)['efidisk0']==original['efidisk0'];shutil.copyfile(R/'original-efi.raw',efidev)
  if moved:
   if 'scsi1' in config(523):run(['qm','set','523','--delete','scsi1'])
   run(['qm','set','523','--scsi0',original['scsi0'],'--boot',original['boot']])
  if stopped:
   if 'stopped' in run(['qm','status','523']):run(['qm','start','523'])
   c['rollback_original_started']=True
  elif original and quiesced:
   source("import subprocess,json;u="+repr(check['active'])+";subprocess.run(['systemctl','start']+u,check=True,timeout=180);print(json.dumps({'original_units_resumed':True}))",200)
  save()
 raise
