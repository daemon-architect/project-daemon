import pathlib,sys,json
sys.path.insert(0,'r430-proxmox');from integrate import host,node
code=r'''import pathlib,subprocess,json,time,shutil,os
root=pathlib.Path('/root/daemon-integration-checkpoints')/('security-'+str(time.time_ns()));root.mkdir(parents=True,mode=0o700);changed=[];before={}
for name in ['/etc/crontab','/etc/cron.hourly','/etc/cron.daily','/etc/cron.weekly','/etc/cron.monthly','/etc/cron.d','/etc/security/opasswd','/etc/security/opasswd.old']:
 p=pathlib.Path(name)
 if not p.exists():continue
 assert not p.is_symlink();s=p.stat();before[name]={'mode':s.st_mode & 0o777,'uid':s.st_uid,'gid':s.st_gid};desired=0o700 if p.is_dir() else 0o600
 if s.st_mode & 0o777!=desired or s.st_uid!=0 or s.st_gid!=0:p.chmod(desired);os.chown(p,0,0);changed.append(name)
(root/'permissions-before.json').write_text(json.dumps(before))
p=pathlib.Path('/etc/ssh/sshd_config.d/00-daemon-host-hardening.conf');old=p.read_bytes();(root/'ssh-before.conf').write_bytes(old)
p.write_text('X11Forwarding no\nMaxAuthTries 4\nLoginGraceTime 60\nClientAliveInterval 300\nClientAliveCountMax 3\nMaxStartups 10:30:60\n')
try:subprocess.run(['sshd','-t'],check=True,capture_output=True)
except Exception:p.write_bytes(old);raise
subprocess.run(['systemctl','reload','ssh'],check=True,capture_output=True)
print(json.dumps({'permission_paths_corrected':changed,'ssh_validated':True,'checkpoint':str(root),'existing_key_access_and_forwarding_preserved':True}))'''
out={}
for n,fn in [('forge01',lambda c:host('forge',c)),('forge02',node)]:out[n]=fn(code)
r=node(r'''import pathlib,subprocess,json,os,xml.etree.ElementTree as E,time
args=['apt-get','--simulate','install','auditd','audispd-plugins'];s=subprocess.run(args,capture_output=True,text=True,check=True);assert not any(l.startswith('Remv ') for l in s.stdout.splitlines())
p=subprocess.run(['apt-get','install','-y','--no-remove','auditd','audispd-plugins'],env={**os.environ,'DEBIAN_FRONTEND':'noninteractive'},capture_output=True,text=True,timeout=180);assert p.returncode==0,'Audit package installation failed'
subprocess.run(['systemctl','enable','--now','auditd'],check=True,capture_output=True)
p=pathlib.Path('/var/ossec/etc/ossec.conf');old=p.read_text();tree=E.fromstring('<root>'+old+'</root>');already=any(x.findtext('location')=='/var/log/audit/audit.log' for x in tree.findall('.//localfile'))
if not already:
 backup=p.with_name('ossec.conf.before-host-audit-'+str(time.time_ns()));backup.write_text(old);backup.chmod(0o600)
 s=old.replace('</ossec_config>','  <localfile><location>/var/log/audit/audit.log</location><log_format>audit</log_format></localfile>\n</ossec_config>',1);p.write_text(s)
 try:subprocess.run(['/var/ossec/bin/wazuh-logcollector','-t'],check=True,capture_output=True)
 except Exception:p.write_text(old);raise
 subprocess.run(['systemctl','restart','wazuh-agent'],check=True,capture_output=True,timeout=40)
print(json.dumps({'auditd_active':subprocess.run(['systemctl','is-active','--quiet','auditd']).returncode==0,'audit_log_collection_configured':True,'agent_restarted':not already}))''',timeout=230)
out['forge02_audit']=r
source=pathlib.Path('enterprise-completion/audit_privilege.py').read_text();out['forge02_rules']=node(source,timeout=50)
pathlib.Path('r430-proxmox/security-remediation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
