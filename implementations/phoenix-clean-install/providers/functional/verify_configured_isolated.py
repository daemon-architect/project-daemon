#!/usr/bin/python3
"""Exercise real configured writes only on an owned NIC-free read-only candidate."""
import argparse,grp,hashlib,json,os,pathlib,stat,subprocess,time
import install as kit

FIXTURE=pathlib.Path('/root/functional-isolated-fixture')

def guard():
 assert os.geteuid()==0 and not [p for p in pathlib.Path('/sys/class/net').iterdir() if p.name!='lo'],'NIC-free candidate required'
 assert pathlib.Path('/root/source-git-commit').is_file() and 'PHOENIX_DEPLOYMENT_MODE=read_only' in pathlib.Path('/opt/daemon/phoenix/phoenix-api.env').read_text().splitlines(),'Owned source marker and read-only deployment required'

def activate():
 guard();assert not FIXTURE.exists() and not kit.CONFIG.exists() and not kit.TRANSPORT.exists();FIXTURE.mkdir(mode=0o700);key=FIXTURE/'key';subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C','isolated-functional-test','-f',str(key)],check=True,capture_output=True,timeout=15);public=(FIXTURE/'key.pub').read_text().split();cfg=json.loads((kit.B/'configuration.example.json').read_text());transport=json.loads((kit.B/'transport.example.json').read_text());cfg['root_ca']='/root/test-tls.crt'
 for n,row in enumerate(cfg['dns']):row['expected_ipv4']=['192.168.254.'+str(100+n)]
 addresses=[]
 for n,row in enumerate(transport['targets']):row['address']='192.168.254.'+str(150+n);addresses.append(row['address'])
 transport['identity_file']=str(key);transport['known_hosts_file']=str(FIXTURE/'known_hosts');(FIXTURE/'known_hosts').write_text(''.join(address+' '+public[0]+' '+public[1]+'\n' for address in addresses));(FIXTURE/'known_hosts').chmod(0o644)
 for name,value in [('configuration.json',cfg),('transport.json',transport)]:p=FIXTURE/name;p.write_text(json.dumps(value));p.chmod(0o600)
 at=time.time();q=subprocess.run(['python3','-B',str(kit.B/'activate.py'),'--configuration',str(FIXTURE/'configuration.json'),'--transport',str(FIXTURE/'transport.json'),'--resolver','192.168.254.1'],capture_output=True,text=True,check=True,timeout=200);receipt=json.loads(q.stdout);assert receipt['state']=='attention';(FIXTURE/'activation.json').write_text(json.dumps({'activated_at':at,'result':receipt}));(FIXTURE/'activation.json').chmod(0o600)

def verify(after_boot):
 guard();activation=json.loads((FIXTURE/'activation.json').read_text());value=json.loads(kit.LEGACY.read_text());boot_at=time.time()-float(pathlib.Path('/proc/uptime').read_text().split()[0]);checks=[]
 def check(name,result):checks.append({'name':name,'passed':bool(result)})
 rows=kit.payload();check('Three installed functional sources match this exact Git',all(hashlib.sha256(pathlib.Path(r['destination']).read_bytes()).hexdigest()==r['sha256'] for r in rows));t=json.loads(kit.TRANSPORT.read_text());check('Only isolated fixture identity and pins were configured',t['identity_file']==str(FIXTURE/'key') and t['known_hosts_file']==str(FIXTURE/'known_hosts'))
 check('Actual configured worker reports honest negative observations',value['available'] is True and value['state']=='attention' and len(value['checks'])==len(json.loads(kit.CONFIG.read_text())['dns'])+len(json.loads(kit.CONFIG.read_text())['https'])+2+len(json.loads(kit.CONFIG.read_text())['media_targets']) and all(x['state'] in ['fail','unavailable'] for x in value['checks']) and value['application_transport']=='explicit_pinned_ssh');check('All three unavailable media roles remain visible',{'app-media_ops','app-plex','app-download'}<={x['id'] for x in value['checks']});st=kit.LEGACY.stat();check('Real generated output retains root web-group mode 0640',st.st_uid==0 and st.st_gid==grp.getgrnam('phoenix-web').gr_gid and st.st_mode&0o777==0o640 and subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(kit.LEGACY)],capture_output=True).returncode==0)
 props=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','show',kit.UNIT.name,'-p','Result','-p','ExecMainStatus','-p','Group','-p','ReadWritePaths','-p','CapabilityBoundingSet'],text=True).splitlines());check('Native configured process succeeded within its existing role',props['Result']=='success' and props['ExecMainStatus']=='0' and props['Group']=='phoenix-web' and props['ReadWritePaths']=='/var/lib/phoenix-functional' and not props['CapabilityBoundingSet']);minimum=max(activation['activated_at'],boot_at) if after_boot else activation['activated_at'];check('Real observation follows activation and requested boot boundary',value['observed_at']>minimum and 0<=time.time()-value['observed_at']<360);check('Native schedule and stable protected consumer remain intact',subprocess.check_output(['systemctl','is-enabled',kit.TIMER.name],text=True).strip()=='enabled' and subprocess.check_output(['systemctl','is-active',kit.TIMER.name],text=True).strip()=='active' and kit.LEGACY.is_symlink() and kit.LEGACY.resolve()==kit.STATE/'current.json' and subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(FIXTURE/'key')],capture_output=True).returncode!=0)
 result={'observed_at':time.time(),'passed':all(x['passed'] for x in checks),'checks':checks,'source_git_commit':pathlib.Path('/root/source-git-commit').read_text().strip(),'after_boot':after_boot,'producer_observed_at':value['observed_at'],'scope':'Actual installed configured activation/writes with a generated candidate-only key and unreachable private fixture peers. No NIC, production identity, upstream delivery or positive application-health fixture. After-boot mode does not manually start a service.'};print(json.dumps(result));return result['passed']

def main():
 p=argparse.ArgumentParser();p.add_argument('--activate',action='store_true');p.add_argument('--after-boot',action='store_true');a=p.parse_args();assert not (a.activate and a.after_boot)
 if a.activate:activate()
 raise SystemExit(0 if verify(a.after_boot) else 1)
if __name__=='__main__':main()
