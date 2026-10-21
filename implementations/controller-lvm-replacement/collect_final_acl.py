import os,json,base64,stat
ROOTS=['/opt', '/usr/local', '/etc', '/var/lib/daemon', '/var/lib/systemd', '/var/lib/rsyslog', '/var/lib/clamav', '/var/log', '/var/ossec', '/root', '/home', '/srv', '/var/spool/cron', '/var/cache/daemon', '/.cache']
rows=[]
for root in ROOTS:
 for parent,dirs,files in os.walk(root,followlinks=False):
  for name in ['']+files:
   p=os.path.join(parent,name) if name else parent
   if os.path.islink(p):continue
   attrs={}
   for key in ['system.posix_acl_access','system.posix_acl_default']:
    try:attrs[key]=base64.b64encode(os.getxattr(p,key,follow_symlinks=False)).decode()
    except OSError as e:
     if e.errno not in [2,61,95]:raise
   if attrs:rows.append({'path':p,'attributes':attrs})
print(json.dumps({'roots':ROOTS,'entries':rows}))
