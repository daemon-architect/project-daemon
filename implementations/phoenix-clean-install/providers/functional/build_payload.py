#!/usr/bin/python3
"""Check the standalone provider source against its canonical monitoring source."""
import argparse,hashlib,json,pathlib,shutil
B=pathlib.Path(__file__).resolve().parent
SOURCES={'functional_assurance.py':'/usr/local/sbin/daemon-functional-assurance','functional_probe.py':'/usr/local/lib/daemon/functional_probe.py','functional_transport.py':'/usr/local/lib/daemon/functional_transport.py'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args();canonical=B.parents[2]/'monitoring/functional-assurance';rows=[]
 for name,target in SOURCES.items():
  raw=(canonical/name).read_bytes();compile(raw,name,'exec')
  if a.write:shutil.copyfile(canonical/name,B/name)
  assert (B/name).read_bytes()==raw;rows.append({'canonical':'implementations/monitoring/functional-assurance/'+name,'file':name,'destination':target,'sha256':hashlib.sha256(raw).hexdigest()})
 for name in ['daemon-functional-assurance.service','daemon-functional-assurance.timer']:
  if a.write:shutil.copyfile(canonical/name,B/name)
  assert (canonical/name).read_bytes()==(B/name).read_bytes()
 manifest=B/'SOURCE-PROVENANCE.json'
 if a.write:manifest.write_text(json.dumps({'files':rows,'configuration_collected':False},indent=2)+'\n')
 else:assert json.loads(manifest.read_text())['files']==rows
 print(json.dumps({'canonical_sources_match':True,'runtime_sources':len(rows),'units_match':True}))
if __name__=='__main__':main()
