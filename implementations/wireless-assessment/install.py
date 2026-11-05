#!/usr/bin/python3
"""Explicit component installation on an accepted Phoenix controller or OPNsense.

No key bootstrap, package installs, network policy edits, scans or reboots.
Reads site settings from a root-private JSON file. Review the plan before use.
"""
import argparse,hashlib,ipaddress,json,os,pathlib,re,shutil,stat,subprocess,time
BASE=pathlib.Path(__file__).resolve().parent

def settings(path,role):
 p=pathlib.Path(path);s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077 or s.st_size>8192:raise ValueError('Private owned regular settings required')
 v=json.loads(p.read_text());fields={'interface_id'} if role=='cerberus' else {'wifi_cidr'}
 if set(v)!=fields:raise ValueError('Unexpected settings')
 if role=='cerberus':
  if not re.fullmatch('[a-z0-9]{1,16}',v['interface_id']):raise ValueError('Native interface ID required')
 else:
  n=ipaddress.ip_network(v['wifi_cidr'],strict=True)
  if n.version!=4 or not n.subnet_of(ipaddress.ip_network('192.168.0.0/16')) or not 24<=n.prefixlen<=30:raise ValueError('Explicit supported private Wi-Fi scope required')
 return v

def plan(role,v):
 if role=='cerberus':
  p=pathlib.Path('/usr/local/sbin/daemon-phoenix-observe.php');s=p.read_text();needle='echo json_encode($data),"\\n";'
  if s.count(needle)!=1 or 'daemon_wifi_snapshot' in s:raise ValueError('Receiver changed/already extended; compare before installing')
  return {'/usr/local/libexec/daemon-wifi-observer.php':(BASE/'wifi_observer.php').read_text(),'/usr/local/etc/daemon-wifi-observer.json':json.dumps(v),str(p):s.replace(needle,"require_once '/usr/local/libexec/daemon-wifi-observer.php';\n$data['wireless']=daemon_wifi_snapshot($x);\n"+needle)}
 files={str(pathlib.Path('/opt/daemon/phoenix-tools')/n):(BASE/n).read_text() for n in ['wireless.py','core.py','catalog_worker.py','worker.py','index.html','tools_api.py']}
 files['/opt/daemon/phoenix/api/tools_api.py']=(BASE/'tools_api.py').read_text()
 monitor=pathlib.Path('/opt/daemon/phoenix/execution/cerberus_status_monitor.py');s=monitor.read_text();needle=" tmp=target.with_suffix('.tmp');"
 if s.count(needle)!=1 or 'wireless.ingest' in s:raise ValueError('Collector changed/already extended; compare before installing')
 files[str(monitor)]=s.replace(needle," if filename=='cerberus-current.json':\n  sys.path.insert(0,'/opt/daemon/phoenix-tools')\n  import wireless\n  try:wireless.ingest(d.get('wireless',{}))\n  except Exception:wireless.history_failure()\n"+needle)
 policy=pathlib.Path('/opt/daemon/phoenix-tools/policy.json');d=json.loads(policy.read_text())
 if any(n['id']=='wifi' for n in d['networks']):raise ValueError('Existing wireless policy requires reconciliation')
 d['networks'].append({'id':'wifi','name':'Wi-Fi devices','environment':'wireless','cidr':v['wifi_cidr'],'enabled':True});files[str(policy)]=json.dumps(d,indent=2)+'\n'
 files['/etc/systemd/system/phoenix-tools.service.d/91-wireless-scope.conf']='[Service]\nIPAddressAllow='+v['wifi_cidr']+'\n'
 files['/etc/systemd/system/phoenix-cerberus-observer.service.d/91-wireless-history.conf']='[Service]\nReadWritePaths=/var/lib/phoenix-tools-catalog\n'
 files['/etc/systemd/system/phoenix-api.service.d/zz-wireless-reviews.conf']='[Service]\nReadWritePaths=/var/lib/phoenix-tools/reviews\n'
 return files

def main():
 a=argparse.ArgumentParser();a.add_argument('--role',choices=['controller','cerberus'],required=True);a.add_argument('--settings',required=True);a.add_argument('--apply',action='store_true');args=a.parse_args()
 if os.geteuid()!=0:raise ValueError('Authorized root maintenance required')
 v=settings(args.settings,args.role);files=plan(args.role,v)
 # Validate executable sources before any production writes.
 for n,s in files.items():
  if n.endswith('.py'):compile(s,n,'exec')
 if args.role=='controller':
  if list(pathlib.Path('/var/lib/phoenix-tools/requests').glob('*.json')):raise ValueError('Scanner busy; wait for completion')
 if not args.apply:
  print(json.dumps({'plan_only':True,'role':args.role,'paths':list(files),'settings_values_printed':False,'production_changed':False}));return
 base=pathlib.Path('/root/daemon-wireless-checkpoints');base.mkdir(mode=0o700,exist_ok=True);cp=base/str(time.time_ns());cp.mkdir(mode=0o700);manifest={}
 try:
  for n,s in files.items():
   p=pathlib.Path(n);p.parent.mkdir(parents=True,exist_ok=True);prior=None
   if p.exists():
    st=p.stat();prior={'uid':st.st_uid,'gid':st.st_gid,'mode':st.st_mode&0o7777};dest=cp/n.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
   manifest[n]={'prior':prior,'sha256':hashlib.sha256(s.encode()).hexdigest()}
   t=p.with_suffix(p.suffix+'.wireless-pending');t.write_text(s);t.chmod(prior['mode'] if prior else 0o600 if args.role=='cerberus' else 0o644)
   if prior:os.chown(t,prior['uid'],prior['gid'])
   if args.role=='cerberus' and n.endswith('.php'):subprocess.run(['/usr/local/bin/php','-l',str(t)],stdout=subprocess.DEVNULL,check=True)
   t.replace(p)
 finally:(cp/'manifest.json').write_text(json.dumps(manifest,indent=2));(cp/'manifest.json').chmod(0o600)
 if args.role=='controller':
  import pwd,grp
  p=pathlib.Path('/var/lib/phoenix-tools/reviews');p.mkdir(mode=0o700,exist_ok=True);os.chown(p,pwd.getpwnam('phoenix-web').pw_uid,grp.getgrnam('phoenix-web').gr_gid);p.chmod(0o700)
  subprocess.run(['systemctl','daemon-reload'],check=True)
  rw=subprocess.check_output(['systemctl','show','phoenix-api.service','-p','ReadWritePaths','--value'],text=True)
  if str(p) not in rw:raise ValueError('Review write boundary overridden; stop before API restart')
  subprocess.run(['systemctl','start','phoenix-cerberus-observer.service'],check=True,timeout=110);subprocess.run(['systemctl','start','phoenix-tools-catalog.service'],check=True,timeout=20);subprocess.run(['systemctl','restart','phoenix-api.service'],check=True,timeout=25)
 print(json.dumps({'installed':True,'checkpoint':str(cp),'role':args.role,'acceptance_required':True,'network_policy_changed':False}))
if __name__=='__main__':main()
