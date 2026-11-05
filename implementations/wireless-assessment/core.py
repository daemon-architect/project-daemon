"""Bounded inventory-backed Nmap jobs. No shell, user-supplied flags, reverse DNS or arbitrary NSE."""
import ipaddress,json,time,datetime,re,xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path('/var/lib/phoenix-tools')
INVENTORY=Path('/opt/daemon/state/phoenix/inventory-current.json')
POLICY=Path('/opt/daemon/phoenix-tools/policy.json')
NSE_SCRIPTS=('smb-vuln-ms17-010','ssl-poodle','ssl-ccs-injection')
PROFILES={
 'tls-vulnerabilities':{'label':'Nuclei · TLS checks · registered HTTPS service','description':'Three signed TLS templates: expiry, obsolete protocols and weak ciphers. One registered HTTPS endpoint; no callbacks or exploits.','flags':[]},
 'artifact-vulnerabilities':{'label':'Trivy · approved artifact vulnerabilities','description':'Assess only the approved image or installed scanner binaries. No container execution or automatic patching.','flags':[]},
 'vulnerabilities':{'label':'Vulnerability checks · NSE · one machine','description':'Three fixed checks: SMB MS17-010, TLS POODLE and CCS injection on TCP 443, 445, 8443 and 9400. No exploitation or credentials. Active probes; incomplete or silent checks are not clearance.','flags':['-sT','-Pn','-sV','--version-light','-p','443,445,8443,9400','--script',','.join(NSE_SCRIPTS),'--script-args','vulns.showall=true','--script-timeout','15s','--max-parallelism','2']},
 'discovery':{'label':'Host discovery','description':'TCP discovery on ports 22, 80 and 443; silence does not prove a host is off.','flags':['-sn','-PS22,80,443']},
 'ports':{'label':'Common TCP ports','description':'Top 100 TCP ports, without scripts or service probes.','flags':['-sT','-Pn','--top-ports','100']},
 'web':{'label':'Web service ports','description':'TCP ports 80, 443, 8000, 8008, 8080, 8081, 8443, 8888 and 9000; no web crawling or exploit probes.','flags':['-sT','-Pn','-p','80,443,8000,8008,8080,8081,8443,8888,9000']},
 'administration':{'label':'Remote administration ports','description':'TCP ports for SSH, Telnet, RPC/SMB, RDP, VNC and WinRM. Open ports are observations, not proof of a vulnerability.','flags':['-sT','-Pn','-p','22,23,135,139,445,3389,5900,5985,5986']},
 'data':{'label':'Database and cache ports','description':'TCP ports for SQL services, Redis, Elasticsearch, Memcached and MongoDB; no authentication attempts.','flags':['-sT','-Pn','-p','1433,1521,3306,5432,6379,9200,11211,27017']},
 'expanded':{'label':'Expanded TCP ports · one machine','description':'Top 1,000 TCP ports on one machine. Rate capped at 25 probes/second; the 180-second deadline may leave incomplete results.','flags':['-sT','-Pn','--top-ports','1000']},
 'services':{'label':'Service identification','description':'One device: top 100 TCP ports and light version probes. Probes can affect fragile services.','flags':['-sT','-Pn','--top-ports','100','-sV','--version-light']}}

def read(p,default=None):
 try:
  if p.stat().st_size>8*1024*1024:return default
  return json.loads(p.read_text())
 except (OSError,ValueError):return default

def epoch(v):
 if isinstance(v,(int,float)):return float(v)
 try:return datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
 except (ValueError,AttributeError):return 0

