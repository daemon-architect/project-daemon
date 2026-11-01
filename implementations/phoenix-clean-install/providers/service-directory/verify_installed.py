#!/usr/bin/python3
"""Verify an actual fresh unconfigured service directory without endpoint probes."""
import hashlib,json,pathlib,pwd,subprocess,time
B=pathlib.Path(__file__).resolve().parent

def main():
 checks=[]
 def check(name,result):checks.append({'name':name,'passed':bool(result)})
 def out(*args):return subprocess.check_output(args,text=True,stderr=subprocess.PIPE).strip()
 row=json.loads((B/'SOURCE-PROVENANCE.json').read_text())['files'][0];path=pathlib.Path(row['destination']);check('Installed source matches exact reviewed Git',hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'] and path.stat().st_uid==0 and not path.stat().st_mode&0o022)
 user=pwd.getpwnam('phoenix-directory');check('Dedicated non-login identity',user.pw_uid>0 and user.pw_shell.endswith('nologin'))
 p=dict(x.split('=',1) for x in out('systemctl','show','daemon-service-directory.service','-p','User','-p','Group','-p','CapabilityBoundingSet','-p','NoNewPrivileges','-p','ReadWritePaths').splitlines());check('Native unprivileged policy without capabilities',p['User']=='phoenix-directory' and p['Group']=='phoenix-web' and p['NoNewPrivileges']=='yes' and not p['CapabilityBoundingSet']);check('Only owned output directory is writable',p['ReadWritePaths']=='/var/lib/phoenix-directory')
 check('Native calendar timer enabled and active',out('systemctl','is-enabled','daemon-service-directory.timer')=='enabled' and out('systemctl','is-active','daemon-service-directory.timer')=='active')
 check('No production catalog or egress peer configured',not pathlib.Path('/etc/daemon/phoenix/services-catalog.json').exists() and pathlib.Path('/etc/systemd/system/daemon-service-directory.service.d/90-configured-peers.conf').read_text()=='[Service]\nIPAddressAllow=\nIPAddressDeny=\nIPAddressDeny=any\n')
 p=pathlib.Path('/opt/daemon/state/phoenix/services-current.json');r=out('runuser','-u','phoenix-web','--','python3','-B','-c',"import json,pathlib;d=json.loads(pathlib.Path('/opt/daemon/state/phoenix/services-current.json').read_text());print(json.dumps({'available':d['available'],'services':len(d['services']),'has_observation':bool(d.get('observed_at'))}))");d=json.loads(r);check('Actual web reader sees unavailable data with preserved path',p.is_symlink() and p.resolve()==pathlib.Path('/var/lib/phoenix-directory/current.json') and d=={'available':False,'services':0,'has_observation':False})
 check('Unit condition prevents unconfigured probes',out('systemctl','show','daemon-service-directory.service','-p','ConditionResult','--value')=='no')
 print(json.dumps({'observed_at':time.time(),'passed':all(x['passed'] for x in checks),'checks':checks,'scope':'Fresh unconfigured source, identity, unit, timer and consumer boundaries. No endpoint discovery, application session or production probe.'}));raise SystemExit(0 if all(x['passed'] for x in checks) else 1)
if __name__=='__main__':main()
