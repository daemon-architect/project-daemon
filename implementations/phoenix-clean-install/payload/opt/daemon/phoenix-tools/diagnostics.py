"""Bounded, credential-free diagnostics of registered service endpoints only."""
import socket,ssl,json,sys,subprocess,ipaddress,http.client,time,re
from urllib.parse import urlsplit
from pathlib import Path

def service_catalog(raw,networks):
 out=[]
 for s in raw.get('services',[]):
  try:
   ip=ipaddress.ip_address(s['address']);port=int(s['port'])
   if not 1<=port<=65535:continue
   n=next((n for n in networks if ip in ipaddress.ip_network(n['cidr'])),None)
   if not n or not n['enabled'] or s.get('hold'):continue
   url=urlsplit(s.get('url') or '')
   if url.username or url.password:continue
   scheme=url.scheme if url.scheme in ('http','https') else 'tcp'
   hostname=url.hostname or str(ip)
   if not re.fullmatch(r'[A-Za-z0-9.-]{1,253}',hostname):continue
   if scheme!='tcp' and (url.port or (443 if scheme=='https' else 80))!=port:continue
   out.append({'id':str(s['id'])[:100],'name':str(s.get('name') or s['id'])[:100],'address':str(ip),'port':port,'hostname':hostname,'scheme':scheme,'network':n['id'],'enabled':True})
  except (ValueError,TypeError,KeyError):continue
 return out

def diagnose(s):
 steps=[];sock=None
 def add(check,status,summary,**kw):steps.append({'check':check,'status':status,'summary':summary,**kw})
 try:
  try:ipaddress.ip_address(s['hostname']);add('DNS','not_applicable','This service uses an IP address, not a DNS name.')
  except ValueError:
   try:
    answers={r[4][0] for r in socket.getaddrinfo(s['hostname'],s['port'],type=socket.SOCK_STREAM)}
    add('DNS','pass' if s['address'] in answers else 'fail','DNS includes the registered endpoint.' if s['address'] in answers else 'DNS does not include the registered endpoint.',answer_count=len(answers))
   except OSError:add('DNS','fail','Name resolution failed from the controller.')
  try:
   r=subprocess.run(['/usr/sbin/ip','-j','route','get',s['address']],capture_output=True,text=True,timeout=3)
   rows=json.loads(r.stdout) if r.returncode==0 else []
   usable=bool(rows and rows[0].get('type') not in ('unreachable','blackhole','prohibit'))
   add('Route','pass' if usable else 'fail','A local route exists; this does not verify downstream firewall policy.' if usable else 'No usable local route was found.')
  except (OSError,ValueError,subprocess.TimeoutExpired):add('Route','unknown','Local route inspection is unavailable.')
  started=time.monotonic()
  try:sock=socket.create_connection((s['address'],s['port']),timeout=4);add('TCP','pass','The registered listener accepted a TCP connection.',latency_ms=round((time.monotonic()-started)*1000,1))
  except ConnectionRefusedError:add('TCP','fail','Connection refused. A listener or an explicit reject policy may be responsible.');return finish(s,steps)
  except OSError:add('TCP','fail','TCP connection failed or timed out. Routing, filtering, host or listener availability requires further evidence.');return finish(s,steps)
  if s['scheme']=='https':
   try:
    context=ssl.create_default_context();ca=Path('/opt/daemon/phoenix-tools/root-ca.crt')
    if ca.exists():context.load_verify_locations(cafile=str(ca))
    sock=context.wrap_socket(sock,server_hostname=s['hostname']);cert=sock.getpeercert()
    remaining=(ssl.cert_time_to_seconds(cert['notAfter'])-time.time())/86400 if 'notAfter' in cert else None
    add('TLS','warning' if remaining is not None and remaining<30 else 'pass','Certificate chain and hostname verified.',protocol=sock.version(),expires_in_days=round(remaining,1) if remaining is not None else None)
   except ssl.SSLCertVerificationError:add('TLS','fail','Certificate verification failed: chain, hostname, validity or local trust requires review. Verification was not bypassed.');return finish(s,steps)
   except OSError:add('TLS','fail','TLS negotiation failed.');return finish(s,steps)
  else:add('TLS','not_applicable','This catalog entry does not use HTTPS.')
  if s['scheme'] in ('http','https'):
   try:
    # No credentials, redirects, response bodies or query parameters are collected.
    sock.sendall(('HEAD / HTTP/1.1\r\nHost: '+s['hostname']+':'+str(s['port'])+'\r\nUser-Agent: Phoenix-Diagnostics/1\r\nConnection: close\r\n\r\n').encode('ascii'))
    response=http.client.HTTPResponse(sock);response.begin();code=response.status
    summary='HTTP endpoint responded.'
    if code in (401,403):summary='HTTP endpoint responded and requires authorization; authentication was not tested.'
    elif 300<=code<400:summary='HTTP endpoint redirects; the redirect was not followed.'
    elif code in (405,501):summary='HTTP endpoint responded but HEAD is unsupported or unimplemented. Application health remains unverified.'
    elif code>=500:summary='The server returned an application or upstream error.'
    elif code>=400:summary='HTTP endpoint responded with a client error at its root path.'
    add('HTTP','unknown' if code in (405,501) else 'fail' if code>=500 else 'warning' if code>=400 and code not in (401,403) else 'pass',summary,code=code)
   except (OSError,http.client.HTTPException):add('HTTP','fail','No valid HTTP response completed within the timeout.')
  else:add('HTTP','not_applicable','This is a TCP service, not a registered HTTP endpoint.')
  return finish(s,steps)
 finally:
  if sock is not None:sock.close()

def finish(s,steps):
 for check in ['DNS','Route','TCP','TLS','HTTP']:
  if not any(x['check']==check for x in steps):steps.append({'check':check,'status':'not_run','summary':'An earlier connection check prevented this test.'})
 failures=[x['check'] for x in steps if x['status']=='fail']
 uncertain=any(x['status'] in ('warning','unknown','not_run') for x in steps)
 return {'diagnostic':True,'service_name':s['name'],'steps':steps,'conclusion':'Review: '+', '.join(failures) if failures else 'Review warnings or incomplete checks.' if uncertain else 'No failure observed in the completed checks.','interpretation':'Controller perspective only. Connections are pinned to the registered address even when DNS differs. HTTP tests the root path without authentication; it does not prove an application workflow or browser path works.'}

if __name__=='__main__':
 from core import catalog
 c=catalog();s=next(s for s in c.get('services',[]) if s['id']==sys.argv[1])
 if not c['fresh'] or s!=json.loads(sys.argv[3]):raise SystemExit(2)
 Path(sys.argv[2]).write_text(json.dumps(diagnose(s)))
