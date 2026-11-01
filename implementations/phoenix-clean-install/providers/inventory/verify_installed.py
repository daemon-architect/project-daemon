#!/usr/bin/python3
"""Read-only native checks for an intentionally unconfigured inventory provider."""
import json,pathlib,pwd,subprocess,time

def main():
 checks=[]
 def check(name,value):checks.append({'name':name,'passed':bool(value)})
 def result(*argv):return subprocess.check_output(argv,text=True,stderr=subprocess.PIPE).strip()
 account=pwd.getpwnam('phoenix-inventory');check('Dedicated non-login inventory identity',account.pw_uid>0 and account.pw_shell.endswith('nologin'))
 props=dict(row.split('=',1) for row in result('systemctl','show','phoenix-inventory.service','-p','User','-p','Group','-p','SupplementaryGroups','-p','NoNewPrivileges','-p','CapabilityBoundingSet','-p','ReadWritePaths').splitlines());check('Nonroot process policy without capabilities',props['User']=='phoenix-inventory' and props['Group']=='phoenix-web' and 'phoenix-inventory' in props['SupplementaryGroups'] and props['NoNewPrivileges']=='yes' and not props['CapabilityBoundingSet'])
 check('Only owned output directory is writable',props['ReadWritePaths']=='/var/lib/phoenix-inventory')
 check('Native timer enabled and active',result('systemctl','is-enabled','phoenix-inventory.timer')=='enabled' and result('systemctl','is-active','phoenix-inventory.timer')=='active')
 check('No production identity provisioned',not pathlib.Path('/etc/daemon/phoenix-inventory/transport.json').exists() and not pathlib.Path('/var/lib/phoenix-inventory/private/id_ed25519').exists())
 p=pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json');check('Legacy consumer resolves to dedicated output',p.is_symlink() and p.resolve()==pathlib.Path('/var/lib/phoenix-inventory/current.json'))
 data=result('runuser','-u','phoenix-web','--','python3','-B','-c',"import sys,json;sys.path.insert(0,'/opt/daemon/phoenix/api');import infrastructure_inventory as i;d=i.inventory();print(json.dumps({'status':d['status'],'available':d['available'],'guests':len(d.get('guests',[]))}))");data=json.loads(data);check('Missing provider remains unavailable to actual web reader',data=={'status':'unavailable','available':False,'guests':0})
 check('Condition prevents unconfigured collection',result('systemctl','show','phoenix-inventory.service','-p','ConditionResult','--value')=='no')
 recovery=pathlib.Path('/opt/daemon/state/phoenix/restore-assurance-current.json');target=pathlib.Path('/var/lib/phoenix-inventory/restore-assurance.json')
 check('Recovery consumer resolves to the same dedicated provider',recovery.is_symlink() and recovery.resolve()==target)
 check('Unconfigured recovery state is honest',json.loads(target.read_text()).get('available') is False and not json.loads(target.read_text()).get('profiles'))
 check('Recovery output is service-owned and web-readable',target.stat().st_uid==account.pw_uid and target.stat().st_mode&0o777==0o640 and subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(target)],capture_output=True).returncode==0)
 check('No separate root SSH publisher installed',result('systemctl','show','daemon-restore-assurance-publisher.service','-p','LoadState','--value')=='not-found')
 print(json.dumps({'observed_at':time.time(),'scope':'Fresh unconfigured provider plumbing, not an authenticated production RPC test.','passed':all(c['passed'] for c in checks),'checks':checks}));raise SystemExit(0 if all(c['passed'] for c in checks) else 1)
if __name__=='__main__':main()
