"""Read-only verification for the Enterprise SSH session guard."""
import json,subprocess,pathlib,socket
wanted=['maxauthtries','clientaliveinterval','clientalivecountmax']
p=subprocess.run(['/usr/sbin/sshd','-t'],capture_output=True);assert p.returncode==0,'SSH_SYNTAX_FAILED'
d=dict(l.split(None,1) for l in subprocess.check_output(['/usr/sbin/sshd','-T'],text=True).splitlines() if len(l.split(None,1))==2)
assert int(d['maxauthtries'])<=4 and 0<int(d['clientaliveinterval'])<=300 and 0<int(d['clientalivecountmax'])<=3,'LIMITS_FAILED'
with socket.create_connection(('127.0.0.1',22),5) as s:banner=s.recv(256)
assert banner.startswith(b'SSH-2.0-'),'SSH_PROTOCOL_FAILED'
meta=[]
for path in ['/etc/cron.daily','/etc/cron.weekly','/etc/cron.d']:
 p=pathlib.Path(path)
 if p.exists():
  st=p.stat();assert st.st_uid==0 and st.st_gid==0 and st.st_mode&0o777==0o700,'CRON_PERMISSIONS_FAILED';meta.append(path)
cp=max(pathlib.Path('/var/lib/daemon/security-hardening').glob('ssh-session-*'),key=lambda p:p.stat().st_mtime);prior=json.loads((cp/'before-effective.json').read_text())[0]
protected=['passwordauthentication','pubkeyauthentication','permitrootlogin','kbdinteractiveauthentication','usepam','authenticationmethods','allowusers','allowgroups','denyusers','denygroups','disableforwarding','maxstartups','logingracetime']
assert all(d.get(k)==prior.get(k) for k in protected),'AUTHORIZATION_DRIFT'
services={name:subprocess.run(['systemctl','is-active','--quiet',name]).returncode==0 for name in ['ssh','wazuh-agent']};assert all(services.values()),'SERVICE_HEALTH_FAILED'
print(json.dumps({'syntax_valid':True,'ssh_protocol_ready':True,'services':services,'authentication_preserved':True,'limits':{k:int(d[k]) for k in wanted},'cron_directory_count':len(meta)}))
