#!/usr/bin/python3
"""Fail closed unless a short-lived, root-owned update permit matches this host."""
import json,os,stat,time
from pathlib import Path

def allowed(permit,machine,now):
 return (permit.get('allowed') is True and permit.get('machine_id')==machine
         and 0<=now-permit.get('issued_at',0)<1800
         and now<permit.get('expires_at',0)<=permit.get('issued_at',0)+1800)

def main():
 try:
  p=Path('/etc/daemon/update-permit.json');s=p.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
  assert not Path('/etc/daemon/update-maintenance').exists()
  assert allowed(json.loads(p.read_text()),Path('/etc/machine-id').read_text().strip(),time.time())
 except Exception:return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
