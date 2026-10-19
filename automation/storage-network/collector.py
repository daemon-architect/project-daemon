#!/usr/bin/python3
import pathlib,json,subprocess,shlex,time,fcntl
BASE=pathlib.Path('/opt/daemon/state/phoenix')
def main():
 cfg=json.loads(pathlib.Path('/etc/daemon/arrakis-network.json').read_text())
 code=pathlib.Path('/usr/local/lib/daemon/arrakis-network-observe.py').read_text()+'\nprint(json.dumps(collect('+repr(cfg['storage_consumer'])+')))'
 out={'available':False,'observed_at':time.time(),'reason':'Arrakis network observation unavailable'}
 try:
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','root@'+cfg['address'],'python3 -c '+shlex.quote(code)],capture_output=True,text=True,timeout=30)
  assert p.returncode==0;out=json.loads(p.stdout)
 except Exception:pass
 out['switch_mapping']=cfg['switch_mapping'];out['switch_mapping_verified_at']=cfg['switch_mapping_verified_at']
 out['switch_mapping_scope']='Dated RelayX forwarding-table match and link monitor; switch state is not polled by this NAS collector.'
 lock=pathlib.Path('/var/lib/daemon/internet-updates/publication.lock');lock.parent.mkdir(parents=True,exist_ok=True)
 with lock.open('a') as f:
  fcntl.flock(f,fcntl.LOCK_EX)
  p=BASE/'security-improvements-current.json';d=json.loads(p.read_text());d['arrakis_network']=out
  t=p.with_suffix('.arrakis-network');t.write_text(json.dumps(d,indent=2));t.chmod(0o644);t.replace(p)
 p=BASE/'arrakis-network-current.json';t=p.with_suffix('.tmp');t.write_text(json.dumps(out,indent=2));t.chmod(0o644);t.replace(p)
 print(json.dumps({'available':out['available'],'interface_count':len(out.get('interfaces',[]))}))
if __name__=='__main__':main()
