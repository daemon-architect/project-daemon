#!/usr/local/bin/python3
"""Bounded exact-host DNS cache for approved Wi-Fi HTTPS ISP exceptions. No secrets emitted."""
import fcntl,ipaddress,json,os,subprocess,time
from pathlib import Path
import dns.resolver
ROOT=Path('/var/db/daemon-wifi-website-exceptions');TABLE='WIFI_WEBSITE_EXCEPTIONS';HOSTS=('<APPROVED_WEBSITE_HOST_1>', '<APPROVED_WEBSITE_HOST_2>', '<APPROVED_WEBSITE_HOST_3>', '<APPROVED_WEBSITE_HOST_4>', '<APPROVED_WEBSITE_HOST_5>', '<APPROVED_WEBSITE_HOST_6>');TTL=3600;CAP=256

def candidates(old, observed, now):
 result={}
 for addr,seen in {**old,**{a:now for a in observed}}.items():
  try:
   ip=ipaddress.ip_address(addr)
   if ip.version==4 and ip.is_global and isinstance(seen,(int,float)) and 0<=now-seen<TTL:result[str(ip)]=seen
  except ValueError:continue
 if len(result)>CAP:raise ValueError('DNS address cap exceeded')
 return result

def main():
 os.umask(0o077);ROOT.mkdir(mode=0o700,exist_ok=True)
 with (ROOT/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  now=time.time();cache=ROOT/'cache.json';old=json.loads(cache.read_text()) if cache.exists() else {};seen=set();errors=0
  resolver=dns.resolver.Resolver();resolver.lifetime=3;resolver.timeout=2
  for _ in range(4):
   for name in HOSTS:
    try:seen.update(str(x) for x in resolver.resolve(name,'A'))
    except dns.exception.DNSException:errors+=1
  result=candidates(old,seen,now)
  content='\n'.join(sorted(result))+'\n' if result else ''
  q=ROOT/'addresses';q.write_text(content)
  p=subprocess.run(['/sbin/pfctl','-t',TABLE,'-T','replace','-f',str(q)],capture_output=True,timeout=10)
  if p.returncode:raise RuntimeError('Alias replacement failed')
  dest=Path('/var/db/aliastables')/(TABLE+'.txt');dest.write_text(content)
  temp=cache.with_suffix('.pending');temp.write_text(json.dumps(result));temp.replace(cache)
  status={'observed_at':now,'address_count':len(result),'dns_errors':errors,'fresh_dns':bool(seen),'scope':'Wi-Fi IPv4 HTTPS only','cache_seconds':TTL}
  (ROOT/'status.json').write_text(json.dumps(status));print(json.dumps(status))
if __name__=='__main__':main()
