#!/usr/bin/python3
"""Fetch pinned official browser assets; verify archive and member hashes; run no code."""
import argparse,hashlib,io,json,pathlib,tarfile,urllib.parse,urllib.request
def install_member(destination,member,body):
 name=member['destination'];assert pathlib.PurePath(name).name==name and name not in ['.','..'];assert hashlib.sha256(body).hexdigest()==member['sha256'],'Vendor member hash mismatch';target=destination/name
 if target.exists():assert target.is_file() and not target.is_symlink() and target.read_bytes()==body,'Existing asset differs; review before replacement';return
 target.write_bytes(body);target.chmod(0o644)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--destination',required=True,type=pathlib.Path);parser.add_argument('--cache',type=pathlib.Path);parser.add_argument('--lock',type=pathlib.Path,default=pathlib.Path(__file__).with_name('console-assets.lock.json'));args=parser.parse_args();lock=json.loads(args.lock.read_text());args.destination.mkdir(parents=True,exist_ok=True)
 if args.cache:args.cache.mkdir(mode=0o700,parents=True,exist_ok=True)
 installed=[]
 for package in lock['packages']:
  url=package['archive_url'];assert urllib.parse.urlsplit(url).scheme=='https' and urllib.parse.urlsplit(url).hostname=='registry.npmjs.org';cached=args.cache/(package['archive_sha512']+'.tgz') if args.cache else None
  if cached and cached.exists():raw=cached.read_bytes()
  else:
   with urllib.request.urlopen(url,timeout=30) as response:assert urllib.parse.urlsplit(response.geturl()).hostname=='registry.npmjs.org';raw=response.read(8*1024*1024+1)
  assert len(raw)<=8*1024*1024 and hashlib.sha512(raw).hexdigest()==package['archive_sha512'],'Vendor archive hash mismatch'
  if cached and not cached.exists():cached.write_bytes(raw);cached.chmod(0o600)
  with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
   for member in package['members']:
    entry=archive.getmember(member['member']);assert entry.isfile() and entry.size<=1024*1024;body=archive.extractfile(entry).read();install_member(args.destination,member,body);installed.append(member['destination'])
 print(json.dumps({'installed':installed,'hashes_verified':True,'package_code_executed':False}))
if __name__=='__main__':main()
