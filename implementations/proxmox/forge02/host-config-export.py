#!/usr/bin/python3
"""Export an encrypted configuration archive; plaintext never leaves this host."""
import pathlib,subprocess,tempfile,sys,os
os.umask(0o077)
paths=['etc/pve','etc/network/interfaces','etc/hosts','etc/hostname','etc/ssh','etc/daemon','etc/modprobe.d','etc/apt/sources.list.d']
paths += [str(p).lstrip('/') for p in pathlib.Path('/etc/systemd/system').glob('daemon-*') if p.is_file()]
paths += [str(p).lstrip('/') for p in pathlib.Path('/usr/local/sbin').glob('daemon-*') if p.is_file()]
with tempfile.TemporaryDirectory(prefix='forge02-backup-',dir='/run') as td:
 p=pathlib.Path(td);plain=p/'config.tar.gz';encrypted=p/'config.cms'
 q=subprocess.run(['tar','-C','/','-czf',str(plain),'--']+paths,capture_output=True);assert q.returncode==0,'Configuration archive failed'
 q=subprocess.run(['openssl','cms','-encrypt','-aes-256-cbc','-binary','-in',str(plain),'-outform','DER','-out',str(encrypted),'/etc/daemon/config-backup/recipient.crt'],capture_output=True);assert q.returncode==0,'Backup encryption failed'
 sys.stdout.buffer.write(encrypted.read_bytes())
