"""Read-only publisher-bundle comparison. Never installs code or accepts AIDE baselines."""
import argparse,collections,datetime,fcntl,hashlib,ipaddress,json,os,pathlib,pwd,re,resource,shutil,stat,subprocess,sys,tarfile,time,urllib.error,urllib.parse,urllib.request,xml.etree.ElementTree as ET
ROOT=pathlib.Path('/var/lib/daemon/app-provenance')
APPS={'Sonarr':(8989,3),'Radarr':(7878,3),'Prowlarr':(9696,1)}
MAX_ARCHIVE=256*1024**2
MAX_EXPANDED=1536*1024**2
MAX_FILES=10000
class Review(ValueError):pass

def run(args,timeout=20):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout,env={**os.environ,'LC_ALL':'C'})

def properties(unit):
    p=run(['systemctl','show',unit,'-p','LoadState','-p','ActiveState','-p','User','-p','Group','-p','ExecStart'])
    if p.returncode:raise Review('unit_unavailable')
    return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def runtime(app):
    u=properties(app.lower()+'.service')
    if u.get('LoadState')!='loaded' or u.get('ActiveState')!='active':raise Review('application_not_active')
    account=pwd.getpwnam(u.get('User',''))
    if account.pw_uid==0:raise Review('application_account_is_root')
    root=pathlib.Path('/opt/media-apps')/app
    if not stat.S_ISDIR(root.lstat().st_mode):raise Review('unexpected_application_root')
    m=re.search(r'-data=([^ ;]+)',u.get('ExecStart',''))
    if not m or not m.group(1).startswith('/var/lib/'):raise Review('unexpected_data_root')
    config=ET.parse(pathlib.Path(m.group(1))/'config.xml').getroot();port,api=APPS[app]
    base=(config.findtext('UrlBase') or '').rstrip('/')
    if base not in ['', '/'+app.lower()] or config.findtext('Port')!=str(port):raise Review('unexpected_local_api')
    key=config.findtext('ApiKey')
    if not key:raise Review('local_api_unavailable')
    request=urllib.request.Request('http://127.0.0.1:'+str(port)+base+'/api/v'+str(api)+'/system/status',headers={'X-Api-Key':key})
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect).open(request,timeout=10) as response:
        raw=response.read(1048577)
    if len(raw)>1048576:raise Review('local_api_oversize')
    version=json.loads(raw).get('version','')
    if not re.fullmatch(r'\d{1,8}(?:\.\d{1,8}){3}',version):raise Review('unexpected_version')
    return version,account.pw_uid,account.pw_gid,root

def validate_guard(data,uid):
    rows=data.get('nftables',[]);chain=[x['chain'] for x in rows if 'chain' in x]
    if len(chain)!=1 or any(chain[0].get(k)!=v for k,v in {'family':'inet','table':'daemon_media_guard','name':'output','type':'filter','hook':'output','prio':-150,'policy':'accept'}.items()):raise Review('egress_chain_drift')
    sets={x['set']['name']:x['set'] for x in rows if 'set' in x}
    if set(sets)!={'application_uids','online_uids'}:raise Review('egress_set_drift')
    protected=sets['application_uids'].get('elem',[])
    if uid not in protected or not all(type(x) is int and x>0 for x in protected):raise Review('uid_not_protected')
    online=sets['online_uids']
    if online.get('type')!='uid' or online.get('timeout')!=45 or online.get('flags')!=['timeout']:raise Review('online_timeout_drift')
    if any(x.get('elem',{}).get('val') not in protected for x in online.get('elem',[])):raise Review('unprotected_online_uid')
    rules=[]
    for item in rows:
        if 'rule' not in item:continue
        rule=item['rule']
        if rule.get('chain')!='output':raise Review('egress_rule_drift')
        rules.append([x for x in rule['expr'] if 'counter' not in x])
    match=lambda left,right:{'match':{'op':'==','left':left,'right':right}}
    account=match({'meta':{'key':'skuid'}},'@application_uids')
    if len(rules)!=5:raise Review('egress_rule_count')
    try:
        prefixes=rules[0][1]['match']['right']['set']
        networks={str(ipaddress.ip_network(str(x['prefix']['addr'])+'/'+str(x['prefix']['len']),strict=True)) for x in prefixes}
        if networks!={'127.0.0.0/8','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'}:raise Review('egress_private_scope_drift')
        first=[account,match({'payload':{'protocol':'ip','field':'daddr'}},{'set':prefixes}),{'return':None}]
        expected=[first,[account,match({'payload':{'protocol':'ip6','field':'daddr'}},'::1'),{'return':None}],[account,match({'meta':{'key':'nfproto'}},'ipv6'),{'reject':{'type':'icmpv6','expr':'port-unreachable'}}],[match({'meta':{'key':'skuid'}},'@online_uids'),{'return':None}],[account,{'reject':{'type':'icmpx','expr':'port-unreachable'}}]]
        if rules!=expected:raise Review('egress_rule_drift')
    except (KeyError,TypeError,ValueError) as error:
        if isinstance(error,Review):raise
        raise Review('egress_schema_drift') from None
    return True

