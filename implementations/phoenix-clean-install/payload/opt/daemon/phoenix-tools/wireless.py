"""Bounded local Cerberus identity history and human scan assessments."""
import ipaddress,json,sqlite3,time,os,re,grp
from pathlib import Path
STATE=Path('/var/lib/phoenix-tools-catalog/wireless-current.json')
HISTORY=Path('/var/lib/phoenix-tools-catalog/wireless-history.sqlite')
REVIEWS=Path('/var/lib/phoenix-tools/reviews/reviews.sqlite')
TTL=180
RETENTION=90*86400
MAC=re.compile(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}')

def current(path=None,now=None):
 now=time.time() if now is None else now
 try:
  p=Path(path or STATE)
  if p.stat().st_size>524288:raise ValueError()
  d=json.loads(p.read_text());age=now-float(d['observed_at'])
  d['fresh']=d.get('available') is True and 0<=age<=TTL
  d['age_seconds']=round(age,1)
  return d
 except (OSError,ValueError,KeyError,TypeError):return {'available':False,'fresh':False,'devices':[],'error':'Wireless identity source unavailable'}

def checked(d,now):
 if not isinstance(d,dict) or not d.get('available') or not 0<=now-float(d.get('observed_at',0))<=TTL:raise ValueError('Stale source')
 net=ipaddress.ip_network(d['cidr'],strict=True)
 if not net.is_private or net.version!=4 or not 24<=net.prefixlen<=30:raise ValueError('Invalid scope')
 out={k:d.get(k) for k in ['available','observed_at','cidr','interface_id','interface','partial','lease_available','arp_available','limits','lease_file_modified']}
 for key in ['arp','leases','reservations','dns']:
  rows=d.get(key,[])
  if not isinstance(rows,list) or len(rows)>(1024 if key=='leases' else 256):raise ValueError('Unbounded source')
  out[key]=[]
  for r in rows:
   ip=ipaddress.ip_address(r['ip'])
   if ip not in net or ip in [net.network_address,net.broadcast_address]:continue
   row={'ip':str(ip)}
   if key!='dns':
    mac=r.get('mac','').lower()
    if not MAC.fullmatch(mac):continue
    row['mac']=mac
   for field in ['hostname','domain']:
    s=r.get(field,'')
    if isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9_.-]{0,100}',s):row[field]=s
   if key=='leases':
    for field in ['start','end']:
     val=r.get(field)
     row[field]=float(val) if isinstance(val,(int,float)) and 0<val<now+365*86400 else None
    row['state']=r.get('state') if r.get('state') in ('active','free','backup','abandoned','expired','released') else 'unknown'
   out[key].append(row)
 return out

def history_connect(path):
 db=sqlite3.connect(path,timeout=3)
 db.executescript('CREATE TABLE IF NOT EXISTS bindings(ip TEXT,mac TEXT,source TEXT,start REAL,end REAL,first REAL,last REAL,hostname TEXT,PRIMARY KEY(ip,mac,source,start));CREATE INDEX IF NOT EXISTS binding_ip ON bindings(ip);')
 return db

def lookup(ip,at=None,path=None,now=None):
 now=time.time() if now is None else now;at=now if at is None else float(at)
 ip=str(ipaddress.IPv4Address(ip))
 if not 0<at<=now+5:raise ValueError('Invalid evidence time')
 p=Path(path or HISTORY)
 if not p.is_file():return {'ip':ip,'at':at,'identity':'unverified','candidates':[],'reason':'No local identity history collected'}
 with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=3) as db:
  db.row_factory=sqlite3.Row
  # DHCP intervals are lease allocations, not proof of presence. ARP windows
  # cover sampled observations only; no backdating before the first sample.
  rows=db.execute('SELECT * FROM bindings WHERE ip=? AND ((source="dhcp" AND start<=? AND end>=? AND last>=?) OR (source="arp" AND first<=? AND last>=?)) ORDER BY last DESC LIMIT 64',(ip,at,at,at-90,at,at-90)).fetchall()
 candidates=[]
 for mac in sorted({r['mac'] for r in rows}):
  rs=[dict(r) for r in rows if r['mac']==mac]
  candidates.append({'mac':mac,'locally_administered':bool(int(mac[:2],16)&2),'hostname':next((r['hostname'] for r in rs if r['hostname']),''),'sources':sorted({r['source'] for r in rs}),'first_observed':min(r['first'] for r in rs),'last_observed':max(r['last'] for r in rs),'lease_intervals':[{'start':r['start'],'end':r['end']} for r in rs if r['source']=='dhcp']})
 return {'ip':ip,'at':at,'identity':'conflicting' if len(candidates)>1 else 'corroborated_binding' if candidates and len(candidates[0]['sources'])>1 else 'single_source_binding' if candidates else 'unverified','candidates':candidates,'reason':'Address binding evidence; not authenticated physical-device identity. Randomized MACs are not merged.'}

