"""One-shot staged VM process activation. No host reboot, force stop, or self restart."""
import pathlib,subprocess,json,time,sys,shlex,os,fcntl
BASE=pathlib.Path('/var/lib/daemon/library-guest-activation')
ORDER=[541,522,521,501,525,100,531,532,523]
CANDIDATES=['ssh','sshd','auditd','rsyslog','syslog-ng','wazuh-agent','wazuh-manager','wazuh-indexer','filebeat','elastic-agent','ElasticEndpoint','step-ca','nginx','docker','grafana-server','prometheus','phoenix-api','phoenix-web','sabnzbd','radarr','sonarr','prowlarr','seerr']
def run(args,timeout=40):
 r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 assert r.returncode==0,'Command failed: '+args[0]
 return r.stdout

def guest_exec(vm,code):
 if vm==525:
  result=subprocess.run(['python3',str(BASE/'authorized_console.py')],input=json.dumps({'source':code,'timeout':30}),capture_output=True,text=True,timeout=75)
  assert result.returncode==0,'Authorized console probe failed'
  return json.loads(result.stdout)
 if vm in (501,521,100,531,532):
  role={501:'ca',521:'log',100:'argus',531:'media',532:'download'}[vm];address=cfg['addresses'][role]
  inner="import subprocess,json; r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5',"+repr('root@'+address)+","+repr('python3 -c '+shlex.quote(code))+"],capture_output=True,text=True,timeout=30); assert r.returncode==0; print(r.stdout)"
  return json.loads(run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','-i','/var/lib/daemon/ctrl-management/id_ed25519','root@'+cfg['addresses']['ctrl'],'python3 -c '+shlex.quote(inner)],40))
 r=json.loads(run(['qm','guest','exec',str(vm),'--timeout','30','--','python3','-c',code],40));assert r.get('exitcode')==0;return json.loads(r['out-data'])

def probe(vm,required=None):
 code="import subprocess,json,pathlib; names="+repr(required or CANDIDATES)+"; states={n:subprocess.run(['systemctl','is-active','--quiet',n],capture_output=True).returncode==0 for n in names}; print(json.dumps({'services':states,'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()}))"
 return guest_exec(vm,code)

def pid(vm):return int(pathlib.Path('/run/qemu-server/'+str(vm)+'.pid').read_text())
def old_maps(vm):
 return any('libbrotlidec.so' in x and x.endswith('(deleted)') for x in pathlib.Path('/proc/'+str(pid(vm))+'/maps').read_text().splitlines())
def status(vm):return run(['qm','status',str(vm)]).strip()
def save():
 out['observed_at']=time.time();p=BASE/'status.pending';p.write_text(json.dumps(out,indent=2));p.chmod(0o600);p.replace(BASE/'status.json')
def tasks_clear():assert json.loads(run(['pvenode','task','list','--source','active','--output-format','json']))==[],'Active hypervisor task'
def baseline(vm):
 tasks_clear();assert status(vm)=='status: running'
 config=json.loads(run(['pvesh','get','/nodes/forge-01/qemu/'+str(vm)+'/config','--output-format','json']));assert not config.get('lock')
 rows=json.loads(run(['pvesh','get','/nodes/forge-01/storage/BACKUP/content','--content','backup','--output-format','json']))
 backups=[r for r in rows if r.get('vmid')==vm and r.get('size',0)>0];assert len(backups)>=2 and 0<=time.time()-max(x['ctime'] for x in backups)<48*3600,'Recovery copy gate'
 prior=probe(vm);required=[n for n,yes in prior['services'].items() if yes];assert required and any(x in required for x in ['ssh','sshd','docker','wazuh-manager'])
 if vm in [531,532]:
  gate=guest_exec(vm,"import subprocess,json; print(json.dumps({'permit':subprocess.run(['/usr/local/sbin/daemon-update-permit'],capture_output=True).returncode==0,'update_idle':subprocess.run(['systemctl','is-active','--quiet','daemon-enterprise-security-update'],capture_output=True).returncode!=0}))")
  assert gate['permit'] and gate['update_idle'],'Media maintenance gate'
 return prior,required

def main():
 global cfg,out
 cfg=json.loads((BASE/'config.json').read_text());previous=json.loads((BASE/'status.json').read_text()) if (BASE/'status.json').exists() else {};out={'started_at':time.time(),'state':'running','completed':previous.get('completed',[]),'deferred':[],'scope':'Nine reviewed Enterprise guests; current operations VM540 deliberately excluded'};save()
 lock=(BASE/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for vm in ORDER:
  if vm in {x['vmid'] for x in out['completed']}:
   assert not old_maps(vm),'Previously accepted guest regressed';continue
  out['current_vm']=vm;out['phase']='preflight';save()
  try:
   if not old_maps(vm):out['completed'].append({'vmid':vm,'already_current':True});save();continue
   before,required=baseline(vm);old=pid(vm);out['phase']='graceful_shutdown';save()
   try:
    run(['qm','shutdown',str(vm),'--timeout','240','--forceStop','0'],260)
    assert status(vm)=='status: stopped';out['phase']='starting';save();run(['qm','start',str(vm)],150)
   finally:
    if status(vm)=='status: stopped':run(['qm','start',str(vm)],150)
   deadline=time.monotonic()+600;good=False;out['phase']='service_acceptance';save()
   while time.monotonic()<deadline:
    try:
     after=probe(vm,required)
     good=after['boot_id']!=before['boot_id'] and all(after['services'].values()) and pid(vm)!=old and not old_maps(vm)
     if good and vm==100:
      health=guest_exec(vm,"import subprocess,json; p=subprocess.run(['so-status'],capture_output=True,text=True,timeout=25); print(json.dumps({'native_ready':p.returncode==0}))");good=health['native_ready']
     if good:break
    except Exception:pass
    time.sleep(10)
   assert good,'Guest service acceptance deadline exceeded'
   out['completed'].append({'vmid':vm,'new_qemu_process':True,'boot_changed':True,'services':required,'service_acceptance':True,'replaced_decoder_mapping':False});save()
  except Exception as e:
   out.update(state='stopped_on_failure',error_type=type(e).__name__,reason=str(e) if isinstance(e,AssertionError) else 'Native operation failed');save();return
 out.update(state='completed',completed_at=time.time());save()
if __name__=='__main__':
 os.umask(0o077);BASE.mkdir(parents=True,exist_ok=True,mode=0o700);main()
