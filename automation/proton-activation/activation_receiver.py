#!/usr/local/bin/python3
"""Restricted wg4-only profile activation, with independent timed rollback. Never emits secrets."""
import base64,fcntl,ipaddress,json,os,re,subprocess,sys,time,uuid,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path('/conf/daemon-proton-activation');CONF=Path('/usr/local/etc/wireguard/wg4.conf')
SERVER='PINNED_WG4_SERVER_UUID';PEER='PINNED_WG4_PEER_UUID'
def run(args,stdin=None,timeout=25):
 p=subprocess.run(args,input=stdin,text=True,capture_output=True,timeout=timeout)
 if p.returncode:raise RuntimeError('Command failed')
 return p.stdout

def fields(root):
 s=root.find('.//wireguard/server/servers/server[@uuid="'+SERVER+'"]');p=root.find('.//wireguard/client/clients/client[@uuid="'+PEER+'"]')
 if s is None or p is None or s.findtext('instance')!='4' or s.findtext('enabled')!='1':raise ValueError('Pinned wg4 configuration unavailable')
 return s,p

def validate(v,root):
 if set(v)!={'action','profile'} or v['action'] not in ('preflight','activate'):raise ValueError('Invalid request')
 p=v['profile'];s,c=fields(root)
 for k in ['private_key','public_key']:
  if not isinstance(p.get(k),str) or len(base64.b64decode(p[k],validate=True))!=32:raise ValueError('Invalid key')
 if not ipaddress.ip_address(p['endpoint']).is_global or ipaddress.ip_address(p['endpoint']).version!=4:raise ValueError('Invalid endpoint')
 if type(p['port']) is not int or not 1<=p['port']<=65535:raise ValueError('Invalid port')
 if p['address']!=s.findtext('tunneladdress'):raise ValueError('Profile address differs from existing wg4 address')
 if (c.findtext('psk') or '').strip():raise ValueError('Preshared-key profile unsupported')
 if len(run(['/usr/bin/wg','show','wg4','peers']).split())!=1:raise ValueError('Unexpected wg4 peers')
 return p

def signature(root):
 root=ET.fromstring(ET.tostring(root));s,p=fields(root)
 for n,keys in [(s,['privkey','pubkey']),(p,['pubkey','serveraddress','serverport'])]:
  for k in keys:n.find(k).text='REDACTED_MUTABLE'
 # OPNsense revision metadata changes on save, not configuration.
 rev=root.find('revision')
 if rev is not None:root.remove(rev)
 for n in root.iter():
  n.tail=None
  if n.text is not None:n.text=n.text.strip() or None
 return ET.tostring(root)

def runtime_invariants(text):
 """Peer order and learned roaming endpoints are observations, not policy."""
 interface=[];peers=[];current=interface;is_peer=False
 for raw in text.splitlines():
  line=raw.strip()
  if line=='[Interface]':current=interface;is_peer=False
  elif line=='[Peer]':current=[];peers.append(current);is_peer=True
  elif '=' in line:
   key,value=(x.strip() for x in line.split('=',1))
   if not (is_peer and key=='Endpoint'):current.append((key,value))
 return tuple(sorted(interface)),tuple(sorted(tuple(sorted(p)) for p in peers))

PHP=r'''set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
$v=json_decode(stream_get_contents(STDIN),true);$c=\OPNsense\Core\Config::getInstance();$c->lock();
try{$x=$c->object();$s=null;$p=null;foreach($x->OPNsense->wireguard->server->servers->server as $a)if((string)$a['uuid']===$v['server'])$s=$a;foreach($x->OPNsense->wireguard->client->clients->client as $a)if((string)$a['uuid']===$v['peer'])$p=$a;if($s===null||$p===null||(string)$s->instance!=='4')throw new Exception();
foreach($v['s'] as $k=>$val){if(!in_array($k,['privkey','pubkey'],true))throw new Exception();$s->$k=$val;}foreach($v['p'] as $k=>$val){if(!in_array($k,['pubkey','serveraddress','serverport'],true))throw new Exception();$p->$k=$val;}
\OPNsense\Wireguard\Server::flushCacheData();\OPNsense\Wireguard\Client::flushCacheData();foreach([new \OPNsense\Wireguard\Server(),new \OPNsense\Wireguard\Client()] as $m)if(count($m->performValidation(true)))throw new Exception();
$c->save(['description'=>'Phoenix guarded Proton wg4 profile change; other tunnels unchanged']);$c->unlock();echo 'ok';}catch(Throwable $e){$c->unlock();exit(1);}'''

def save_settings(s,p):run(['/usr/local/bin/php','-r',PHP],json.dumps({'server':SERVER,'peer':PEER,'s':s,'p':p}))
def atomic(p,text):
 q=p.with_suffix('.pending');q.write_text(text);q.chmod(0o600);q.replace(p)
