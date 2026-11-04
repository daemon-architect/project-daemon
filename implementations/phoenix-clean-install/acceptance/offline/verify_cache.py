#!/usr/bin/python3
"""Authenticate pinned cached .deb bytes against native signed Debian indexes; offline."""
import pathlib,subprocess,json,hashlib,tempfile,time,re
def verify_cache(directory,packages):
    assert isinstance(packages,list) and 1<=len(packages)<=64
    expected={x['file']:x for x in packages}
    assert set(p.name for p in directory.glob('*.deb'))==set(expected),'Unexpected or missing cached package'
    for name,row in expected.items():
        assert pathlib.PurePath(name).name==name and name.endswith('.deb')
        p=directory/name
        assert p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'Cached package bytes changed'
    wanted={(x['package'],x['version']):x['sha256'] for x in packages};found={};sources=[]
    with tempfile.TemporaryDirectory(prefix='daemon-cache-signatures-',dir='/var/lib/daemon') as scratch:
     scratch=pathlib.Path(scratch)
     for release in pathlib.Path('/var/lib/apt/lists').glob('*_InRelease'):
      if not release.name.startswith(('deb.debian.org_','security.debian.org_')):continue
      plain=scratch/release.name;q=subprocess.run(['/usr/bin/sqv','--keyring','/usr/share/keyrings/debian-archive-keyring.pgp','--cleartext','--output',str(plain),str(release)],capture_output=True,text=True,timeout=20)
      source={'release':release.name,'signature_valid':q.returncode==0,'indexes':[]}
      if q.returncode:sources.append(source);continue
      raw=plain.read_text();match=re.search(r'^SHA256:\n((?:[ \t].*\n)+)',raw,re.M);assert match
      for line in match.group(1).splitlines():
       digest,size,name=line.split()
       if not name.endswith('/binary-amd64/Packages'):continue
       prefix=release.name[:-len('InRelease')]+name.replace('/','_');candidates=[p for p in [release.with_name(prefix+s) for s in ['', '.lz4','.xz','.gz']] if p.is_file()]
       if not candidates:continue
       p=candidates[0];proc=subprocess.Popen(['/usr/lib/apt/apt-helper','cat-file',str(p)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);h=hashlib.sha256();record=[];index_hits={}
       def accept(lines):
        if not lines:return
        data={}
        for s in lines:
         if s.startswith((b'Package: ',b'Version: ',b'SHA256: ')):
          k,_,val=s.rstrip(b'\n').partition(b': ');data[k.decode()]=val.decode()
        key=(data.get('Package'),data.get('Version'))
        if key in wanted and data.get('SHA256')==wanted[key]:index_hits[key]=wanted[key]
       for part in proc.stdout:
        h.update(part)
        if part==b'\n':accept(record);record=[]
        else:record.append(part)
       accept(record);assert proc.wait(timeout=10)==0;valid=h.hexdigest()==digest
       source['indexes'].append({'index':name,'release_sha256':digest,'decompressed_sha256':h.hexdigest(),'hash_matches_release':valid,'matching_packages':len(index_hits)})
       if valid:
        for key,sha in index_hits.items():found[key]={'package':key[0],'version':key[1],'sha256':sha,'release':release.name,'index':name}
      sources.append(source)
    return {'observed_at':time.time(),'packages_expected':len(wanted),'packages_authenticated':len(found),'all_cached_packages_authenticated':len(found)==len(wanted),'authenticated_packages':list(found.values()),'signed_sources':sources,'network_requests':0,'temporary_release_outputs_removed':not scratch.exists()}
