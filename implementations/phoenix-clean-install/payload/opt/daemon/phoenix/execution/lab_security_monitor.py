#!/usr/bin/env python3
"""Read sanitized sandbox evidence without connecting the sandbox to management."""
import json,os,shlex,subprocess,time
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix')
def main():
 source=Path('/opt/daemon/phoenix/execution/observe-security-forge.py').read_text()
 try:
  p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes','root@192.168.80.10','python3 -c '+shlex.quote(source)],capture_output=True,text=True,timeout=45,check=True)
  data=json.loads(p.stdout)
 except Exception:data={'available':False,'observed_at':time.time(),'environment':'lab','error':'Lab security evidence unavailable','platform':{'status':'unavailable'},'alerts':[],'agents':[]}
 path=ROOT/'lab-security-current.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.replace(tmp,path)
if __name__=='__main__':main()
