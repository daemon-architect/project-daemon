"""Constrain SSH authentication attempts and detect unresponsive peers without changing authentication policy."""
import json,pathlib,subprocess,time,os,stat
os.umask(0o077)
settings=pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-connection-health.conf')
assert not settings.is_symlink(),'SYMLINK_CONFIG'
ssh='/usr/sbin/sshd';protected=['passwordauthentication','pubkeyauthentication','permitrootlogin','kbdinteractiveauthentication','usepam','authenticationmethods','allowusers','allowgroups','denyusers','denygroups','disableforwarding','maxstartups','logingracetime']
def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=20)
def effective(context=None):
 a=[ssh,'-T']+(['-C',context] if context else []);r=run(a);assert r.returncode==0,'SSH_CONFIGURATION_INVALID'
 return dict(l.split(None,1) for l in r.stdout.splitlines() if len(l.split(None,1))==2)
contexts=[None,'user=root,host=localhost,addr=127.0.0.1','user=operator,host=localhost,addr=127.0.0.1']
before=[effective(x) for x in contexts];base=before[0]
interval=int(base.get('clientaliveinterval','0'));interval=min(interval,300) if interval>0 else 300
count=int(base.get('clientalivecountmax','3'));count=min(count,3) if count>0 else 3
attempts=min(int(base.get('maxauthtries','6')),4)
content='# Managed connection health and authentication-attempt limits. Authentication methods and user access are unchanged.\nClientAliveInterval '+str(interval)+'\nClientAliveCountMax '+str(count)+'\nMaxAuthTries '+str(attempts)+'\n'
cp=pathlib.Path('/var/lib/daemon/security-hardening')/('ssh-session-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);cp.parent.chmod(0o700)
old=settings.read_bytes() if settings.exists() else None
if old is not None:(cp/'prior-dropin').write_bytes(old)
(cp/'before-effective.json').write_text(json.dumps(before));meta=[]
for p in ['/etc/cron.daily','/etc/cron.weekly','/etc/cron.d']:
 f=pathlib.Path(p)
 if f.exists():
  s=f.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==0 and s.st_gid==0,'CRON_OWNER_REVIEW_REQUIRED';meta.append({'path':p,'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid})
(cp/'cron-metadata.json').write_text(json.dumps(meta))
state={'changed':False,'checkpoint':str(cp),'authentication_preserved':False,'cron_directories_hardened':0}
try:
 settings.parent.mkdir(parents=True,exist_ok=True);settings.write_text(content);settings.chmod(0o644)
 assert run([ssh,'-t']).returncode==0,'SSH_SYNTAX_CHECK_FAILED'
 after=[effective(x) for x in contexts]
 for b,a in zip(before,after):
  assert all(a.get(k)==b.get(k) for k in protected),'PROTECTED_SETTING_CHANGED'
  assert int(a['maxauthtries'])<=4 and 0<int(a['clientaliveinterval'])<=300 and 0<int(a['clientalivecountmax'])<=3,'TARGET_LIMIT_NOT_EFFECTIVE'
 for x in meta:
  if x['mode']!=0o700:pathlib.Path(x['path']).chmod(0o700);state['cron_directories_hardened']+=1
 r=run(['systemctl','reload','ssh']);assert r.returncode==0 and run(['systemctl','is-active','--quiet','ssh']).returncode==0,'SSH_RELOAD_FAILED'
 state.update(changed=True,authentication_preserved=True,max_auth_tries=attempts,client_alive_interval=interval,client_alive_count_max=count,ssh_active=True)
except Exception as e:
 if old is None:settings.unlink(missing_ok=True)
 else:settings.write_bytes(old)
 for x in meta:pathlib.Path(x['path']).chmod(x['mode'])
 run(['systemctl','reload','ssh']);state.update(rolled_back=True,error_type=type(e).__name__,error_code=str(e) if isinstance(e,AssertionError) else 'NATIVE_OPERATION_FAILED')
(cp/'result.json').write_text(json.dumps(state));print(json.dumps(state))
