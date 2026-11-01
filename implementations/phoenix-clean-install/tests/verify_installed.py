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
 password_path=pathlib.Path(PASSWORD_FILE);st=password_path.lstat();assert not password_path.is_symlink() and password_path.is_file() and st.st_uid==0 and not st.st_mode&0o077 and st.st_size<=4096;password=password_path.read_text().rstrip('\n')
 code,body,headers=request('/api/v1/login',{'username':'admin','password':password});del password;check('Installed protected password login succeeds',code==200 and json.loads(body).get('authenticated') is True);cookie=headers.get('Set-Cookie','');check('Session cookie security flags','Secure' in cookie and 'HttpOnly' in cookie and 'SameSite=Strict' in cookie)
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
 hashes={str(p.relative_to('/opt/daemon')):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/opt/daemon/phoenix/api').glob('*.py')};release={'observed_at':time.time(),'checks':checks,'passed':all(x['passed'] for x in checks),'routes':routes,'source_hashes':hashes,'scope':'Fresh Debian 13 VM, no NICs; installed source/UI, generated protected session material, configured-password login, trusted local test TLS, unavailable-provider behavior and denied operations. Production providers, brokers and whole-environment reconstruction remain separate.'}
 return release
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--password-file',required=True);parser.add_argument('--base-url',default='https://localhost:9400');args=parser.parse_args();PASSWORD_FILE=args.password_file;BASE=args.base_url;assert BASE.startswith('https://');print(json.dumps(main()))
