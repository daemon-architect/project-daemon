#!/usr/bin/python3
"""Forced-command read-only host observation; excludes credentials and guest notes."""
import json,pathlib,subprocess,time,re
import os,sys
command=os.environ.get('SSH_ORIGINAL_COMMAND','')
if command=='packages':
 import pathlib,json,sqlite3,base64,subprocess,gzip,tempfile
 files={}
 for n in ['etc/os-release','etc/debian_version','etc/redhat-release','etc/system-release','var/lib/dpkg/status']:
  p=pathlib.Path('/'+n)
  if p.is_file():files[n]=base64.b64encode(gzip.compress(p.read_bytes())).decode()
 if 'var/lib/dpkg/status' not in files:
  for n in ['usr/lib/sysimage/rpm/rpmdb.sqlite','var/lib/rpm/rpmdb.sqlite']:
   p=pathlib.Path('/'+n)
   if p.is_file():
    with tempfile.TemporaryDirectory(prefix='daemon-package-metadata-',dir='/var/tmp') as temp:
     backup=pathlib.Path(temp)/'rpm.sqlite';source=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True);dest=sqlite3.connect(str(backup));source.backup(dest);dest.close();source.close();files[n]=base64.b64encode(gzip.compress(backup.read_bytes())).decode()
    break
 print(json.dumps({'files':files,'running_kernel':subprocess.check_output(['uname','-r'],text=True).strip()}))
 sys.exit(0)
if command=='coverage':
 import pathlib
 sys.stdout.write(pathlib.Path('/var/lib/daemon/coverage-guard/current.json').read_text());sys.exit(0)
if command:raise SystemExit('Unsupported read-only observation request')
out={'schema':'daemon.proxmox-host.v1','observed_at':time.time(),'host':'forge-02','available':True,'errors':[]}
def query(name,args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=12)
 if p.returncode:out['errors'].append(name);return None
 return p.stdout
s=query('host',['pvesh','get','/nodes/forge-02/status','--output-format','json'])
if s:
 h=json.loads(s);out['host_status']={k:h[k] for k in ['pveversion','uptime','memory','rootfs','cpuinfo','current-kernel'] if k in h}
s=query('storage',['pvesh','get','/nodes/forge-02/storage','--output-format','json'])
if s:out['storage']=[{k:x[k] for k in ['storage','type','active','enabled','total','used','avail'] if k in x} for x in json.loads(s)]
config=query('storage_configuration',['pvesh','get','/storage','--output-format','json'])
if config:
 stores={x['storage']:x for x in json.loads(config)}
 for store in out.get('storage',[]):
  cfg=stores.get(store['storage'],{});store['provider_address']=cfg.get('server');store['read_only']='ro' in str(cfg.get('options','')).split(',')
  scope=cfg.get('nodes',[]);scope=scope.split(',') if isinstance(scope,str) else scope;store['in_scope']=not scope or 'forge-02' in scope
 out['storage']=[x for x in out.get('storage',[]) if x.get('in_scope') and x.get('enabled',True)]
s=query('guests',['pvesh','get','/cluster/resources','--type','vm','--output-format','json'])
if s:out['guests']=[{k:x[k] for k in ['vmid','name','node','type','status','maxcpu','maxmem'] if k in x} for x in json.loads(s) if x.get('node')=='forge-02']
b=pathlib.Path('/proc/net/bonding/bond0').read_text();members=[]
for chunk in b.split('Slave Interface: ')[1:]:
 name=chunk.splitlines()[0];m=re.search(r'MII Status: (\w+)',chunk);speed=re.search(r'Speed: ([^\n]+)',chunk)
 members.append({'name':name,'link':m.group(1) if m else 'unknown','speed':speed.group(1) if speed else 'unknown'})
out['bond']={'mode':'802.3ad' if '802.3ad' in b else 'unknown','members':members,'active_links':sum(x['link']=='up' for x in members)}
out['broken_10g_driver_loaded']=pathlib.Path('/sys/module/bnx2x').exists()
out['core_services_active']=subprocess.run(['systemctl','is-active','--quiet','pveproxy','pvedaemon','pve-cluster']).returncode==0
out['failed_units']=query('failed_units',['systemctl','--failed','--no-legend']).splitlines()
cluster_status=query('cluster_status',['pvecm','status'])
if cluster_status:
 def number(label):
  m=re.search(r'^'+re.escape(label)+r':\s+(\d+)',cluster_status,re.M);return int(m.group(1)) if m else None
 m=re.search(r'^Name:\s+(\S+)',cluster_status,re.M)
 out['cluster']={'name':m.group(1) if m else None,'nodes':number('Nodes'),'expected_votes':number('Expected votes'),'total_votes':number('Total votes'),'quorum':number('Quorum'),'quorate':bool(re.search(r'^Quorate:\s+Yes',cluster_status,re.M)),'qdevice_registered':'Qdevice' in cluster_status,'qdevice_live_members':len(re.findall(r'\bA,V,NMW\b',cluster_status))}
print(json.dumps(out))