def catalog(inv=None,policy=None,now=None,services=None):
 if inv is None:
  d=read(Path('/var/lib/phoenix-tools-catalog/current.json'),{})
  if not d:return {'fresh':False,'targets':[],'networks':[],'profiles':PROFILES,'origin':'Phoenix controller','limits':'Sanitized target catalog unavailable.'}
  d['fresh']=d.get('fresh') is True and 0<=time.time()-epoch(d.get('observed_at'))<=600
  from engines import artifacts
  from wireless import current
  w=current()
  for n in d.get('networks',[]):
   if n.get('environment')=='wireless':n['identity_fresh']=w.get('fresh') is True and n.get('cidr')==w.get('cidr')
  for t in d.get('targets',[]):
   if t.get('environment')=='wireless':t['enabled']=t.get('enabled') is True and w.get('fresh') is True
  d['profiles']=PROFILES;d['artifacts']=artifacts();d['maintenance']={'templates':read(Path('/opt/daemon/phoenix-tools/maintenance-current.json'),{}),'artifacts':read(Path('/opt/daemon/phoenix-tools/artifact-refresh.json'),{}),'database':read(Path('/var/lib/phoenix-tools/trivy-cache/db/metadata.json'),{})}
  return d
 policy=read(POLICY,{}) if policy is None else policy
 now=time.time() if now is None else now
 fresh=inv.get('available') is True and 0<=now-epoch(inv.get('observed_at'))<=600
 targets={};networks=[]
 for spec in policy.get('networks',[]):
  net=ipaddress.ip_network(spec['cidr'],strict=True)
  if not net.subnet_of(ipaddress.ip_network('192.168.0.0/16')) or net.prefixlen<24:continue
  networks.append({**spec,'members':[]})
 def add(ident,name,address,source='guest observation'):
  try:ip=ipaddress.ip_address(address)
  except (ValueError,TypeError):return
  for n in networks:
   net=ipaddress.ip_network(n['cidr'])
   if ip not in net or ip in (net.network_address,net.broadcast_address):continue
   key=ident+'@'+str(ip)
   if any(t['address']==str(ip) for t in targets.values()):return
   targets[key]={'id':key,'name':str(name)[:100],'address':str(ip),'network':n['id'],'environment':n['environment'],'enabled':n['enabled'],'address_source':source}
   n['members'].append(key)
 for g in inv.get('guests',[]):
  if g.get('template') or g.get('status')!='running':continue
  for a in g.get('addresses',[]):add('vm-'+str(g.get('vmid')),g.get('name','Guest'),a)
 for z in inv.get('network_topology',{}).get('zones',[]):
  for a in z.get('assets',[]):add('asset-'+str(a.get('id')),a.get('name','Physical system'),a.get('address'),'configured topology')
 guests={str(g.get('vmid')):g for g in inv.get('guests',[])}
 for service in services or []:
  if service.get('hold'):continue
  g=guests.get(str(service.get('vmid')))
  if g is None:g=next((x for x in guests.values() if str(x.get('name','')).lower()==str(service.get('host','')).lower()),None)
  if g and (g.get('template') or g.get('status')!='running'):continue
  if service.get('vmid') is not None and g is None:continue
  add('vm-'+str(g['vmid']) if g else 'registered-'+str(service.get('id')),g.get('name') if g else service.get('host') or service.get('name','Registered service'),service.get('address'),'registered service address')
 coverage={'observed_addresses':sum(t['address_source']=='guest observation' for t in targets.values()),'configured_addresses':sum(t['address_source']!='guest observation' for t in targets.values()),'running_without_guest_addresses':[g.get('name') for g in guests.values() if g.get('status')=='running' and not g.get('addresses')]}
 return {'fresh':fresh,'observed_at':inv.get('observed_at'),'targets':list(targets.values()),'networks':networks,'coverage':coverage,'profiles':PROFILES,'origin':'Phoenix controller — existing routed access only','limits':'Registered inventory members only; configured addresses are not proof of reachability. At most 64 addresses; 25 probes/second; one job at a time; 180-second deadline. No arbitrary targets, scripts or firewall changes.'}

