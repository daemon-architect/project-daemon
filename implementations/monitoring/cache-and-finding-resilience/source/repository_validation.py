#!/usr/bin/python3
"""Dated one-shot metadata acceptance; no package installation or secret output."""
import json,os,pathlib,subprocess,time
BASE=pathlib.Path('/var/lib/daemon/dnf-metadata-acceptance')
def main():
 os.umask(0o077);BASE.mkdir(parents=True,exist_ok=True,mode=0o700);started=time.time();report={'started_at':started,'state':'running','packages_installed':False}
 def save():
  report['observed_at']=time.time();p=BASE/'current.pending';p.write_text(json.dumps(report,indent=2));p.chmod(0o600);p.replace(BASE/'current.json')
 save()
 try:
  p=subprocess.run(['/usr/bin/dnf','--refresh','makecache'],capture_output=True,text=True,timeout=600,env={**os.environ,'LC_ALL':'C.UTF-8'});report.update(state='passed' if p.returncode==0 else 'failed',exit_status=p.returncode,metadata_cache_created='Metadata cache created' in p.stdout)
 except subprocess.TimeoutExpired:report.update(state='failed',category='deadline')
 except Exception as e:report.update(state='failed',category=type(e).__name__)
 report['completed_at']=time.time();save();print(json.dumps(report))
 if report['state']!='passed':raise SystemExit(1)
if __name__=='__main__':main()
