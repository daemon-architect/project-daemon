import pathlib,os,json,base64
m=json.loads(pathlib.Path('/var/tmp/controller-acl.json').read_text())
for root in m['roots']:
 assert root in ['/opt', '/usr/local', '/etc', '/var/lib/daemon', '/var/lib/systemd', '/var/lib/rsyslog', '/var/lib/clamav', '/var/log', '/var/ossec', '/root', '/home', '/srv', '/var/spool/cron', '/var/cache/daemon', '/.cache']
 for parent,dirs,files in os.walk(root,followlinks=False):
  for name in ['']+files:
   p=os.path.join(parent,name) if name else parent
   if os.path.islink(p):continue
   for key in ['system.posix_acl_access','system.posix_acl_default']:
    try:os.removexattr(p,key,follow_symlinks=False)
    except OSError as e:
     if e.errno not in [2,61,95]:raise
for entry in m['entries']:
 p=entry['path'];assert any(p==r or p.startswith(r+'/') for r in m['roots']);assert not os.path.islink(p)
 for key,value in entry['attributes'].items():
  assert key in ['system.posix_acl_access','system.posix_acl_default'];b=base64.b64decode(value);os.setxattr(p,key,b,follow_symlinks=False);assert os.getxattr(p,key,follow_symlinks=False)==b
pathlib.Path('/var/lib/daemon/controller-replacement-staging/acl-acceptance.json').write_text(json.dumps({'native_acl_restore_verified':True,'entries':len(m['entries'])}))
