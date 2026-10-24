"""Fixed, unprivileged scanner commands and bounded result projections."""
import json,time,datetime
from pathlib import Path
BASE=Path('/opt/daemon/phoenix-tools')
CACHE=Path('/var/lib/phoenix-tools/trivy-cache')
TEMPLATES=('deprecated-tls','expired-ssl','weak-cipher-suites')
def artifacts():
 try:v=json.loads((BASE/'artifacts.json').read_text())
 except (OSError,ValueError):return []
 return v if isinstance(v,list) else []
def db_ready():
 try:
  v=json.loads((CACHE/'db/metadata.json').read_text());stamp=datetime.datetime.fromisoformat(v['UpdatedAt'].replace('Z','+00:00')).timestamp();return 0<=time.time()-stamp<86400
 except (OSError,ValueError,KeyError):return False
def command(job,output):
 profile=job['request']['profile']
 if profile=='tls-vulnerabilities':
  s=job['service'];assert s['scheme']=='https'
  args=[str(BASE/'engines/nuclei'),'-u','https://'+s['address']+':'+str(s['port']),'-dut','-duc','-ni','-no-stdin','-dr','-timeout','5','-retries','0','-c','1','-bs','1','-rl','2','-j','-or','-ot','-silent','-o',str(output)]
  for name in TEMPLATES:args+=['-t',str(BASE/'templates'/(name+'.yaml'))]
  return args
 if profile!='artifact-vulnerabilities' or not db_ready():raise ValueError('Vulnerability database unavailable or older than 24 hours')
 a=job['artifact'];args=[str(BASE/'engines/trivy'),'--cache-dir',str(CACHE)]
 args+=['sbom'] if a['type']=='sbom' else ['rootfs']
 args+=['--scanners','vuln','--skip-db-update','--skip-java-db-update','--offline-scan','--timeout','120s','--format','json','--output',str(output),a['reference']]
 return args

def parse(path,profile):
 p=Path(path)
 if p.stat().st_size>16*1024*1024:raise ValueError('Scanner output exceeds result limit')
 findings=[];counts={};total=0
 if profile=='tls-vulnerabilities':
  for line in p.read_text().splitlines():
   if not line.strip():continue
   d=json.loads(line);ident=d.get('template-id');info=d.get('info',{})
   if ident not in TEMPLATES:raise ValueError('Unexpected template result')
   findings.append({'check':ident,'title':str(info.get('name',''))[:200],'severity':str(info.get('severity','unknown'))[:20],'match':str(d.get('matcher-name',''))[:80]});total+=1
  return {'engine':'Nuclei','findings':findings[:200],'finding_count':total,'checks_requested':list(TEMPLATES),'interpretation':'Matched template evidence only. No matches does not prove checks reached the service or that it is vulnerability-free.'}
 d=json.loads(p.read_text());package_count=sum(len(x.get('Packages') or []) for x in d.get('Results',[]))
 for r in d.get('Results',[]):
  for v in r.get('Vulnerabilities') or []:
   total+=1;severity=str(v.get('Severity','UNKNOWN'))[:20];counts[severity]=counts.get(severity,0)+1
   if len(findings)<200:findings.append({'check':str(v.get('VulnerabilityID',''))[:80],'package':str(v.get('PkgName',''))[:150],'installed':str(v.get('InstalledVersion',''))[:120],'fixed':str(v.get('FixedVersion',''))[:120],'severity':severity,'title':str(v.get('Title',''))[:240]})
 return {'engine':'Trivy','package_count':package_count,'assessment_complete':package_count>0,'findings':findings,'finding_count':total,'severity_counts':counts,'truncated':total>len(findings),'interpretation':'Package matches are not proof of exploitability. Fixed-version availability is advisory; no patching or container execution occurred.'}

def provenance(job):
 def read(p):
  try:return json.loads(p.read_text())
  except (OSError,ValueError):return {}
 out={'engine_review':read(BASE/'engines/review.json')}
 if job['request']['profile']=='tls-vulnerabilities':out['templates']=read(BASE/'templates/review.json')
 else:
  out['database']=read(CACHE/'db/metadata.json');out['artifact']=job['artifact']
  if job['artifact']['type']=='sbom':out['sbom_sha256']=__import__('hashlib').sha256(Path(job['artifact']['reference']).read_bytes()).hexdigest()
 return out
