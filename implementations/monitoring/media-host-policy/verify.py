"""Read-only evidence for the published media-host policy. No baseline acceptance."""
import argparse,grp,hashlib,json,os,pathlib,pwd,stat,subprocess,time
MODULES=('l2tp_eth','l2tp_ip','l2tp_ip6','l2tp_netlink','l2tp_ppp','sctp','sctp_diag','tipc_diag')
class Review(ValueError):pass

def protected(path):
    path=pathlib.Path(path)
    for parent in path.parents:
        s=parent.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise Review('unsafe_parent')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_nlink!=1 or s.st_mode&0o022 or s.st_size>32768:raise Review('unsafe_file')
        raw=f.read(32769);after=os.fstat(f.fileno())
    ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    if len(raw)>32768 or ident(s)!=ident(after) or ident(after)!=ident(path.lstat()):raise Review('changed_during_read')
    return raw,s

def validate_manifest(d):
    expected={'/etc/audit/rules.d/65-daemon-privilege-module.rules','/etc/tmpfiles.d/daemon-rpcbind-state.conf','/etc/freshclam.conf'}|{'/etc/modprobe.d/'+x+'-blacklist.conf' for x in MODULES}
    if not isinstance(d,dict) or set(d)!={'schema_version','files'} or d['schema_version']!=1 or not isinstance(d['files'],list) or len(d['files'])!=11:raise Review('manifest_schema')
    seen=set()
    for r in d['files']:
        if set(r)!=({'path','source','sha256','mode','equivalence'} if r.get('path')=='/etc/freshclam.conf' else {'path','source','sha256','mode'}) or r['path'] not in expected or r['path'] in seen or r['source']!='policy/'+r['path'].removeprefix('/') or r['mode'] not in [384,420] or not isinstance(r['sha256'],str) or len(r['sha256'])!=64 or any(x not in '0123456789abcdef' for x in r['sha256']):raise Review('manifest_entry')
        if r['path']=='/etc/freshclam.conf' and r.get('equivalence')!='freshclam_active_directives':raise Review('configuration_equivalence_schema')
        seen.add(r['path'])
    if seen!=expected:raise Review('manifest_scope')
    return d['files']

def verify_files(root,manifest,reader=protected):
    rows=validate_manifest(manifest);count=0;semantic=0
    if not pathlib.Path(root).is_absolute():raise Review('root_not_absolute')
    for r in rows:
        raw,s=reader(pathlib.Path(root)/r['path'].removeprefix('/'))
        if stat.S_IMODE(s.st_mode)!=r['mode']:raise Review('source_or_mode_difference')
        if r.get('equivalence')=='freshclam_active_directives':
            active=[line.strip() for line in raw.decode('utf-8','strict').splitlines() if line.strip() and not line.strip().startswith('#')]
            if active!=['DatabaseMirror database.clamav.net','Checks 12']:raise Review('active_configuration_difference')
            semantic+=1
        else:
            if hashlib.sha256(raw).hexdigest()!=r['sha256']:raise Review('source_or_mode_difference')
            count+=1
    return {'state':'passed','exact_files':count,'active_configuration_equivalents':semantic,'native_policy_changed':False,'historical_changes_approved':False}

def native_checks(runner=None,loaded_reader=None):
    if runner is None:runner=lambda a:subprocess.run(a,capture_output=True,text=True,timeout=15,env={**os.environ,'LC_ALL':'C'})
    if loaded_reader is None:loaded_reader=lambda:pathlib.Path('/proc/modules').read_text()
    q=runner(['modprobe','--showconfig'])
    if q.returncode:raise Review('module_policy_unavailable')
    lines=[x.split() for x in q.stdout.splitlines()];blacklisted=sum(['blacklist',m] in lines for m in MODULES)
    if blacklisted!=len(MODULES):raise Review('autoload_policy_difference')
    loaded={x.split()[0] for x in loaded_reader().splitlines() if x.split()}
    if loaded&set(MODULES):raise Review('blacklisted_module_loaded')
    q=runner(['augenrules','--check'])
    if q.returncode or 'No change' not in q.stdout+q.stderr:raise Review('compiled_audit_policy_difference')
    q=runner(['auditctl','-s']);status=dict(x.split(None,1) for x in q.stdout.splitlines() if len(x.split(None,1))==2)
    if q.returncode or status.get('enabled') not in ['1','2']:raise Review('kernel_audit_unavailable')
    q=runner(['getenforce'])
    if q.returncode or q.stdout.strip()!='Enforcing':raise Review('selinux_not_enforcing')
    return {'state':'passed','autoload_blacklists':blacklisted,'listed_modules_loaded':0,'compiled_audit_policy_current':True,'kernel_audit_enabled':True,'selinux_enforcing':True,'explicit_root_module_loading_prevented':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default='/');p.add_argument('--native-checks',action='store_true');a=p.parse_args()
    out={'observed_at':time.time(),'production_changes':False,'baseline_accepted':False,'state':'review_required'}
    try:
        d=json.loads(pathlib.Path(__file__).with_name('MANIFEST.json').read_text());out['files']=verify_files(a.root,d)
        if a.native_checks:
            if pathlib.Path(a.root)!=pathlib.Path('/'):raise Review('native_checks_require_actual_root')
            out['native']=native_checks()
        out['state']='passed'
    except Exception as e:out['reason']=str(e) if isinstance(e,Review) else 'evidence_unavailable'
    print(json.dumps(out));return 0 if out['state']=='passed' else 2
if __name__=='__main__':raise SystemExit(main())