def guard(uid):
    p=run(['nft','-j','list','table','inet','daemon_media_guard'])
    if p.returncode:raise Review('egress_unavailable')
    return validate_guard(json.loads(p.stdout),uid)

FETCH=r'''
import json,sys,urllib.parse,urllib.request
hosts={'api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}
def check(url):
 p=urllib.parse.urlsplit(url)
 if p.scheme!='https' or p.hostname not in hosts or p.username or p.password or p.port not in [None,443] or p.fragment:raise ValueError('endpoint_rejected')
class Redirect(urllib.request.HTTPRedirectHandler):
 max_redirections=3
 def redirect_request(self,request,fp,code,msg,headers,newurl):
  check(newurl);return super().redirect_request(request,fp,code,msg,headers,newurl)
try:
 url=sys.argv[1];limit=int(sys.argv[2]);check(url);request=urllib.request.Request(url,headers={'Accept':'application/vnd.github+json' if 'api.github.com'==urllib.parse.urlsplit(url).hostname else 'application/octet-stream','User-Agent':'ProjectDAEMON-provenance'})
 with urllib.request.build_opener(urllib.request.ProxyHandler({}),Redirect).open(request,timeout=20) as response:
  total=0
  while True:
   block=response.read(min(1048576,limit+1-total))
   if not block:break
   total+=len(block)
   if total>limit:raise ValueError('response_limit')
   sys.stdout.buffer.write(block)
 sys.stdout.buffer.flush()
except Exception:sys.exit(2)
'''

def fetch(url,path,limit,uid,gid):
    guard(uid)
    def limits():resource.setrlimit(resource.RLIMIT_FSIZE,(limit+1,limit+1))
    with path.open('xb') as output:
        p=subprocess.run(['/usr/bin/python3','-c',FETCH,url,str(limit)],stdout=output,stderr=subprocess.DEVNULL,timeout=180,user=uid,group=gid,extra_groups=[],preexec_fn=limits)
    if p.returncode:raise Review('protected_reference_fetch_unavailable')
    if path.stat().st_size>limit:raise Review('reference_oversize')

def release_asset(app,version,data):
    if data.get('tag_name')!='v'+version or data.get('draft') is not False or data.get('prerelease') is not False:raise Review('release_identity_drift')
    names=[a for a in data.get('assets',[]) if re.fullmatch(re.escape(app)+r'\.(?:main|master)\.'+re.escape(version)+r'\.linux(?:-core)?-x64\.tar\.gz',a.get('name',''))]
    if len(names)!=1:raise Review('release_asset_not_unique')
    asset=names[0];digest=asset.get('digest') or '';size=asset.get('size')
    if not re.fullmatch('sha256:[0-9a-f]{64}',digest):raise Review('publisher_digest_unavailable')
    if type(size) is not int or not 0<size<=MAX_ARCHIVE:raise Review('release_size_rejected')
    url='https://github.com/'+app+'/'+app+'/releases/download/v'+version+'/'+asset['name']
    if asset.get('browser_download_url')!=url:raise Review('release_endpoint_drift')
    return digest.split(':',1)[1],size,url

