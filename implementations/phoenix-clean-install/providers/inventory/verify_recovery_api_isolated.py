#!/usr/bin/python3
"""Actual expiry contract test on an owned NIC-free read-only candidate only."""
import argparse,hashlib,http.cookiejar,json,os,pathlib,ssl,stat,tempfile,time,urllib.request

def main():
 p=argparse.ArgumentParser();p.add_argument('--password-file',type=pathlib.Path,required=True);a=p.parse_args();assert os.geteuid()==0;assert sorted(p.name for p in pathlib.Path('/sys/class/net').iterdir())==['lo'];assert pathlib.Path('/root/source-git-commit').is_file();assert 'PHOENIX_DEPLOYMENT_MODE=read_only' in pathlib.Path('/opt/daemon/phoenix/phoenix-api.env').read_text().splitlines()
 st=a.password_file.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o077 and 0<st.st_size<=1024
 context=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt');opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()));base='https://localhost:9400';headers={'Content-Type':'application/json','Origin':base,'X-Phoenix-Operation':'1'};request=urllib.request.Request(base+'/api/v1/login',data=json.dumps({'username':'admin','password':a.password_file.read_text()}).encode(),headers=headers)
 with opener.open(request,timeout=8) as r:assert r.status==200
 target=pathlib.Path('/var/lib/phoenix-inventory/restore-assurance.json');link=pathlib.Path('/opt/daemon/state/phoenix/restore-assurance-current.json');assert link.is_symlink() and link.resolve()==target;old=target.read_bytes();metadata=target.stat();checks=[]
 def write(raw):
  fd,name=tempfile.mkstemp(prefix='.expiry-test-',dir=target.parent)
  try:
   os.fchmod(fd,metadata.st_mode&0o777);os.fchown(fd,metadata.st_uid,metadata.st_gid)
   with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
   os.replace(name,target)
  finally:
   if os.path.exists(name):os.unlink(name)
 try:
  for age,expected,label in [(181,True,'Recovery evidence expires at the actual three-minute API bound'),(60,False,'Current producer-time evidence remains current')]:
   write(json.dumps({'available':True,'observed_at':time.time()-age,'state':'healthy','profiles':[]}).encode())
   with opener.open(base+'/api/v1/restore-assurance',timeout=8) as r:value=json.load(r)
   checks.append({'name':label,'passed':value.get('stale') is expected})
 finally:write(old)
 checks.append({'name':'Test telemetry restored exactly with original protections','passed':target.read_bytes()==old and target.stat().st_uid==metadata.st_uid and target.stat().st_gid==metadata.st_gid and target.stat().st_mode==metadata.st_mode})
 print(json.dumps({'observed_at':time.time(),'passed':all(x['passed'] for x in checks),'checks':checks,'scope':'Actual installed candidate HTTPS/API expiry contract using temporary fixture telemetry only. No NIC, production provider, operation or restore-readiness result. Original unavailable telemetry restored exactly.'}));assert all(x['passed'] for x in checks)
if __name__=='__main__':main()
