#!/usr/bin/python3
"""Execute the real configured observer on a NIC-free candidate, expecting no reachability."""
import hashlib,json,pathlib,pwd,shutil,subprocess,time
B=pathlib.Path(__file__).resolve().parent

def main():
 rows=[]
 def check(name,ok):rows.append({'name':name,'passed':bool(ok)})
 interfaces=[p.name for p in pathlib.Path('/sys/class/net').iterdir()];assert interfaces==['lo'],'Only a NIC-free candidate may run this acceptance'
 catalog=pathlib.Path('/etc/daemon/phoenix/services-catalog.json');assert not catalog.exists();assert pathlib.Path('/root/source-git-commit').exists();source=B/'catalog.example.json';target=pathlib.Path('/root/service-catalog-acceptance.json');assert not target.exists();shutil.copyfile(source,target);target.chmod(0o600);output=pathlib.Path('/var/lib/phoenix-directory/current.json');before=output.stat().st_ino;started=time.time()
 try:
  result=subprocess.run(['python3',str(B/'activate.py'),'--catalog',str(target),'--resolver','192.168.80.1'],capture_output=True,text=True,check=True,timeout=80);activation=json.loads(result.stdout)
 finally:target.unlink(missing_ok=True)
 data=json.loads(output.read_text());expected=json.loads(source.read_text());identity=pwd.getpwnam('phoenix-directory');counts={}
 for row in data['services']:counts[row['status']]=counts.get(row['status'],0)+1
 check('Public activation uses exact staged service and current catalog',activation['activated'] and len(data['services'])==len(expected['services']))
 check('Actual observer wrote a new post-activation observation',data['observed_at']>=started and output.stat().st_ino!=before)
 check('Dedicated native identity owns the atomically written output',output.stat().st_uid==identity.pw_uid and output.stat().st_mode&0o777==0o640)
 check('No configured endpoint is falsely reported reachable',all(row.get('reachable') is not True for row in data['services']))
 check('Absent inventory does not label guests running',not data['inventory_current'] and not any(row.get('host_state')=='running' for row in data['services']))
 check('Sandbox and held entries remain explicitly scoped',counts.get('isolated',0)>0 and counts.get('held',0)>0)
 check('Actual web identity can read the resulting snapshot',subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(output)],capture_output=True).returncode==0)
 props=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show','daemon-service-directory.service','-p','Result','-p','ExecMainStatus','-p','User'],text=True).splitlines());check('Native configured process completed successfully without root',props=={'Result':'success','ExecMainStatus':'0','User':'phoenix-directory'})
 print(json.dumps({'observed_at':time.time(),'passed':all(x['passed'] for x in rows),'checks':rows,'state_counts':counts,'service_count':len(data['services']),'network_interfaces':0,'scope':'Real configured service code and public site-example catalog on an isolated NIC-free candidate. Negative connectivity, not production application or DNS acceptance.'}));assert all(x['passed'] for x in rows)
if __name__=='__main__':main()
