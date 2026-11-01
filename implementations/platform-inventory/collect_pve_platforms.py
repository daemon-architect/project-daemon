#!/usr/bin/python3
"""Run locally on Forge as root; read-only fixed Enterprise cohort."""
import pathlib,json,subprocess,concurrent.futures,time,platform
ids={100,501,521,522,523,525,529,531,532,540,541};resources=json.loads(subprocess.check_output(['pvesh','get','/cluster/resources','--output-format','json'],text=True));guests=[x for x in resources if x.get('type')=='qemu' and x.get('vmid') in ids]
def collect(g):
 vmid=g['vmid'];p='/nodes/forge-01/qemu/'+str(vmid);cfg=json.loads(subprocess.check_output(['pvesh','get',p+'/config','--output-format','json'],text=True,timeout=15));out={'vmid':vmid,'name':g.get('name'),'state':g.get('status'),'configured_resources':{k:cfg[k] for k in ['cores','sockets','memory','balloon','onboot','ostype'] if k in cfg},'os_evidence':'unavailable','root_filesystem_evidence':'unavailable'}
 if g.get('status')!='running':return out
 for command,label in [('get-osinfo','os'),('get-fsinfo','root_filesystem')]:
  q=subprocess.run(['pvesh','get',p+'/agent/'+command,'--output-format','json'],capture_output=True,text=True,timeout=20)
  if q.returncode:continue
  try:r=json.loads(q.stdout).get('result')
  except ValueError:continue
  if label=='os' and isinstance(r,dict):out[label]={k:r[k] for k in ['id','name','version','version-id','pretty-name','kernel-release','kernel-version','machine'] if k in r};out['os_evidence']='current guest-agent read-only query'
  elif label=='root_filesystem' and isinstance(r,list):
   roots=[x for x in r if x.get('mountpoint')=='/' or str(x.get('mountpoint','')).rstrip(chr(92))=='C:']
   if roots:out[label]=[{k:x[k] for k in ['type','total-bytes','used-bytes'] if k in x} for x in roots];out['root_filesystem_evidence']='current guest-agent read-only query'
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(collect,guests))
osinfo=dict(x.split('=',1) for x in pathlib.Path('/etc/os-release').read_text().splitlines() if x.startswith(('ID=','VERSION_ID=','PRETTY_NAME=')));hardware={}
for field in ['sys_vendor','product_name']:
 p=pathlib.Path('/sys/class/dmi/id')/field
 if p.exists():hardware[field]=p.read_text().strip()
print(json.dumps({'observed_at':time.time(),'hypervisor':{'os':osinfo,'kernel':platform.release(),'virtualization_version':subprocess.check_output(['pveversion'],text=True).strip(),'hardware':hardware},'guests':rows,'read_only':True,'power_actions':False,'credentials_notes_addresses_and_identifiers_excluded':True}))
