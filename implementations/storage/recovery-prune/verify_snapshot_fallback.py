#!/usr/bin/env python3
"""Run on Arrakis; validate immutable snapshot archive metadata, return no filenames."""
import sys,json,subprocess,pathlib,re,time,hashlib
v=json.load(sys.stdin);snap=v['gate']['expected_snapshot']
assert re.fullmatch(r'auto-\d{4}-\d\d-\d\d_\d\d-\d\d',snap)
def z(*a):return subprocess.check_output(['zfs',*a],text=True,stderr=subprocess.PIPE,timeout=30).strip()
assert subprocess.check_output(['zpool','list','-H','-o','health','Datastore00'],text=True).strip()=='ONLINE'
assert z('get','-H','-o','value','guid','Datastore00/encrypted/BACKUP@'+snap)==v['gate']['recovery_guid']
root=pathlib.Path(z('get','-H','-o','value','mountpoint','Datastore00/encrypted/BACKUP'))/'.zfs/snapshot'/snap/'dump'
files=sorted(v['files'],key=lambda x:x['file']);assert len(files)==21 and len({x['file'] for x in files})==21
for x in files:
 assert re.fullmatch(r'vzdump-qemu-(526|527|528)-[0-9_:-]+\.vma\.(zst|gz|lzo)',x['file'])
 p=root/x['file'];assert p.is_file() and not p.is_symlink() and p.stat().st_size==x['size']
print(json.dumps({'verified':True,'observed_at':time.time(),'snapshot':snap,'count':len(files),'manifest_sha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),'method':'Immutable common snapshot GUID plus archive identity and size; not full archive restore validation'}))
