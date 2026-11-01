#!/usr/bin/python3
import json,pathlib,subprocess,time,os,grp,base64,hashlib,fcntl,sys
from argus_read import validate
ROOT=pathlib.Path('/var/lib/phoenix-soc');QUEUE=ROOT/'requests';RESULT=ROOT/'results';GID=grp.getgrnam('phoenix-web').gr_gid

def read(p):
 try:return json.loads(p.read_text())
 except (ValueError,OSError):return {}
def write(p,d):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d));os.chmod(t,0o640);os.chown(t,0,GID);t.replace(p)
def remote(v):
 r=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@192.168.80.12','/usr/bin/python3 /usr/local/lib/phoenix-soc/argus_read.py'],input=json.dumps(v),capture_output=True,text=True,timeout=65)
 if r.returncode:raise RuntimeError('Argus query failed')
 return json.loads(r.stdout)
def normal(n):return str(n or '').lower().split('.')[0]
def inventory():
 d=remote({'operation':'inventory'});v=read(pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json'));d['inventory_observed_at']=v.get('observed_at');hosts=[]
 for name,ip in [('Cerberus','192.168.80.1'),('RelayX','192.168.80.2'),('Arrakis','192.168.80.11'),('Caladan','192.168.80.13')]:hosts.append({'name':name,'addresses':[ip],'state':'Inventory member','type':'infrastructure'})
 for current in v.get('hosts',[]):
  name=current.get('node')
  if not isinstance(name,str) or not __import__('re').fullmatch(r'[a-z0-9][a-z0-9-]{0,62}',name):continue
  try:addresses=[__import__('socket').gethostbyname(name+'.daemon.home.arpa')]
  except OSError:addresses=[]
  hosts.append({'name':name,'addresses':addresses,'state':current.get('status','Inventory member'),'type':'infrastructure'})
 known={100:'192.168.80.12',501:'192.168.80.20',521:'192.168.80.21',525:'192.168.80.24'}
 for g in v.get('guests',[]):
  if g.get('template') or g.get('pool') not in ['CORE','OPS','SECURITY']:continue
  addresses=g.get('addresses',[])+g.get('configured_addresses',[])
  if not addresses and g.get('vmid') in known:addresses=[known[g['vmid']]]
  hosts.append({'name':g['name'],'addresses':addresses,'state':g.get('status'),'type':'virtual machine','vmid':g['vmid']})
 fleet=d.get('fleet',{}).get('items',[]);buckets=d.get('ingest',{}).get('buckets',{})
 for h in hosts:
  h['agents']=[a for a in fleet if normal(a.get('name'))==normal(h['name']) or set(a.get('addresses') or [])&set(h['addresses'])]
  h['log_evidence']=[];h['network_evidence']=[]
  for field in ['hosts','hostnames','syslog_hosts','host_ips','network_sources']:
   for b in buckets.get(field,{}).get('buckets',[]):
    if str(b['key']) in h['addresses'] or (field in ['hosts','hostnames','syslog_hosts'] and normal(b['key'])==normal(h['name'])):
     h['network_evidence' if field=='network_sources' else 'log_evidence'].append({'field':field,'value':b['key'],'count':b['doc_count'],'last_seen':b.get('last_seen',{}).get('value_as_string')})
 d['hosts']=hosts;d['limitations']=['24-hour aggregated observation counts, not unique events. Forwarded logs and network observations do not prove endpoint-agent coverage.','Fleet lists Elastic Agents only; Wazuh agents are separate. Unmatched names and aggregation limits may hide valid coverage.','Inventory-listed appliances are not automatically eligible for Elastic Agent installation.']
 write(ROOT/'inventory.json',d)
def jobs():
 now=time.time()
 for p in RESULT.iterdir():
  if p.is_file() and now-p.stat().st_mtime>900:p.unlink()
 for p in sorted(QUEUE.glob('*.json'))[:10]:
  ident=p.stem
  if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):continue
  out=RESULT/(ident+'.json');d={'id':ident,'finished_at':now,'state':'failed'}
  try:
   if p.is_symlink() or p.stat().st_size>2048:raise ValueError('Invalid request file')
   v=read(p);validate(v['filter'])
   if not 0<=now-v['requested_at']<180:raise ValueError('Request expired; submit again')
   write(out,{'id':ident,'state':'running','requested_at':v['requested_at'],'filter':v['filter']})
   r=remote({'operation':'pcap','filter':v['filter']});data=r.pop('data',None)
   if r.get('error'):raise ValueError(r['error'])
   if data:
    raw=base64.b64decode(data,validate=True)
    if len(raw)>21*1024**2 or hashlib.sha256(raw).hexdigest()!=r['sha256']:raise ValueError('Packet integrity check failed')
    f=RESULT/(ident+'.pcap');f.write_bytes(raw);os.chmod(f,0o640);os.chown(f,0,GID)
   d.update(r);d.update({'state':'ready' if data else 'empty','filter':v['filter'],'finished_at':time.time(),'expires_at':time.time()+900})
  except Exception as e:d['error']=str(e) if isinstance(e,ValueError) else 'Argus export unavailable; inspect worker journal'
  write(out,d);p.unlink(missing_ok=True);print(json.dumps({'event':'pcap_export','id':ident,'state':d['state'],'packets':d.get('packets',0)}),flush=True)
if __name__=='__main__':
 with (ROOT/'.lock').open('w') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:sys.exit(0)
  jobs()
  if time.time()-(ROOT/'inventory.json').stat().st_mtime>120 if (ROOT/'inventory.json').exists() else True:
   try:inventory()
   except Exception:print('Enterprise coverage refresh failed; previous snapshot will become stale',flush=True)
