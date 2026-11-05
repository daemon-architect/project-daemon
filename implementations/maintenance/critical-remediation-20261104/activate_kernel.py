import pathlib,json,sys,time,subprocess,hashlib
v=json.load(sys.stdin);assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()==v['boot_id'];assert subprocess.check_output(['grubby','--default-kernel'],text=True).strip()=='/boot/vmlinuz-'+v['expected_kernel']
assert subprocess.run(['/usr/sbin/sshd','-t'],capture_output=True).returncode==0
for u in v['services']:assert subprocess.run(['systemctl','is-active','--quiet',u],capture_output=True).returncode==0
if v['role']=='plex':
 import urllib.request,xml.etree.ElementTree as E
 token=E.parse('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml').getroot().get('PlexOnlineToken')
 for endpoint in ['/status/sessions','/activities']:
  with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:32400'+endpoint,headers={'X-Plex-Token':token}),timeout=8) as r:
   assert int(E.fromstring(r.read()).get('size','0'))==0,'Plex is active; defer activation'
p=pathlib.Path('/var/lib/daemon/kernel-maintenance/critical-20261104');p.mkdir(parents=True,exist_ok=True,mode=0o700);source=p/'quiesce.py';source.write_text(v['quiesce']);source.chmod(0o700)
quiesce={'armed':False,'timer_count':0}
if v['role'] in ['media','download']:
 import runpy
 ns=runpy.run_path(str(source),run_name='inspect_processing_schedules')
 rows=json.loads(subprocess.check_output(['systemctl','list-units','--all','--type=timer','--output=json'],text=True))
 eligible=0
 for row in rows:
  triggers=subprocess.check_output(['systemctl','show',row['unit'],'-p','Triggers','--value'],text=True).split()
  if row['active']=='active' and ns['selected'](row['unit'],triggers):eligible+=1
 if eligible:
  q=subprocess.run(['python3',str(source),'arm'],capture_output=True,text=True,timeout=80);assert q.returncode==0,'Processing schedules could not be safely quiesced';quiesce=json.loads(q.stdout)
 else:quiesce['none_eligible']=True
row={'role':v['role'],'requested_at':time.time(),'before_boot_id':v['boot_id'],'expected_kernel':v['expected_kernel'],'required_services':v['services'],'ssh_policy_sha256':hashlib.sha256(subprocess.check_output(['/usr/sbin/sshd','-T'])).hexdigest(),'quiesce':quiesce};(p/'activation-before.json').write_text(json.dumps(row));(p/'activation-before.json').chmod(0o600)
q=subprocess.run(['systemd-run','--quiet','--unit','daemon-critical-kernel-activation-20261104','--on-active=10s','/usr/bin/systemctl','reboot'],capture_output=True,text=True,timeout=15);assert q.returncode==0
print(json.dumps({'role':v['role'],'activation_queued':True,'expected_kernel':v['expected_kernel'],'quiesce_armed':quiesce['armed'],'other_hosts_unchanged':True}))