#!/usr/bin/python3
"""Read-only post-boot service probes; publish bounded receipts, never raw stderr or secrets."""
import json,pathlib,subprocess,sys,shlex,socket,time,os,datetime
PROBE='''import json,sys,subprocess,urllib.request
v=json.load(sys.stdin)
r={n:subprocess.run(['systemctl','is-active',n],capture_output=True,text=True,timeout=10).stdout.strip()=='active' for n in v['units']}
out={'services':r,'ok':all(r.values())}
if v.get('plex'):
 try:out['plex_identity_http']=urllib.request.urlopen('http://127.0.0.1:32400/identity',timeout=8).status
 except Exception:out['plex_identity_http']=None
 out['ok']=out['ok'] and out['plex_identity_http']==200
if v.get('docker'):
 p=subprocess.run(['docker','ps','--format','{{.Status}}'],capture_output=True,text=True,timeout=15)
 rows=p.stdout.splitlines();out['running_containers']=len(rows);out['unhealthy_containers']=sum('unhealthy' in x for x in rows);out['ok']=out['ok'] and p.returncode==0 and bool(rows) and not out['unhealthy_containers']
print(json.dumps(out))
'''
def remote(address,code,data=None):
 cmd=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','root@'+address,'python3 -c '+shlex.quote(code)]
 p=subprocess.run(cmd,input=json.dumps(data or {}),capture_output=True,text=True,timeout=45)
 if p.returncode:raise RuntimeError('Probe unavailable')
 return json.loads(p.stdout)
def cycle(cfg):
 host=remote(cfg['forge'],"import pathlib,json;print(pathlib.Path('/var/lib/daemon/environment-restart-20261020/host-status.json').read_text())")
 results={}
 for role,v in cfg['targets'].items():
  try:
   if v.get('tcp'):
    with socket.create_connection((v['address'],v['tcp']),timeout=5):pass
    results[role]={'ok':True,'scope':'TCP listener only; application and ingest not verified'}
   elif role=='phoenix':
    p=subprocess.run(['python3','-c',PROBE],input=json.dumps(v),capture_output=True,text=True,timeout=45);results[role]=json.loads(p.stdout)
   else:results[role]=remote(v['address'],PROBE,v)
  except Exception:results[role]={'ok':False,'error':'Probe unavailable or timed out'}
 good=host.get('state')=='BOOT_INFRASTRUCTURE_PASS' and all(x['ok'] for x in results.values())
 return {'state':'PASS_BOUNDED_SERVICE_ACCEPTANCE' if good else 'WAITING_FOR_SERVICE_READINESS','forge_state':host.get('state'),'checks':results,'scope':'Boot, required service states, Plex identity HTTP, container health and selected TCP listeners. No playback, authenticated UI, restore, or end-to-end detection pipeline test.'}
def publish(out,cfg):
 out['observed_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 p=pathlib.Path(cfg['receipt']);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2));tmp.chmod(0o644);tmp.replace(p)
 p=pathlib.Path(cfg['phoenix_summary'])
 if p.exists():
  st=p.stat();d=json.loads(p.read_text());marker='\n\n## Enterprise restart verification\n'
  checks='\n'.join('- '+k+': '+('ready within stated probe scope' if v.get('ok') else 'not ready; investigation required') for k,v in out.get('checks',{}).items())
  d['document']=d.get('document','').split(marker)[0]+marker+'\nStatus: '+out['state']+'\n\n'+checks+'\n\n'+out.get('scope','')
  d['updated_at']=out['observed_at'];d['status']='Enterprise restart verification: '+out['state']
  tmp=p.with_suffix('.restart.tmp');tmp.write_text(json.dumps(d,indent=2));os.chown(tmp,st.st_uid,st.st_gid);tmp.chmod(st.st_mode&0o777);tmp.replace(p)
def main():
 cfg=json.loads(pathlib.Path(sys.argv[1]).read_text());deadline=time.monotonic()+1500;out={}
 while time.monotonic()<deadline:
  try:out=cycle(cfg)
  except Exception:out={'state':'WAITING_FOR_HOST_RECEIPT','checks':{}}
  publish(out,cfg)
  if out['state']=='PASS_BOUNDED_SERVICE_ACCEPTANCE':return
  time.sleep(30)
 out['state']='SERVICE_ACCEPTANCE_DEADLINE_EXCEEDED';publish(out,cfg);raise SystemExit(1)
if __name__=='__main__':main()