def resolve(v,c=None):
 if not isinstance(v,dict) or set(v)!=({'kind','target','profile','members'} if v.get('kind')=='selection' else {'kind','target','profile'}):raise ValueError('Invalid request fields')
 if v['kind'] not in ('device','network','service','selection','artifact','subnet') or v['profile'] not in (*PROFILES,'diagnostic'):raise ValueError('Invalid profile or target type')
 c=catalog() if c is None else c
 if not c['fresh']:raise ValueError('Inventory is stale; wait for a fresh collection')
 if v['kind']=='subnet':
  ns=[n for n in c['networks'] if n['id']==v['target'] and n.get('environment')=='wireless' and n.get('enabled') is True and n.get('identity_fresh') is True]
  if len(ns)!=1 or v['profile']!='discovery':raise ValueError('Only fresh approved wireless discovery is allowed')
  net=ipaddress.ip_network(ns[0]['cidr'],strict=True)
  if not net.subnet_of(ipaddress.ip_network('192.168.0.0/16')) or not 24<=net.prefixlen<=30:raise ValueError('Invalid wireless scope')
  return [str(ip) for ip in net.hosts()]
 if v['kind']=='artifact':
  from engines import artifacts
  rows=[a for a in artifacts() if a['id']==v['target'] and a.get('enabled')]
  if v['profile']!='artifact-vulnerabilities' or len(rows)!=1:raise ValueError('Invalid artifact')
  return []
 if v['profile']=='artifact-vulnerabilities':raise ValueError('Artifact profile requires an approved artifact')
 if v['kind']=='service':
  rows=[s for s in c.get('services',[]) if s['id']==v['target'] and s['enabled']]
  if v['profile'] not in ('diagnostic','tls-vulnerabilities') or len(rows)!=1:raise ValueError('Invalid service diagnostic')
  if v['profile']=='tls-vulnerabilities' and rows[0]['scheme']!='https':raise ValueError('HTTPS service required')
  return [rows[0]['address']]
 if v['profile'] in ('diagnostic','tls-vulnerabilities'):raise ValueError('Diagnostics require a registered service')
 if v['kind']=='selection':
  members=v['members']
  if not isinstance(v['target'],str) or not isinstance(members,list) or not 1<=len(members)<=64 or any(not isinstance(x,str) or len(x)>128 for x in members) or len(set(members))!=len(members):raise ValueError('Invalid selected machines')
  rows=[t for t in c['targets'] if t['id'] in members and t.get('environment','').lower()==v['target'].lower()]
  if len(rows)!=len(members):raise ValueError('Selected machines changed or belong to another environment')
 elif v['kind']=='device':rows=[t for t in c['targets'] if t['id']==v['target']]
 else:
  if v['profile'] in ('services','expanded','vulnerabilities'):raise ValueError('This profile is limited to one device')
  rows=[t for t in c['targets'] if t['network']==v['target']]
 if any(r.get('environment')=='wireless' for r in rows) and v['profile'] not in ('discovery','ports','web','administration'):raise ValueError('Wireless permits discovery and fixed connection-only port profiles')
 if not rows or any(not r['enabled'] for r in rows):raise ValueError('Target unavailable or isolated; no route is opened automatically')
 if v['profile'] in ('services','expanded','vulnerabilities') and len(rows)!=1:raise ValueError('This profile requires exactly one machine')
 addresses=sorted(set(r['address'] for r in rows))
 if len(addresses)>64:raise ValueError('Select a smaller target set; maximum 64 addresses')
 return addresses

def command(profile,addresses,output):
 return ['/usr/bin/nmap','--unprivileged','-n',*PROFILES[profile]['flags'],'--max-rate','25','--max-retries','1','--host-timeout','90s' if profile=='vulnerabilities' else '30s','-oX',str(output),*addresses]

def parse_xml(path,addresses,scripts=()):
 if Path(path).stat().st_size>8*1024*1024:raise ValueError('Result exceeds bounded parser size')
 tree=ET.parse(path).getroot();hosts=[]
 for h in tree.findall('host'):
  a=next((a.get('addr') for a in h.findall('address') if a.get('addrtype')=='ipv4'),None)
  if a not in addresses:continue
  status=h.find('status');ports=[]
  for p in h.findall('ports/port'):
   state=p.find('state');service=p.find('service')
   ports.append({'port':int(p.get('portid')),'protocol':p.get('protocol'),'state':state.get('state') if state is not None else 'unknown','service':service.get('name','')[:80] if service is not None else '', 'identification':{k:service.get(k,'')[:100] for k in ('method','conf','product','version') if service.get(k)} if service is not None else {}})
  findings=[]
  for node in h.findall('hostscript/script')+h.findall('ports/port/script'):
   ident=node.get('id')
   if ident not in scripts or ident not in NSE_SCRIPTS:continue
   states=[e.text.strip().upper() for e in node.findall('.//elem') if e.get('key')=='state' and e.text]
   raw=node.get('output','');match=re.search(r'State:\s*(NOT VULNERABLE|LIKELY VULNERABLE|VULNERABLE)',raw,re.I)
   if not states and match:states=[match[1].upper()]
   state=next((x for x in states if x in ('VULNERABLE','LIKELY VULNERABLE')),next((x for x in states if x=='NOT VULNERABLE'),'INCONCLUSIVE'))
   if 'ERROR' in raw.upper():state='INCONCLUSIVE'
   port=next((int(p.get('portid')) for p in h.findall('ports/port') if node in list(p)),None)
   cves=sorted(set(re.findall(r'CVE-\d{4}-\d{4,7}',ET.tostring(node,encoding='unicode'))))[:10]
   findings.append({'script':ident,'port':port,'state':state,'cves':cves})
  hosts.append({'scripts':findings,'address':a,'status':status.get('state') if status is not None else 'unknown','reason':status.get('reason') if status is not None else '', 'ports':ports})
 finish=tree.find('runstats/finished')
 return {'script_checks_requested':list(scripts),'script_coverage_note':'No returned finding can mean not applicable, filtering, timeout or no finding; it does not establish that a machine is vulnerability-free.','hosts':hosts,'nmap_success':finish is not None and finish.get('exit')=='success','interpretation':'No response is inconclusive. Port scans use -Pn: host status is assumed, not an independent reachability test. Service names are scanner observations, not vulnerability findings.'}
