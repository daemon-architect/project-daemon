#!/usr/bin/python3
"""Roll forward the known first transport revision to the reviewed 0640 writer."""
import argparse,hashlib,json,os,pathlib,shutil,time
import install as kit
from upgrade_existing import active,idle,replace

TARGET=pathlib.Path('/usr/local/sbin/daemon-functional-assurance')
LEGACY_SHA='b1da449d0b4119f35694497f399671aec3c228d49e3474d503cb34b4f01f3b52'

def upgrade():
 assert os.geteuid()==0;row=next(r for r in kit.payload() if r['destination']==str(TARGET));current=hashlib.sha256(TARGET.read_bytes()).hexdigest();assert not TARGET.is_symlink() and TARGET.stat().st_uid==0 and not TARGET.stat().st_mode&0o022
 if current==row['sha256']:
  assert kit.LEGACY.stat().st_mode&0o777==0o640;return {'already_current':True,'source_sha256':current,'output_mode':'0640','state_changed':False}
 assert current==LEGACY_SHA,'Unknown prior worker; do not overwrite it';assert kit.LEGACY.is_symlink() and kit.LEGACY.resolve()==kit.STATE/'current.json';assert active(kit.TIMER.name);cp=pathlib.Path('/var/backups/daemon')/('functional-writer-mode-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(TARGET,cp/'worker.py');before=TARGET.stat();kit.run('systemctl','stop',kit.TIMER.name)
 try:
  idle(kit.UNIT.name)
  assert hashlib.sha256(TARGET.read_bytes()).hexdigest()==LEGACY_SHA;replace(TARGET,(kit.B/row['file']).read_bytes(),before.st_mode&0o777,before.st_gid);assert kit.LEGACY.stat().st_uid==0 and kit.LEGACY.stat().st_mode&0o777 in [0o640,0o644];kit.LEGACY.chmod(0o640)
 finally:kit.run('systemctl','start',kit.TIMER.name)
 return {'corrected':True,'source_sha256':row['sha256'],'output_mode':'0640','observation_time_not_modified':True,'application_or_api_restarted':False,'later_natural_verification_required':True,'checkpoint':cp.name}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.parse_args();print(json.dumps(upgrade()))
if __name__=='__main__':main()
