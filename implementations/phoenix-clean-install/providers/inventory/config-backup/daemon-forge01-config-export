#!/usr/bin/python3
"""Export an encrypted configuration archive; plaintext never leaves this host."""
import pathlib,subprocess,tempfile,sys,os,json
os.umask(0o077)
sys.path.insert(0,'/usr/local/lib/daemon')
from config_archive_coverage import plan,MANIFEST
paths,coverage=plan()
with tempfile.TemporaryDirectory(prefix='forge01-backup-',dir='/run') as td:
 p=pathlib.Path(td);plain=p/'config.tar.gz';encrypted=p/'config.cms'
 (p/MANIFEST).write_text(json.dumps(coverage));(p/MANIFEST).chmod(0o600)
 q=subprocess.run(['tar','--exclude=__pycache__','--exclude=*.pyc','-C','/','-czf',str(plain)]+paths+['-C',td,MANIFEST],capture_output=True);assert q.returncode==0,'Configuration archive failed'
 q=subprocess.run(['openssl','cms','-encrypt','-aes-256-cbc','-binary','-in',str(plain),'-outform','DER','-out',str(encrypted),'/etc/daemon/forge01-config-backup/recipient.crt'],capture_output=True);assert q.returncode==0,'Backup encryption failed'
 sys.stdout.buffer.write(encrypted.read_bytes())
