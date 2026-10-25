#!/usr/bin/python3
"""Collect encrypted host config; validate decrypt/archive integrity; retain five."""
import pathlib,json,subprocess,tempfile,tarfile,hashlib,time,os,fcntl
os.umask(0o077);lock=open('/run/daemon-forge02-backup.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
p=pathlib.Path('/opt/daemon/secrets/forge02-backup');out=pathlib.Path('/opt/daemon/state/host-config-backups/forge02');out.mkdir(mode=0o700,parents=True,exist_ok=True)
state=pathlib.Path('/opt/daemon/state/phoenix/forge02-backup-current.json')
try:
 with tempfile.TemporaryDirectory(prefix='forge02-backup-',dir='/run') as td:
  tmp=pathlib.Path(td);encrypted=tmp/'config.cms'
  with encrypted.open('wb') as f:
   q=subprocess.run(['ssh','-F','/dev/null','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-o','UserKnownHostsFile='+str(p/'known_hosts'),'-i',str(p/'id_ed25519'),'root@192.168.80.14'],stdout=f,stderr=subprocess.PIPE,timeout=90)
  assert q.returncode==0 and encrypted.stat().st_size>0,'Encrypted export failed'
  plain=tmp/'config.tar.gz';q=subprocess.run(['openssl','cms','-decrypt','-binary','-inform','DER','-in',str(encrypted),'-recip',str(p/'recipient.crt'),'-inkey',str(p/'recipient.key'),'-out',str(plain)],capture_output=True,timeout=30);assert q.returncode==0,'Backup decryption validation failed'
  with tarfile.open(plain,'r:gz') as archive:
   names=archive.getnames();assert 'etc/network/interfaces' in names and 'etc/pve/storage.cfg' in names
   assert not any(n.startswith('/') or '..' in pathlib.PurePosixPath(n).parts for n in names)
  dest=out/('forge02-config-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'.cms');stage=dest.with_suffix('.tmp');stage.write_bytes(encrypted.read_bytes());os.replace(stage,dest)
  receipt={'observed_at':time.time(),'success':True,'encrypted':True,'decryption_verified':True,'archive_integrity_verified':True,'system_restore_tested':False,'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'retention_copies':5,'backup_file':dest.name}
  for old in sorted(out.glob('forge02-config-*.cms'),reverse=True)[5:]:old.unlink()
except Exception:
 receipt={'observed_at':time.time(),'success':False,'error':'Encrypted host configuration backup failed; inspect the service result.'}
state.write_text(json.dumps(receipt));state.chmod(0o644);print(json.dumps(receipt));raise SystemExit(0 if receipt['success'] else 1)