def ingest(d,history=None,state=None,now=None):
 now=time.time() if now is None else now;d=checked(d,now);observed=float(d['observed_at']);p=Path(history or HISTORY)
 with history_connect(p) as db:
  for r in d['leases']:
   if r['state']!='active' or r['start'] is None or r['end'] is None or r['end']<r['start']:continue
   db.execute('INSERT INTO bindings VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(ip,mac,source,start) DO UPDATE SET end=excluded.end,last=excluded.last,hostname=excluded.hostname',(r['ip'],r['mac'],'dhcp',r['start'],r['end'],observed,observed,r.get('hostname','')))
  for r in d['arp']:
   last=db.execute('SELECT start,last FROM bindings WHERE ip=? AND mac=? AND source="arp" ORDER BY last DESC LIMIT 1',(r['ip'],r['mac'])).fetchone()
   if last and 0<=observed-last[1]<=TTL:db.execute('UPDATE bindings SET last=?,end=? WHERE ip=? AND mac=? AND source="arp" AND start=?',(observed,observed,r['ip'],r['mac'],last[0]))
   else:db.execute('INSERT OR REPLACE INTO bindings VALUES(?,?,?,?,?,?,?,?)',(r['ip'],r['mac'],'arp',observed,observed,observed,observed,''))
  db.execute('DELETE FROM bindings WHERE last<?',(now-RETENTION,))
  count=db.execute('SELECT COUNT(*) FROM bindings').fetchone()[0]
  if count>50000:db.execute('DELETE FROM bindings WHERE rowid IN (SELECT rowid FROM bindings ORDER BY last ASC LIMIT ?)',(count-50000,));d['partial']=True
 os.chmod(p,0o640)
 if os.geteuid()==0:os.chown(p,0,grp.getgrnam('phoenix-web').gr_gid)
 devices=[]
 for ip in sorted({r['ip'] for k in ['arp','reservations','leases','dns'] for r in d[k]},key=ipaddress.ip_address):
  if ip==str(ipaddress.ip_network(d['cidr']).network_address):continue
  e=lookup(ip,observed,p,now)
  reservations=[r for r in d['reservations'] if r['ip']==ip]
  active=[r for r in d['leases'] if r['ip']==ip and r.get('state')=='active' and r.get('start') is not None and r.get('end') is not None and r['start']<=observed<=r['end']]
  if not e['candidates'] and not reservations and not active:continue
  devices.append({'ip':ip,'binding':e,'reservations':reservations,'dns':[r for r in d['dns'] if r['ip']==ip],'arp_observed':any(r['ip']==ip for r in d['arp']),'patch_status':'Unknown — no managed firmware/version evidence'})
 out={k:d[k] for k in ['available','observed_at','cidr','interface_id','interface','partial','lease_available','arp_available','limits','lease_file_modified']};out.update(devices=devices,history_retention_days=90,collection_interval_seconds=60,stale_after_seconds=TTL)
 target=Path(state or STATE);tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(out));tmp.chmod(0o640)
 if os.geteuid()==0:os.chown(tmp,0,grp.getgrnam('phoenix-web').gr_gid)
 tmp.replace(target);return out

def history_failure():
 try:d=json.loads(STATE.read_text())
 except (OSError,ValueError):d={'devices':[]}
 d.update(available=False,attempted_at=time.time(),error='Cerberus identity collection unavailable; previous evidence retained')
 p=STATE.with_suffix('.tmp');p.write_text(json.dumps(d));p.chmod(0o640)
 if os.geteuid()==0:os.chown(p,0,grp.getgrnam('phoenix-web').gr_gid)
 p.replace(STATE)

def assessments(job_id,path=None):
 p=Path(path or REVIEWS)
 if not p.exists():return []
 with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=3) as db:
  return [json.loads(x[0]) for x in db.execute('SELECT body FROM reviews WHERE job=? ORDER BY ip',(job_id,))]

