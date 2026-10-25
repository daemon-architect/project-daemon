#!/usr/bin/env python3
"""One-shot coordinator using preconfigured host-verified SSH aliases; no credentials embedded."""
import argparse,json,pathlib,shlex,subprocess
GATE = "import pathlib,json,subprocess\nr=json.loads(pathlib.Path('/var/run/daemon-arrakis-verification.json').read_text());s=r['scheduled_recovery']['expected_snapshot'];guid=subprocess.check_output(['zfs','get','-H','-o','value','guid','caladan/enterprise/arrakis-recovery/production/BACKUP@'+s],text=True).strip();print(json.dumps({'state':r['state'],'scheduled_state':r['scheduled_recovery']['state'],'observed_at':r['observed_at'],'expected_snapshot':s,'recovery_guid':guid}))"
MANIFEST = "import subprocess,json\nbase='/nodes/forge-01/storage/BACKUP';get=lambda p,*a:json.loads(subprocess.check_output(['pvesh','get',p,*a,'--output-format','json'],text=True));rows={x['volid']:x for x in get(base+'/content','--content','backup')};out=[]\nfor vm in [526,527,528]:\n for x in get(base+'/prunebackups','--prune-backups','keep-last=5','--vmid',str(vm)):\n  if x['mark']=='remove':out.append({'file':x['volid'].split('/',1)[1],'size':rows[x['volid']]['size']})\nprint(json.dumps({'files':out}))"
def remote(alias,source,data=None):
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10',alias,'python3 -c '+shlex.quote(source)],input=json.dumps(data or {}),capture_output=True,text=True,timeout=700)
 if p.returncode:raise RuntimeError('Remote operation failed; inspect on-host receipt without exporting raw logs')
 return json.loads(p.stdout)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--forge',required=True);parser.add_argument('--source',required=True);parser.add_argument('--recovery',required=True);parser.add_argument('--apply',action='store_true');a=parser.parse_args()
 for alias in [a.forge,a.source,a.recovery]:
  assert alias and not alias.startswith('-') and not any(c.isspace() for c in alias)
 root=pathlib.Path(__file__).resolve().parent
 gate=remote(a.recovery,GATE);manifest=remote(a.forge,MANIFEST)
 fallback=remote(a.source,(root/'verify_snapshot_fallback.py').read_text(),{'gate':gate,**manifest})
 result=remote(a.forge,(root/'prune_recovery.py').read_text(),{'gate':gate,'fallback':fallback,'apply':a.apply})
 print(json.dumps(result,indent=2))
