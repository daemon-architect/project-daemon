"""Authenticated, manually requested, passive public-IP enrichment only."""
import pathlib,json,ipaddress,time,urllib.request,urllib.parse,urllib.error,threading,os,re
SECRET=pathlib.Path('/opt/daemon/secrets/shodan/api-key');CACHE=pathlib.Path('/opt/daemon/state/phoenix/shodan-cache');CERBERUS=pathlib.Path('/opt/daemon/state/phoenix/cerberus-current.json');LOCK=threading.Lock();ATTEMPTS=[]
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args):return None
def observed_wan():
 try:
  d=json.loads(CERBERUS.read_text());value=(d.get('wan_counters') or {}).get('public_address');address=ipaddress.ip_address(value)
  if not address.is_global or address.is_multicast or address.is_reserved:raise ValueError
  return str(address),d.get('observed_at')
 except (OSError,ValueError,TypeError,AttributeError):return None,None
def status():
 ip,observed=observed_wan()
 return {'available':True,'configured':SECRET.is_file(),'observed_at':time.time(),'mode':'Manual passive public-IP lookups','cache_seconds':86400,'active_scanning':False,'public_ip':ip,'public_ip_observed_at':observed,'public_ip_source':'Cerberus WAN interface' if ip else None}
def text(v,n=300):return str(v or '')[:n]
def normalize(d,ip):
 services=[]
 for x in d.get('data',[])[:100]:
  vulns=x.get('vulns') or {};ids=list(vulns) if isinstance(vulns,(dict,list)) else []
  services.append({'port':x.get('port'),'transport':text(x.get('transport'),12),'product':text(x.get('product')),'version':text(x.get('version'),80),'observed_at':text(x.get('timestamp'),60),'http_title':text((x.get('http') or {}).get('title')),'vulnerabilities':[text(i,80) for i in ids[:100]]})
 return {'available':True,'found':True,'ip':ip,'fetched_at':time.time(),'last_update':text(d.get('last_update'),60),'organization':text(d.get('org')),'isp':text(d.get('isp')),'asn':text(d.get('asn'),40),'country':text(d.get('country_name')),'hostnames':[text(x) for x in (d.get('hostnames') or [])[:20]],'ports':[x for x in (d.get('ports') or [])[:200] if isinstance(x,int) and 0<x<65536],'services':services,'vulnerabilities':[text(x,80) for x in list(d.get('vulns') or [])[:100]]}
def lookup(value):
 try:a=ipaddress.ip_address(value)
 except ValueError:raise ValueError('Enter a valid public IP address.') from None
 if not a.is_global or a.is_multicast or a.is_reserved:raise ValueError('Only public unicast IP addresses are sent to Shodan.')
 ip=str(a)
 if not SECRET.is_file():return {'available':False,'ip':ip,'error':'Configure the API key from the daemon-ops terminal first.'}
 filename=ip.replace(':','_')+'.json';p=CACHE/filename
 with LOCK:
  try:
   d=json.loads(p.read_text())
   if 0<=time.time()-d['fetched_at']<86400:return {**d,'cached':True}
  except (OSError,ValueError,KeyError):pass
  now=time.time();ATTEMPTS[:]=[t for t in ATTEMPTS if now-t<60]
  if len(ATTEMPTS)>=5:return {'available':False,'ip':ip,'error':'Lookup limit reached; wait one minute.'}
  ATTEMPTS.append(now)
  key=SECRET.read_text().strip();url='https://api.shodan.io/shodan/host/'+urllib.parse.quote(ip,safe='')+'?'+urllib.parse.urlencode({'key':key,'history':'false'})
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Phoenix-Shodan/1'})
   with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=12) as response:
    raw=response.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError('Response too large')
    data=json.loads(raw)
   if data.get('error'):raise ValueError('Provider error')
   d=normalize(data,ip)
  except urllib.error.HTTPError as e:
   if e.code==404:d={'available':True,'found':False,'ip':ip,'fetched_at':time.time(),'services':[],'ports':[]}
   else:return {'available':False,'ip':ip,'error':{401:'API key rejected.',403:'This key cannot access this lookup.',429:'Shodan rate limit reached.'}.get(e.code,'Shodan lookup failed.')}
  except Exception:return {'available':False,'ip':ip,'error':'Shodan could not be reached or returned an invalid response.'}
  finally:key=None
  CACHE.mkdir(mode=0o700,exist_ok=True);t=p.with_suffix('.tmp');t.write_text(json.dumps(d));t.chmod(0o600);os.replace(t,p)
  for old in sorted(CACHE.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[100:]:old.unlink()
  return {**d,'cached':False}
