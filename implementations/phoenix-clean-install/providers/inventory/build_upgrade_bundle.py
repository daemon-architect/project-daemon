#!/usr/bin/python3
"""Build a source-only bundle from one reviewed immutable Git commit."""
import argparse,hashlib,json,os,pathlib,subprocess,tempfile
SOURCES={'infrastructure_inventory.py':'implementations/phoenix-clean-install/payload/opt/daemon/phoenix/api/infrastructure_inventory.py','restore_projection.py':'implementations/phoenix-clean-install/payload/opt/daemon/phoenix/api/restore_projection.py','server.py':'implementations/phoenix-clean-install/payload/opt/daemon/phoenix/api/server.py','monitoring_contracts.py':'implementations/monitoring/functional-assurance/monitoring/monitoring_contracts.py','coverage_freshness.py':'implementations/monitoring/functional-assurance/monitoring/coverage_freshness.py'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--repository',type=pathlib.Path,required=True);p.add_argument('--commit',required=True);p.add_argument('--baseline',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();commit=subprocess.check_output(['git','rev-parse',a.commit+'^{commit}'],cwd=a.repository,text=True).strip();assert commit==a.commit and len(commit)==40;baseline=json.loads(a.baseline.read_text());assert set(baseline)==set(SOURCES);result={'source_git_commit':commit,'files':{}}
 for name,path in SOURCES.items():
  old=baseline[name];assert old is None and name=='restore_projection.py' or isinstance(old,str) and len(old)==64 and all(c in '0123456789abcdef' for c in old);source=subprocess.check_output(['git','show',commit+':'+path],cwd=a.repository);compile(source,path,'exec');result['files'][name]={'source':source.decode(),'sha256':hashlib.sha256(source).hexdigest(),'before_sha256':old}
 fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'built':True,'files':len(result['files']),'source_git_commit':commit,'protected_inputs_included':False}))
if __name__=='__main__':main()