def identity(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def file_digest(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise Review('nonregular_file')
        if before.st_size>MAX_EXPANDED:raise Review('installed_file_oversize')
        digest=hashlib.file_digest(stream,'sha256').hexdigest();after=os.fstat(stream.fileno())
    if identity(before)!=identity(after) or identity(after)!=identity(path.lstat()):raise Review('file_changed_during_read')
    return digest

def archive_manifest(path,app):
    files={};expanded=0;count=0
    with tarfile.open(path,'r:gz') as archive:
        for entry in archive:
            count+=1
            if count>MAX_FILES:raise Review('archive_entry_limit')
            name=entry.name.rstrip('/');parts=pathlib.PurePosixPath(name).parts
            if len(name)>4096 or not parts or parts[0]!=app or any(x in {'.','..'} for x in name.split('/')) or name.startswith('/') or '\\' in name or '\x00' in name:raise Review('unsafe_archive_path')
            if entry.isdir():continue
            if not entry.isreg() or len(parts)<2:raise Review('unsupported_archive_type')
            relative='/'.join(parts[1:])
            if relative in files:raise Review('duplicate_archive_path')
            expanded+=entry.size
            if entry.size<0 or expanded>MAX_EXPANDED:raise Review('archive_expansion_limit')
            with archive.extractfile(entry) as source:files[relative]=hashlib.file_digest(source,'sha256').hexdigest()
    if not files:raise Review('empty_archive')
    return files

def installed_digest(root,name):
    parts=pathlib.PurePosixPath(name).parts
    if not parts or any(x in {'.','..'} for x in name.split('/')) or name.startswith('/'):
        raise Review('unsafe_installed_path')
    directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            os.close(directory);directory=child
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_EXPANDED:raise Review('unsafe_installed_file')
            digest=hashlib.file_digest(stream,'sha256').hexdigest();after=os.fstat(stream.fileno())
        current=os.stat(parts[-1],dir_fd=directory,follow_symlinks=False)
        if identity(before)!=identity(after) or identity(after)!=identity(current):raise Review('file_changed_during_read')
        return digest
    finally:os.close(directory)

def compare(root,manifest):
    counts={k:0 for k in ['matches','different','missing','unreadable','unexpected']};details=[];seen=set()
    for name,digest in manifest.items():
        path=root/name
        try:
            result='matches' if installed_digest(root,name)==digest else 'different'
        except FileNotFoundError:result='missing'
        except (OSError,Review):result='unreadable'
        counts[result]+=1;details.append({'relative_path':name,'state':result});seen.add(name)
    for directory,dirs,files in os.walk(root,followlinks=False):
        for name in list(dirs):
            p=pathlib.Path(directory)/name
            if p.is_symlink():dirs.remove(name);files.append(name)
        for name in files:
            relative=str((pathlib.Path(directory)/name).relative_to(root))
            if relative not in seen:counts['unexpected']+=1;details.append({'relative_path':relative,'state':'unexpected'})
            if len(details)>MAX_FILES*2:raise Review('installed_tree_limit')
    return counts,details

def scan(path):
    memory=dict(x.split(':',1) for x in pathlib.Path('/proc/meminfo').read_text().splitlines())
    if int(memory['MemAvailable'].split()[0])*1024<2560*1024**2 or shutil.disk_usage(ROOT).free<4*1024**3:raise Review('resource_capacity_unavailable')
    p=run(['clamscan','--version']);parts=p.stdout.strip().split('/')
    try:date=datetime.datetime.strptime(parts[2],'%a %b %d %H:%M:%S %Y');age=(datetime.datetime.now()-date).total_seconds()
    except (IndexError,ValueError):raise Review('antivirus_signature_age_unknown') from None
    if p.returncode or not 0<=age<=48*3600:raise Review('antivirus_signatures_stale')
    p=run(['clamscan','--alert-exceeds-max=yes','--alert-encrypted=yes','--max-filesize=256M','--max-scansize=1536M','--max-files=10000','--max-recursion=16','--max-scantime=300000','--no-summary',str(path)],timeout=360)
    if p.returncode!=0:
        log=ROOT/(path.stem+'.antivirus-failure.log');log.write_text((p.stdout+p.stderr)[-65536:]);log.chmod(0o600)
        raise Review('antivirus_detection_or_incomplete_scan')
    return age

def atomic(path,value):
    temp=path.with_suffix('.pending');temp.write_text(json.dumps(value));temp.chmod(0o600);os.replace(temp,path)

def audit(app):
    version,uid,gid,root=runtime(app);baseline=pathlib.Path('/var/lib/aide/aide.daemon.db.gz');baseline_before=file_digest(baseline);stage=ROOT/'scratch';stage.mkdir(mode=0o700,exist_ok=True)
    metadata=stage/(app+'.json');partial=stage/(app+'.partial')
    for p in [metadata,partial]:
        if p.exists():
            if p.is_symlink() or p.stat().st_uid!=0 or not p.is_file():raise Review('unsafe_private_scratch')
            p.unlink()
    fetch('https://api.github.com/repos/'+app+'/'+app+'/releases/tags/v'+version,metadata,4*1024**2,uid,gid)
    digest,size,url=release_asset(app,version,json.loads(metadata.read_text()));cache=ROOT/'cache';cache.mkdir(mode=0o700,exist_ok=True);artifact=cache/(digest+'.tar.gz')
    if not artifact.exists():
        if sum(x.stat().st_size for x in cache.iterdir())+size>2*1024**3:raise Review('reference_cache_budget')
        fetch(url,partial,size,uid,gid)
        if partial.stat().st_size!=size or file_digest(partial)!=digest:raise Review('publisher_digest_mismatch')
        os.replace(partial,artifact)
    if artifact.is_symlink() or artifact.stat().st_uid!=0 or artifact.stat().st_mode&0o022 or artifact.stat().st_size!=size or file_digest(artifact)!=digest:raise Review('cached_reference_mismatch')
    age=scan(artifact);before=identity(artifact.stat());manifest=archive_manifest(artifact,app);counts,details=compare(root,manifest)
    if identity(artifact.stat())!=before or runtime(app)[0]!=version:raise Review('version_or_artifact_changed_during_audit')
    if file_digest(baseline)!=baseline_before:raise Review('baseline_changed_during_audit')
    aide=json.loads(pathlib.Path('/var/lib/daemon/integrity/triage-details.json').read_text());matched={str(root/x['relative_path']) for x in details if x['state']=='matches'}
    attributed=sum(x['path'] in matched and x['classification']=='unowned_or_multiple_owners' for x in aide['entries'])
    result={'app':app,'version_components':[int(x) for x in version.split('.')],'observed_at':time.time(),'state':'matches_reference' if not sum(v for k,v in counts.items() if k!='matches') else 'review_required','counts':counts,'aide_paths_matching_reference':attributed,'publisher_sha256':digest,'reference_antivirus_passed':True,'signature_age_seconds':age,'baseline_changed':False}
    atomic(ROOT/(app+'-details.json'),{'summary':result,'files':details});atomic(ROOT/(app+'-current.json'),result);return result

def prune_cache():
    cache=ROOT/'cache'
    if not cache.exists():return 0
    pinned=set()
    for app in APPS:
        for suffix in ['-current.json','-details.json']:
            p=ROOT/(app+suffix)
            if p.is_file():
                data=json.loads(p.read_text());digest=data.get('summary',data).get('publisher_sha256')
                if isinstance(digest,str):pinned.add(digest)
    removed=0
    for p in cache.iterdir():
        s=p.lstat()
        if not re.fullmatch('[0-9a-f]{64}\\.tar\\.gz',p.name) or not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_nlink!=1 or s.st_mode&0o022:
            raise Review('unsafe_reference_cache_entry')
        if p.name[:64] not in pinned and time.time()-s.st_mtime>7*86400:
            p.unlink();removed+=1
    return removed

def main():
    p=argparse.ArgumentParser();p.add_argument('--app',choices=APPS);args=p.parse_args();os.umask(0o077)
    if os.geteuid()!=0:raise Review('root_required')
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=ROOT.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or stat.S_IMODE(s.st_mode)!=0o700:raise Review('unsafe_state_root')
    with (ROOT/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        prune_cache()
        for app in [args.app] if args.app else APPS:
            try:result=audit(app)
            except Exception as error:
                reason=str(error) if isinstance(error,Review) else type(error).__name__
                result={'app':app,'observed_at':time.time(),'state':'unavailable','reason':reason,'baseline_accepted':False};atomic(ROOT/(app+'-current.json'),result)
            print(json.dumps(result),flush=True)
        results=[]
        for app in APPS:
            p=ROOT/(app+'-current.json')
            results.append(json.loads(p.read_text()) if p.exists() else {'app':app,'state':'unavailable','reason':'not_yet_observed','observed_at':0})
        atomic(ROOT/'current.json',{'schema_version':1,'observed_at':time.time(),'apps':results,'cache_retention_days':7,'cache_budget_bytes':2*1024**3,'baseline_accepted':False})
        prune_cache()
if __name__=='__main__':main()
