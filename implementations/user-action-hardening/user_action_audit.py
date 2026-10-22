"""Audit human-session file/security actions; preserve existing rules and services."""
import pathlib,subprocess,json,re,time,shutil,os
GROUPS={'perm_mod':['chmod','fchmod','fchmodat','chown','fchown','lchown','fchownat','setxattr','lsetxattr','fsetxattr','removexattr','lremovexattr','fremovexattr'],'delete':['unlink','unlinkat','rename','renameat'],'mounts':['mount'],'access':['creat','open','openat','truncate','ftruncate']}
def apply():
 def cmd(*a):return subprocess.check_output(a,text=True,stderr=subprocess.PIPE).strip()
 status=cmd('auditctl','-s');assert re.search(r'^enabled\s+1$',status,re.M)
 assert cmd('uname','-m')=='x86_64'
 uid=re.search(r'^UID_MIN\s+(\d+)',pathlib.Path('/etc/login.defs').read_text(),re.M);assert uid and int(uid[1])==1000
 before=cmd('auditctl','-l');target=pathlib.Path('/etc/audit/rules.d/64-daemon-user-actions.rules');assert not target.exists()
 # Existing keys need a deliberate merge rather than duplicate broad audit rules.
 assert not any(re.search(r'(?:key=|-k )'+key+r'(?:\s|$)',before) for key in GROUPS)
 lines=['# Human login UID >= 1000 only; excludes unset service login UIDs.']
 for arch in ['b64','b32']:
  for key,calls in GROUPS.items():
   base='-a always,exit -F arch='+arch+' -S '+','.join(calls)+' -F auid>=1000 -F auid!=unset'
   if key=='access':lines.extend(base+' -F exit='+err+' -k '+key for err in ['-EACCES','-EPERM'])
   else:lines.append(base+' -k '+key)
 tools=[]
 for path,key in [('/usr/bin/chcon','perm_chng'),('/usr/bin/setfacl','perm_chng'),('/usr/bin/chacl','perm_chng'),('/usr/sbin/usermod','usermod')]:
  if pathlib.Path(path).is_file() and not pathlib.Path(path).is_symlink():lines.append('-a always,exit -F path='+path+' -F perm=x -F auid>=1000 -F auid!=unset -k '+key);tools.append(path)
 cp=pathlib.Path('/var/lib/daemon/security-hardening')/('user-actions-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700);(cp/'rules-before.txt').write_text(before);(cp/'status-before.txt').write_text(status)
 try:
  target.write_text('\n'.join(lines)+'\n');target.chmod(0o600)
  subprocess.run(['augenrules','--load'],capture_output=True,check=True,timeout=30)
  after=cmd('auditctl','-l');assert all(re.search(r'(?:key=|-k )'+key+r'(?:\s|$)',after) for key in GROUPS)
  assert cmd('systemctl','is-active','auditd')=='active'
 except Exception:
  target.unlink(missing_ok=True);subprocess.run(['augenrules','--load'],capture_output=True,timeout=30);raise
 r={'observed_at':time.time(),'rules_added':len(lines)-1,'watched_tools':tools,'login_uid_min':1000,'unset_login_uid_excluded':True,'audit_active':True,'checkpoint':str(cp)};(cp/'receipt.json').write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':print(json.dumps(apply()))
