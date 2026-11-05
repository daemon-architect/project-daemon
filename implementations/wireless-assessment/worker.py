import json,time,subprocess,fcntl,os,signal,shlex
from pathlib import Path
from core import ROOT,resolve,command,parse_xml,read,catalog,NSE_SCRIPTS

def save(p,v):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(v));t.chmod(0o640);t.replace(p)
def main():
 with (ROOT/'worker.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  for p in sorted((ROOT/'requests').glob('*.json'))[:1]:
   ident=p.stem
   if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):p.unlink();continue
   result={'id':ident,'state':'failed','execution':{'launched':False}};xml=ROOT/'scratch'/(ident+'.xml');proc=None
   try:
    if p.is_symlink() or p.stat().st_size>8192:raise ValueError('Invalid queued request')
    job=read(p,{});result.update({k:job[k] for k in ('request','requested_at','actor')})
    previous=read(ROOT/'results'/(ident+'.json'),{})
    if previous.get('state')=='running':raise ValueError('Interrupted prior attempt; explicit resubmission required')
    if not 0<=time.time()-job['requested_at']<900:raise ValueError('Request expired')
    addresses=resolve(job['request'])
    if addresses!=job['addresses']:raise ValueError('Target membership changed; submit again')
    diagnostic=job['request']['profile']=='diagnostic'
    maintained=job['request']['profile'] in ('tls-vulnerabilities','artifact-vulnerabilities')
    if job['request']['kind']=='service' and job.get('service')!=next(s for s in catalog().get('services',[]) if s['id']==job['request']['target']):raise ValueError('Service configuration changed')
    if job['request']['kind']=='artifact':
     from engines import artifacts
     if job.get('artifact')!=next(a for a in artifacts() if a['id']==job['request']['target']):raise ValueError('Artifact changed')
    result.update(addresses=addresses,started_at=time.time(),state='running',origin='Phoenix controller')
    from wireless import lookup
    result['identity_at_scan']={}
    for address in addresses:
     try:result['identity_at_scan'][address]=lookup(address,result['started_at'])
     except (OSError,ValueError):result['identity_at_scan'][address]={'identity':'unverified','candidates':[]}
    save(ROOT/'results'/(ident+'.json'),result)
    if (ROOT/'cancel'/ident).exists():result['state']='cancelled'
    else:
     deadline=time.monotonic()+(25 if diagnostic else 180)
     argv=['/usr/bin/python3','/opt/daemon/phoenix-tools/diagnostics.py',job['request']['target'],str(xml),json.dumps(job['service'])] if diagnostic else [] if maintained else command(job['request']['profile'],addresses,xml)
     if maintained:
      import engines
      argv=engines.command(job,xml);result['provenance']=engines.provenance(job);xml.touch()
     if not diagnostic:result['execution'].update(argv=argv,command=shlex.join(argv))
     save(ROOT/'results'/(ident+'.json'),result)
     proc=subprocess.Popen(argv,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,env={**os.environ,'HOME':str(ROOT/'engine-home'),'DISABLE_NUCLEI_TEMPLATES_PUBLIC_DOWNLOAD':'true','DISABLE_NUCLEI_TEMPLATES_GITHUB_DOWNLOAD':'true','DISABLE_NUCLEI_TEMPLATES_GITLAB_DOWNLOAD':'true','DISABLE_NUCLEI_TEMPLATES_AWS_DOWNLOAD':'true','DISABLE_NUCLEI_TEMPLATES_AZURE_DOWNLOAD':'true'})
     result['execution']['launched']=True
     save(ROOT/'results'/(ident+'.json'),result)
     while proc.poll() is None:
      if (ROOT/'cancel'/ident).exists() or time.monotonic()>deadline:
       result['state']='cancelled' if (ROOT/'cancel'/ident).exists() else 'timed_out'
       result['error']='Inspection cancelled; evidence is incomplete.' if result['state']=='cancelled' else 'Inspection deadline exceeded; no success or reachability conclusion can be drawn.'
       os.killpg(proc.pid,signal.SIGTERM)
       try:proc.wait(timeout=5)
       except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
       break
      time.sleep(.5)
     if result['state']=='running':
      data=engines.parse(xml,job['request']['profile']) if maintained else read(xml,{}) if diagnostic else parse_xml(xml,addresses,NSE_SCRIPTS if job['request']['profile']=='vulnerabilities' else ());result.update(data)
      result['state']='completed' if proc.returncode==0 and (True if maintained else data.get('diagnostic') if diagnostic else data['nmap_success']) else 'failed'
      if maintained and data.get('assessment_complete') is False:result.update(state='incomplete',error='No package inventory was identified; this is not a clean assessment.')
      result['exit_code']=proc.returncode
      prior=sorted((ROOT/'results').glob('*.json'),key=lambda x:x.stat().st_mtime,reverse=True)
      for old in ([] if diagnostic or maintained else prior[:100]):
       last=read(old,{})
       if last.get('state')=='completed' and last.get('request')==result['request'] and last.get('addresses')==addresses and job['request']['profile']!='discovery':
        def opened(v):return {(h['address'],p['protocol'],p['port']) for h in v.get('hosts',[]) for p in h['ports'] if p['state']=='open'}
        before,after=opened(last),opened(result)
        result['comparison']={'previous_job':last['id'],'newly_observed_open':sorted(after-before),'no_longer_observed_open':sorted(before-after),'caution':'Differences can reflect filtering, transient availability or incomplete scans.'};break
   except Exception:result.update(state='failed',error='Scan could not complete. Check inventory freshness, target availability and scanner service. No automatic retry or network change.')
   finally:
    if proc is not None and proc.poll() is None:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
    xml.unlink(missing_ok=True);(ROOT/'cancel'/ident).unlink(missing_ok=True)
    result['finished_at']=time.time();save(ROOT/'results'/(ident+'.json'),result);p.unlink(missing_ok=True)
    audit=ROOT/'audit.jsonl'
    if audit.exists() and audit.stat().st_size>4*1024*1024:audit.replace(ROOT/'audit.previous.jsonl')
    with audit.open('a') as f:f.write(json.dumps({k:v for k,v in result.items() if k not in ('hosts','comparison')})+'\n')
  results=sorted((ROOT/'results').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
  for i,p in enumerate(results):
   if i>=200 or time.time()-p.stat().st_mtime>30*86400:p.unlink()
if __name__=='__main__':main()
