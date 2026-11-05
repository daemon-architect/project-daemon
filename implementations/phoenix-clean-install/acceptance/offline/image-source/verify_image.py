#!/usr/bin/python3
"""Read-only validation of the pinned official Debian base; never fetches or mounts."""
import argparse,hashlib,json,os,pathlib,stat,subprocess,time
class Invalid(ValueError):pass

def identity(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def secure_parents(path,expected_uid):
 for parent in path.parents:
  st=parent.lstat()
  if not stat.S_ISDIR(st.st_mode) or st.st_uid not in {0,expected_uid} or st.st_mode&0o022:raise Invalid('unsafe_image_parent')

def verify(path,lock,runner=subprocess.run,expected_uid=0,parent_checker=secure_parents):
 expected={'schema','url','filename','size_bytes','sha512','checksum_url','checksum_sha256','independent_signature_verified'}
 if set(lock)!=expected or lock['schema']!='daemon.debian-image-lock.v1' or lock['independent_signature_verified'] is not False:raise Invalid('image_lock_schema')
 import re,urllib.parse
 url=urllib.parse.urlsplit(lock['url']);sums=urllib.parse.urlsplit(lock['checksum_url'])
 if url.scheme!='https' or url.netloc!='cloud.debian.org' or url.query or url.fragment or not re.fullmatch(r'/images/cloud/trixie/\d{8}-\d+/debian-13-genericcloud-amd64-\d{8}-\d+\.qcow2',url.path) or sums.scheme!='https' or sums.netloc!=url.netloc or sums.path!=str(pathlib.PurePosixPath(url.path).parent/'SHA512SUMS') or sums.query or sums.fragment or lock['filename']!=pathlib.PurePosixPath(url.path).name:raise Invalid('immutable_official_source_required')
 if type(lock['size_bytes']) is not int or not 0<lock['size_bytes']<=512*1024**2 or not isinstance(lock['sha512'],str) or not re.fullmatch('[a-f0-9]{128}',lock['sha512']) or not isinstance(lock['checksum_sha256'],str) or not re.fullmatch('[a-f0-9]{64}',lock['checksum_sha256']):raise Invalid('image_lock_bounds')
 path=pathlib.Path(path).absolute()
 parent_checker(path,expected_uid)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  before=os.fstat(f.fileno())
  if not stat.S_ISREG(before.st_mode) or before.st_uid!=expected_uid or before.st_mode&0o022 or before.st_size!=lock['size_bytes']:raise Invalid('image_metadata')
  h=hashlib.sha512();total=0
  while True:
   b=f.read(1024**2)
   if not b:break
   total+=len(b)
   if total>lock['size_bytes']:raise Invalid('image_grew_during_read')
   h.update(b)
  after=os.fstat(f.fileno())
 if identity(before)!=identity(after) or identity(after)!=identity(path.lstat()):raise Invalid('image_changed_during_read')
 if h.hexdigest()!=lock['sha512']:raise Invalid('image_digest_mismatch')
 q=runner(['qemu-img','info','--output=json',str(path)],capture_output=True,text=True,timeout=30)
 if q.returncode:raise Invalid('image_info_failed')
 info=json.loads(q.stdout)
 if info.get('format')!='qcow2' or info.get('backing-filename') or info.get('full-backing-filename') or info.get('encrypted') is True or type(info.get('virtual-size')) is not int or not 0<info['virtual-size']<=64*1024**3:raise Invalid('unexpected_image_structure')
 q=runner(['qemu-img','check','--output=json',str(path)],capture_output=True,text=True,timeout=60)
 if q.returncode:raise Invalid('image_structure_check_failed')
 check=json.loads(q.stdout)
 if any(type(check.get(k,0)) is not int or check.get(k,0)!=0 for k in ['check-errors','corruptions','leaks']):raise Invalid('image_structure_check_failed')
 if identity(after)!=identity(path.lstat()):raise Invalid('image_changed_during_check')
 return {'schema':'daemon.image-check.v1','observed_at':time.time(),'state':'verified_pinned_image','image_sha512':h.hexdigest(),'size_bytes':after.st_size,'virtual_size_bytes':info['virtual-size'],'official_immutable_url':lock['url'],'structure_check_passed':True,'network_requests':0,'mounted':False,'system_image_changed':False,'independent_signature_verified':False,'malware_scan_performed':False}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--image',required=True,type=pathlib.Path);ap.add_argument('--lock',required=True,type=pathlib.Path);a=ap.parse_args();out=verify(a.image,json.loads(a.lock.read_text()));print(json.dumps(out))
if __name__=='__main__':main()