def rollback(d):
 v=json.loads((d/'snapshot.json').read_text());save_settings(v['s'],v['p']);atomic(CONF,(d/'generated.conf').read_text());run(['/usr/bin/wg','syncconf','wg4',str(d/'runtime.conf')]);atomic(d/'state','rolled_back')
def watch(d):
 time.sleep(150)
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if (d/'state').read_text()=='pending':rollback(d)
def activate(p,root):
 d=ROOT/uuid.uuid4().hex;d.mkdir(mode=0o700);s,c=fields(root)
 atomic(d/'snapshot.json',json.dumps({'s':{k:s.findtext(k) or '' for k in ['privkey','pubkey']},'p':{k:c.findtext(k) or '' for k in ['pubkey','serveraddress','serverport']}}))
 atomic(d/'runtime.conf',run(['/usr/bin/wg','showconf','wg4']));atomic(d/'generated.conf',CONF.read_text());atomic(d/'state','pending')
 subprocess.Popen([sys.executable,__file__,'--watch',d.name],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,close_fds=True)
 others={i:run(['/usr/bin/wg','showconf',i]) for i in run(['/usr/bin/wg','show','interfaces']).split() if i!='wg4'}
 stage='save_profile';samples=[]
 try:
  pub=run(['/usr/bin/wg','pubkey'],p['private_key']+'\n').strip()
  save_settings({'privkey':p['private_key'],'pubkey':pub},{'pubkey':p['public_key'],'serveraddress':p['endpoint'],'serverport':str(p['port'])})
  if signature(root)!=signature(ET.parse('/conf/config.xml').getroot()):raise RuntimeError('Protected configuration changed')
  candidate=(d/'runtime.conf').read_text()
  for key,value in [('PrivateKey',p['private_key']),('PublicKey',p['public_key']),('Endpoint',p['endpoint']+':'+str(p['port']))]:
   candidate,count=re.subn(r'(?m)^'+key+r'\s*=.*$',key+' = '+value,candidate)
   if count!=1:raise RuntimeError('Unexpected runtime configuration')
  stage='apply_runtime';atomic(d/'candidate.conf',candidate);atomic(CONF,candidate);run(['/usr/bin/wg','syncconf','wg4',str(d/'candidate.conf')])
  stage='validate_tunnel';healthy=False
  for _ in range(5):
   time.sleep(3)
   obs=json.loads(run(['/usr/local/bin/php','/usr/local/sbin/daemon-phoenix-observe.php'],timeout=15));v=obs.get('vpn_egress') or {}
   rows=run(['/usr/bin/wg','show','wg4','latest-handshakes']).split();peer_ok=len(rows)==2 and rows[0]==p['public_key'] and 0<=time.time()-int(rows[1])<60
   samples.append({'peer_handshake_fresh':peer_ok,'probe_passed':v.get('tunnel_probe_passed') is True,'proton_reachable':v.get('proton_reachable') is True})
   if peer_ok and v.get('tunnel_probe_passed') is True and v.get('proton_reachable') is True:healthy=True;break
  if not healthy:raise RuntimeError('Tunnel validation failed')
  stage='verify_other_tunnels'
  if any(runtime_invariants(run(['/usr/bin/wg','showconf',i]))!=runtime_invariants(v) for i,v in others.items()):raise RuntimeError('Other tunnel configuration changed')
  atomic(d/'state','committed');return {'state':'activated','transaction':d.name,'protected_configuration_unchanged':True,'tunnel_probe_passed':True}
 except Exception:
  rollback(d);return {'state':'rolled_back','transaction':d.name,'failure_stage':stage,'checks':samples,'message':'Activation checks failed at '+stage+'; previous wg4 profile restored.'}

def main():
 os.umask(0o077);ROOT.mkdir(mode=0o700,exist_ok=True)
 if len(sys.argv)==3 and sys.argv[1]=='--watch' and re.fullmatch('[0-9a-f]{32}',sys.argv[2]):watch(ROOT/sys.argv[2]);return
 if len(sys.argv)==2 and sys.argv[1]=='--recover':
  with (ROOT/'lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   for d in ROOT.iterdir():
    if d.is_dir() and (d/'state').exists() and (d/'state').read_text()=='pending':rollback(d)
  return
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  raw=sys.stdin.read(12001)
  if len(raw)>12000:raise ValueError('Request too large')
  v=json.loads(raw);root=ET.parse('/conf/config.xml').getroot();p=validate(v,root)
  print(json.dumps({'state':'ready','same_tunnel_address':True,'scope':'wg4 only'} if v['action']=='preflight' else activate(p,root)))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'state':'failed','message':'Guarded activation refused or recovery required.'}));sys.exit(1)
