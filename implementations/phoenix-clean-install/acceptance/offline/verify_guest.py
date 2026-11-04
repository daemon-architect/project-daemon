"""Run only inside the owned clean guest. Never returns credentials or API bodies."""
import base64,hashlib,http.cookiejar,json,pathlib,ssl,subprocess,time,urllib.request,urllib.error
BASE='https://localhost:9400'
def main():
 context=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt');jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),urllib.request.HTTPCookieProcessor(jar))
 def request(path,body=None):
  headers={'X-Phoenix-Operation':'1','Origin':BASE}
  if body is not None:headers['Content-Type']='application/json'
  req=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
  try:
   with opener.open(req,timeout=12) as r:return r.status,r.read(4*1024*1024),dict(r.headers)
  except urllib.error.HTTPError as error:return error.code,error.read(65536),dict(error.headers)
 checks=[]
 def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
 code,body,headers=request('/api/v1/session');value=json.loads(body);check('Trusted TLS and anonymous session contract',code==200 and value.get('authenticated') is False and value.get('actions_enabled') is False)
 code,body,headers=request('/api/v1/inventory');check('Anonymous protected read denied',code==401)
 source=pathlib.Path('/var/lib/cloud/instance/user-data.txt').read_text();cloud=json.loads(source.split('\n',1)[1]);encoded=next(x['content'] for x in cloud['write_files'] if x['path']=='/root/phoenix-password');password=base64.b64decode(encoded).decode()
 code,body,headers=request('/api/v1/login',{'username':'admin','password':password});del password,encoded,cloud,source;check('Installed protected password login succeeds',code==200 and json.loads(body).get('authenticated') is True);cookie=headers.get('Set-Cookie','');check('Session cookie security flags','Secure' in cookie and 'HttpOnly' in cookie and 'SameSite=Strict' in cookie)
 routes=[]
 for path in ['/','/next/command.js','/next/command.css','/next/api.js','/next/assurance.js','/next/assurance.css','/next/environment.js','/next/environment.css','/next/investigation.js','/api/v1/session','/api/v1/inventory','/api/v1/services','/api/v1/operations','/api/v1/environment','/api/v1/functional-health','/api/v1/restore-assurance','/api/v1/reminders','/api/v1/security/improvements','/api/v1/updates/internet','/api/v1/tools','/api/v1/soc/coverage','/api/v1/media/pipeline']:
  try:
   code,body,headers=request(path);item={'path':path,'http_status':code,'response_bytes':len(body)}
   if path in ['/api/v1/inventory','/api/v1/functional-health','/api/v1/restore-assurance'] and code==200:item['unconfigured_is_unavailable']=json.loads(body).get('available') is False
  except Exception as error:item={'path':path,'http_status':None,'error_type':type(error).__name__}
  routes.append(item)
 check('UI and core evidence routes served',all(x['http_status']==200 for x in routes if x['path'] not in ['/api/v1/updates/internet']))
 check('Missing providers are not reported as available',all(x.get('unconfigured_is_unavailable') is True for x in routes if x['path'] in ['/api/v1/inventory','/api/v1/functional-health','/api/v1/restore-assurance']))
 for path in ['/api/v1/operations','/api/v1/media/staging-action','/api/v1/tools/run']:
  code,body,headers=request(path,{'test':'denial'});check('Read-only mutation denied '+path,code==403)
 for path in ['/console','/terminal','/api/v1/ssh-launcher']:
  code,body,headers=request(path);check('Operational session denied '+path,code==403)
 properties=subprocess.check_output(['systemctl','show','phoenix-api.service','--property=User,Group,NoNewPrivileges,ProtectSystem,ProtectHome,CapabilityBoundingSet'],text=True);values=dict(l.split('=',1) for l in properties.splitlines() if '=' in l);check('Unprivileged hardened service identity',values.get('User')=='phoenix-web' and values.get('Group')=='phoenix-web' and values.get('NoNewPrivileges')=='yes' and values.get('ProtectSystem')=='strict' and values.get('ProtectHome')=='yes' and not values.get('CapabilityBoundingSet'))
 hashes={str(p.relative_to('/opt/daemon')):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/opt/daemon/phoenix/api').glob('*.py')};release={'observed_at':time.time(),'checks':checks,'passed':all(x['passed'] for x in checks),'routes':routes,'source_hashes':hashes,'scope':'Fresh Debian 13 VM, no NICs; installed source/UI, generated protected session material, actual default-password login, trusted local test TLS, unavailable-provider behavior and denied operations. Production providers, brokers and whole-environment reconstruction remain separate.'}
 return release



def extended():
    result=main()
    kit=pathlib.Path('/root/rebuild-checkout/implementations/phoenix-clean-install')
    result['source_commit']=pathlib.Path('/root/source-git-commit').read_text().strip()
    result['factory_steps']={p.stem:int(p.read_text()) for p in pathlib.Path('/root/acceptance-results').glob('*.rc')}
    result['expected_missing']=[]
    if result['factory_steps'].get('metrics-service')==127:result['expected_missing'].append('nftables is absent from cached base; metrics service/access dependency was not bypassed')
    profile=json.loads(pathlib.Path('/etc/daemon/coverage-freshness.json').read_text());watch=json.loads(pathlib.Path('/etc/daemon/watchdog-supervision.json').read_text());assert profile['mode']==watch['mode']=='observe'
    refreshed=subprocess.run(['python3','/usr/local/sbin/daemon-coverage-freshness'],capture_output=True,text=True,timeout=120);result['factory_guardian_observe_exit']=refreshed.returncode
    guardian=json.loads(pathlib.Path('/opt/daemon/state/phoenix/coverage-freshness-current.json').read_text());result['factory_guardian']={'contracts':len(guardian['checks']),'state':guardian['state'],'recovery_enabled':guardian['policy']['recovery_enabled'],'queued_refreshes':sum(x.get('action','').startswith('refresh queued') for x in guardian['checks'])}
    result['runtime_source_matches']={}
    for component,key,path in [('automation','observer','/usr/local/sbin/daemon-autonomy-observer'),('freshness','guardian','/usr/local/sbin/daemon-coverage-freshness'),('watchdog','supervisor','/usr/local/lib/daemon/watchdog_supervision.py'),('metrics','exporter','/opt/daemon/scripts/daemon-control-exporter.py')]:
        m=json.loads((kit/'providers'/component/'SOURCE-MANIFEST.json').read_text());result['runtime_source_matches'][component]=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()==m['runtime'][key]['sha256']
    p=subprocess.run(['python3',str(kit/'providers/metrics/accept_native.py'),'--state-dir','/opt/daemon/state'],capture_output=True,text=True,timeout=90)
    result['fresh_os_metrics_native_exit']=p.returncode
    if p.returncode==0:result['fresh_os_metrics_native']=json.loads(p.stdout)
    result['activation_states']={u:subprocess.run(['systemctl','is-enabled',u],capture_output=True,text=True).stdout.strip() for u in ['daemon-autonomy-observer.timer','daemon-coverage-freshness.timer','phoenix-watchdog.timer']}
    observer=json.loads(pathlib.Path('/opt/daemon/state/phoenix/automation-current.json').read_text());result['factory_observer']={k:observer.get(k) for k in ['workflow_issue_count','healthy_observation_seconds','observation_target_seconds','observation_window_met']}
    result['factory_target_count']=len(json.loads(pathlib.Path('/etc/daemon/autonomy-targets.json').read_text()))
    result['whole_environment_accepted']=False
    result['security_agent_enrollment_accepted']=False
    result['fresh_browser_render_accepted']=False
    result['factory_source_install_passed']=all(x==0 for k,x in result['factory_steps'].items() if k!='metrics-service') and all(result['runtime_source_matches'].values())
    result['scope']='Fresh Debian13 NIC-free guest from exact Git archive; real local TLS/default-password session, read-only route/denial contracts and new provider source/config placement/held activation. Missing nftables, production data/receivers/authorities, full browser render and whole-environment acceptance remain separate.'
    return result

if __name__=='__main__':print(json.dumps(extended()))