def save_assessment(v,job,path=None,now=None):
 now=time.time() if now is None else now
 fields={'job_id','ip','status','device_name','category','notes','expected_revision'}
 if not isinstance(v,dict) or set(v)!=fields or not re.fullmatch('[0-9a-f]{32}',str(v['job_id'])) or v['job_id']!=job.get('id'):raise ValueError('Invalid review')
 if job.get('state') not in ['completed','timed_out','cancelled','incomplete','failed'] or v['ip'] not in job.get('addresses',[]) or not job.get('execution',{}).get('launched'):raise ValueError('No executed scan evidence')
 if v['status'] not in ['needs_review','recognized','investigate','needs_update','accepted_risk'] or v['category'] not in ['unknown','computer','phone_tablet','tv_media','iot','network','server']:raise ValueError('Invalid classification')
 if not isinstance(v['expected_revision'],int) or isinstance(v['expected_revision'],bool) or v['expected_revision']<0:raise ValueError('Invalid revision')
 for field,limit in [('device_name',80),('notes',1000)]:
  if not isinstance(v[field],str) or len(v[field])>limit or any(ord(c)<32 and c!='\n' for c in v[field]):raise ValueError('Invalid review text')
 ip=str(ipaddress.IPv4Address(v['ip']));row={k:v[k] for k in fields if k!='expected_revision'};row.update(reviewed_at=now,actor='phoenix-admin',revision=v['expected_revision']+1,identity_at_scan=job.get('identity_at_scan',{}).get(ip,{'identity':'unverified','reason':'Historical run did not capture Cerberus identity at execution'}),conclusion='Operator assessment, not automatic security clearance')
 p=Path(path or REVIEWS)
 with sqlite3.connect(p,timeout=3) as db:
  db.executescript('CREATE TABLE IF NOT EXISTS reviews(job TEXT,ip TEXT,revision INTEGER,body TEXT,PRIMARY KEY(job,ip));CREATE TABLE IF NOT EXISTS review_audit(id INTEGER PRIMARY KEY,at REAL,job TEXT,ip TEXT,revision INTEGER,body TEXT);')
  db.execute('BEGIN IMMEDIATE');old=db.execute('SELECT revision FROM reviews WHERE job=? AND ip=?',(v['job_id'],ip)).fetchone()
  if (old[0] if old else 0)!=v['expected_revision']:raise ValueError('Assessment changed; reload before saving')
  body=json.dumps(row);db.execute('INSERT OR REPLACE INTO reviews VALUES(?,?,?,?)',(v['job_id'],ip,row['revision'],body));db.execute('INSERT INTO review_audit(at,job,ip,revision,body) VALUES(?,?,?,?,?)',(now,v['job_id'],ip,row['revision'],body))
 os.chmod(p,0o640);return row

def scan_evidence(job):
 at=job.get('started_at') or job.get('requested_at')
 out=[]
 for ip in job.get('addresses',[])[:254]:
  e=job.get('identity_at_scan',{}).get(ip)
  if e is None:
   try:e=lookup(ip,at)
   except (ValueError,TypeError):e={'identity':'unverified','candidates':[]}
  out.append({'ip':ip,'at_scan':e,'current':next((d for d in current().get('devices',[]) if d['ip']==ip),None)})
 return {'source':'Cerberus DHCP/ARP and configured DNS','collection':current(),'identities':out,'assessments':assessments(job['id']),'limits':['IP reuse or conflicting leases require review.','A scan cannot prove absence of malware or determine patch compliance for unmanaged devices.','Historical ARP samples do not establish continuous presence; MAC spoofing is possible.']}


def extend_catalog(d,policy,now=None):
 now=time.time() if now is None else now;w=current(now=now)
 specs=[n for n in policy.get('networks',[]) if n.get('id')=='wifi' and n.get('environment')=='wireless' and n.get('cidr')==w.get('cidr')]
 if len(specs)!=1:return d
 n=next((n for n in d['networks'] if n['id']=='wifi'),None)
 if n is None:n={**specs[0],'members':[]};d['networks'].append(n)
 n['identity_fresh']=w.get('fresh',False)
 for row in w.get('devices',[]):
  ip=row['ip'];ident='wifi@'+ip
  if any(t['address']==ip for t in d['targets']):continue
  e=row.get('binding',{});cs=e.get('candidates',[])
  name=(cs[0].get('hostname') if len(cs)==1 else '') or next((r.get('hostname') for r in row.get('reservations',[]) if r.get('hostname')),'') or 'Unidentified Wi-Fi device'
  d['targets'].append({'id':ident,'name':name,'address':ip,'network':'wifi','environment':'wireless','enabled':n.get('enabled') is True and w.get('fresh') is True,'address_source':'Cerberus DHCP/ARP/configuration; not an online test','identity_fresh':w.get('fresh',False)})
  n['members'].append(ident)
 d['wireless']={k:w.get(k) for k in ['available','fresh','observed_at','partial','error']}
 return d
