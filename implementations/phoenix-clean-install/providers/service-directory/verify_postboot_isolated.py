#!/usr/bin/python3
"""Read-only acceptance after graceful boot; only a NIC-free test guest is allowed."""
import pathlib,json,subprocess,time,pwd
B=pathlib.Path(__file__).resolve().parent;assert sorted(x.name for x in pathlib.Path('/sys/class/net').iterdir())==['lo'];boot_at=time.time()-float(pathlib.Path('/proc/uptime').read_text().split()[0]);end=time.monotonic()+135;p=pathlib.Path('/var/lib/phoenix-directory/current.json')
while True:
 d=json.loads(p.read_text())
 if d.get('observed_at',0)>boot_at:break
 if time.monotonic()>=end:raise AssertionError('Native directory has not produced postboot evidence')
 time.sleep(2)
checks=[]
def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
catalog=json.loads(pathlib.Path('/etc/daemon/phoenix/services-catalog.json').read_text());expected=json.loads((B/'catalog.example.json').read_text());counts={}
for row in d['services']:counts[row['status']]=counts.get(row['status'],0)+1
check('Configured catalog still equals reviewed Git',catalog==expected)
check('Native directory produced fresh postboot evidence',d['observed_at']>boot_at and 0<=time.time()-d['observed_at']<180)
check('Dedicated identity owns protected output',p.stat().st_uid==pwd.getpwnam('phoenix-directory').pw_uid and p.stat().st_mode&0o777==0o640)
check('No endpoint falsely reachable after boot',all(x.get('reachable') is not True for x in d['services']))
check('No observed guest state fabricated',not d['inventory_current'] and not any(x.get('host_state')=='running' for x in d['services']))
check('Held and isolated entries preserved',counts.get('held',0)>0 and counts.get('isolated',0)>0)
check('Web account can read real output',subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(p)],capture_output=True).returncode==0)
props=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show','daemon-service-directory.service','-p','Result','-p','ExecMainStatus','-p','User'],text=True).splitlines());check('Native postboot unit completes without root',props=={'Result':'success','ExecMainStatus':'0','User':'phoenix-directory'})
print(json.dumps({'observed_at':time.time(),'passed':all(x['passed'] for x in checks),'checks':checks,'state_counts':counts,'service_count':len(d['services']),'source_commit':pathlib.Path('/root/source-git-commit').read_text().strip(),'scope':'Actual configured native observer after candidate boot; no manual collection or reactivation. NIC-free negative connectivity acceptance.'}))
