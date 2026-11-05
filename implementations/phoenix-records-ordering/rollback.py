#!/usr/bin/python3
"""Restore only the two unchanged owned assets. Check only unless --apply."""
import argparse,pathlib,json,hashlib,os,stat
ROOT=pathlib.Path('/opt/daemon/phoenix-next/web')
def protected(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022;return p.read_bytes()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('checkpoint',type=pathlib.Path);ap.add_argument('--apply',action='store_true');a=ap.parse_args();assert os.geteuid()==0;cp=a.checkpoint.resolve();assert cp.parent==pathlib.Path('/var/backups/daemon') and cp.name.startswith('records-order-');m=json.loads(protected(cp/'ownership.json'));assert set(m)=={'command.js','index.html'};restore={}
 for n,row in m.items():
  assert hashlib.sha256(protected(ROOT/n)).hexdigest()==row['installed_sha256'],'Unknown successor; stop';b=protected(cp/('before-'+n));assert hashlib.sha256(b).hexdigest()==row['before_sha256'];restore[n]=b
 if not a.apply:print(json.dumps({'rollback_ready':True,'changed':False}));return
 for n,b in restore.items():
  p=ROOT/n;row=m[n];q=p.with_suffix(p.suffix+'.pending');q.write_bytes(b);q.chmod(row['mode']);os.chown(q,row['uid'],row['gid']);q.replace(p)
 print(json.dumps({'rolled_back':True,'services_restarted':False}))
if __name__=='__main__':main()
