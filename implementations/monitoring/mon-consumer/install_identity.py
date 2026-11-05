"""One-time guarded legacy alert-adapter identity upgrade, not a fresh worker installer."""
import pathlib,json,sys,time,subprocess,hashlib,stat,os,urllib.request,datetime,socket,tempfile,shutil,re
from identity_policy import candidate
v=json.load(sys.stdin);unit='daemon-alertmanager-syslog.service';dest=pathlib.Path('/etc/systemd/system')/unit;worker='/usr/local/sbin/daemon-alertmanager-syslog';expected=v['expected'];assert set(expected)=={str(dest),worker}
for name,digest in expected.items():
 assert re.fullmatch('[0-9a-f]{64}',digest);p=pathlib.Path(name);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022 and s.st_size<=262144 and hashlib.sha256(p.read_bytes()).hexdigest()==digest
before_bytes=dest.read_bytes();new=candidate(before_bytes.decode()).encode();new_hash=hashlib.sha256(new).hexdigest();q=subprocess.run(['systemctl','show','*','-p','Id','-p','NeedDaemonReload'],capture_output=True,text=True,timeout=10);assert q.returncode==0 and 'NeedDaemonReload=yes' not in q.stdout,'other_manager_reload_pending'
q=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','User','-p','Group','-p','MainPID','-p','DropInPaths'],capture_output=True,text=True,timeout=5);before=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x);assert before['ActiveState']=='active' and before['User']=='nobody' and before['Group']=='nogroup' and not before.get('DropInPaths')
with tempfile.TemporaryDirectory(prefix='alert-identity-candidate-',dir='/var/lib/daemon') as td:
 p=pathlib.Path(td)/unit;p.write_bytes(new);p.chmod(0o644);env={**os.environ,'SYSTEMD_UNIT_PATH':td+':/etc/systemd/system:/run/systemd/system:/usr/lib/systemd/system:/lib/systemd/system'};q=subprocess.run(['systemd-analyze','verify','--man=no',str(p)],capture_output=True,text=True,env=env,timeout=20);assert q.returncode==0 and not q.stderr.strip(),'candidate_identity_wiring_rejected'
cp=pathlib.Path('/var/backups/daemon')/('alert-identity-base-'+str(time.time_ns()));cp.mkdir(mode=0o700);backup=cp/'before.service';shutil.copy2(dest,backup);backup.chmod(0o600);phase='placement'
def put(data):
 st=dest.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022
 p=dest.with_name('.alert-identity-'+str(time.time_ns()));fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 with os.fdopen(fd,'wb') as f:f.write(data);os.fchmod(f.fileno(),0o644);f.flush();os.fsync(f.fileno())
 os.replace(p,dest)
try:
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==expected[str(dest)];put(new);phase='reload_and_restart';subprocess.run(['systemctl','daemon-reload'],capture_output=True,check=True,timeout=20);subprocess.run(['systemctl','restart',unit],capture_output=True,check=True,timeout=20);phase='readiness';ready=False
 for _ in range(30):
  try:sock=socket.create_connection(('127.0.0.1',9123),timeout=0.25);sock.close();ready=True;break
  except OSError:time.sleep(0.1)
 assert ready,'listener_not_ready';q=subprocess.run(['systemctl','show',unit,'-p','User','-p','Group','-p','DynamicUser','-p','MainPID','-p','ActiveState'],capture_output=True,text=True,timeout=5);after=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x);assert after['ActiveState']=='active' and after['User']=='daemon-alert-syslog' and after['Group']=='daemon-alert-syslog' and after['DynamicUser']=='yes' and after['MainPID']!=before['MainPID'];uid=int(next(x for x in pathlib.Path('/proc',after['MainPID'],'status').read_text().splitlines() if x.startswith('Uid:')).split()[1]);assert uid not in [0,65534]
 phase='local_forwarding';marker='DAEMONIdentityAcceptance'+str(time.time_ns());stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();body={'status':'resolved','commonLabels':{'alertname':marker,'severity':'info'},'alerts':[{'status':'resolved','labels':{'alertname':marker,'severity':'info','instance':'local-acceptance'},'annotations':{'summary':marker,'description':'Dedicated local alert identity acceptance.'},'startsAt':stamp,'endsAt':stamp}]};start=int(time.time())-2;response=urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9123/alerts',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=5);assert response.status in [200,202,204];found=False
 for _ in range(8):
  q=subprocess.run(['journalctl','-t','daemon-alertmanager','--since','@'+str(start),'-n','30','--no-pager','-o','json'],capture_output=True,text=True,timeout=10);found=q.returncode==0 and any(marker in json.loads(line).get('MESSAGE','') for line in q.stdout.splitlines() if line.strip())
  if found:break
  time.sleep(0.15)
 assert found,'local_journal_delivery_unconfirmed';phase='final_validator';q=subprocess.run(['systemd-analyze','verify','--man=no',unit,'prometheus.service'],capture_output=True,text=True,timeout=20);assert q.returncode==0 and not q.stderr.strip();out={'observed_at':time.time(),'dynamic_dedicated_identity':True,'shared_nobody_identity_removed':True,'only_adapter_restarted':True,'native_validation_warning_free':True,'local_http_accepted':True,'local_journal_delivery_verified':True,'indexed_delivery_tested':False,'worker_unchanged':hashlib.sha256(pathlib.Path(worker).read_bytes()).hexdigest()==expected[worker],'base_unit_only_identity_delta':True,'base_unit_sha256':new_hash,'checkpoint':str(cp),'production_network_changed':False};p=cp/'result.json';p.write_text(json.dumps(out,indent=2));p.chmod(0o600);print(json.dumps(out))
except Exception as error:
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==new_hash;put(before_bytes);subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True,timeout=20);subprocess.run(['systemctl','restart',unit],check=True,capture_output=True,timeout=20);print(json.dumps({'identity_change_rolled_back':True,'phase':phase,'error_type':type(error).__name__,'checkpoint':str(cp)}))
