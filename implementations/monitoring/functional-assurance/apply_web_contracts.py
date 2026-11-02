#!/usr/bin/python3
"""Reconcile six suite web contracts and their canonical Plex DNS-monitor identity."""
import argparse,copy,hashlib,json,os,pathlib,shutil,stat,tempfile,time,urllib.parse
IDS={'web-plex','web-requests','web-prowlarr','web-radarr','web-sonarr','web-sabnzbd'}
def reconcile(old,contracts):
 if not isinstance(old,dict) or not isinstance(old.get('https'),list):raise ValueError('Existing functional configuration required')
 if not isinstance(contracts,list) or len(contracts)!=6 or {x.get('id') for x in contracts}!=IDS:raise ValueError('Exact six web contracts required')
 result=copy.deepcopy(old);ids=[x.get('id') for x in old['https']]
 if len(ids)!=len(set(ids)):raise ValueError('Existing duplicate contract')
 preserved=[x for x in old['https'] if x.get('id') not in IDS];result['https']=preserved+copy.deepcopy(contracts)
 assert {k:v for k,v in result.items() if k!='https'}=={k:v for k,v in old.items() if k!='https'}
 return result


def canonical_dns(value):
 result=copy.deepcopy(value);rows=result.get('dns');web=[x for x in result['https'] if x['id']=='web-plex']
 if not isinstance(rows,list) or len(web)!=1:raise ValueError('Explicit DNS scope and Plex web contract required')
 url=urllib.parse.urlsplit(web[0]['url']);host=url.hostname
 if url.scheme!='https' or not host or url.username or url.password or url.query or url.fragment:raise ValueError('Invalid Plex web identity')
 names=[x['hostname'].lower() for x in rows]
 if host.lower() in names:return result
 base=[x for x in rows if x.get('id')=='plex']
 if len(base)!=1 or not isinstance(base[0].get('expected_ipv4'),list) or not base[0]['expected_ipv4'] or any(x.get('id')=='plex-web' for x in rows):raise ValueError('Known Plex DNS baseline required; no alias overwrite')
 rows.append({'id':'plex-web','name':'Plex HTTPS identity','hostname':host,'expected_ipv4':copy.deepcopy(base[0]['expected_ipv4'])})
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contracts',type=pathlib.Path,required=True);p.add_argument('--expected-current-sha256',required=True);a=p.parse_args();target=pathlib.Path('/etc/daemon/functional-assurance.json')
 if os.geteuid()!=0:raise PermissionError('Root required')
 st=target.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError('Unsafe configuration')
 raw=target.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=a.expected_current_sha256:raise ValueError('Concurrent configuration change; no write')
 old=json.loads(raw);new=canonical_dns(reconcile(old,json.loads(a.contracts.read_text())))
 if new==old:print(json.dumps({'changed':False,'web_contracts':6}));return
 checkpoint=pathlib.Path('/var/backups/daemon')/('functional-web-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700);shutil.copy2(target,checkpoint/'functional-assurance.json');os.chmod(checkpoint/'functional-assurance.json',0o600)
 fd,name=tempfile.mkstemp(prefix='.functional-web-',dir=target.parent)
 try:
  os.fchmod(fd,st.st_mode&0o777);os.fchown(fd,st.st_uid,st.st_gid)
  with os.fdopen(fd,'w') as f:json.dump(new,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  if target.read_bytes()!=raw:raise ValueError('Concurrent configuration change; no write')
  os.replace(name,target)
 finally:
  if os.path.exists(name):os.unlink(name)
 print(json.dumps({'changed':True,'web_contracts':6,'checkpoint':checkpoint.name,'configuration_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
if __name__=='__main__':main()
