"""Read-only native context for AIDE findings; never accepts an integrity baseline.

Only aggregate counts and fixed check labels leave the private triage file.
Configuration conformance is evidence, not proof that a change was authorized.
"""
import collections,errno,os,pathlib,shutil,stat,subprocess,time
CLASSIFICATIONS=frozenset({'unowned_or_multiple_owners','generated_package_file_review','metadata_or_nonregular_review','unhashed_package_file_review','removed_package_path_review','rpm_content_match','rpm_content_difference','unsupported_digest','nonregular','changed_during_read','unreadable_or_missing'})
CATEGORIES=('package_matches','package_configuration_differences','generated_policy_differences','generated_conversion_cache_differences','other_package_differences','unowned_present','unowned_missing','metadata_review','generated_review','other_review')
METADATA=('world_writable_regular_files','unowned_privileged_regular_files','unowned_capability_files','unexpected_missing_paths','metadata_unavailable')
CHECK_IDS=frozenset({'selinux','nginx','accounts','groups'})
POLICY_FILES=frozenset({'/etc/selinux/targeted/contexts/files/file_contexts','/etc/selinux/targeted/contexts/files/file_contexts.homedirs','/etc/selinux/targeted/policy/policy.35'})

def metadata(path):
    s=os.lstat(path)
    caps=False
    if stat.S_ISREG(s.st_mode):
        try:caps=bool(os.getxattr(path,'security.capability',follow_symlinks=False))
        except OSError as error:
            if error.errno not in {errno.ENODATA,errno.ENOTSUP}:raise
    return {'mode':s.st_mode,'capabilities':caps}

def summarize(rows,inspect=metadata):
    if not isinstance(rows,list) or len(rows)>20000:raise ValueError('Invalid bounded integrity inventory')
    counts=collections.Counter({k:0 for k in CATEGORIES});risks=collections.Counter({k:0 for k in METADATA})
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Invalid integrity entry')
        path=row.get('path');kind=row.get('classification');change=row.get('aide_change')
        if not isinstance(path,str) or not path.startswith('/') or len(path)>4096 or '\x00' in path:raise ValueError('Invalid integrity path')
        if kind not in CLASSIFICATIONS or change not in {'added','changed','removed'}:raise ValueError('Unknown integrity schema')
        missing=False
        try:info=inspect(path)
        except FileNotFoundError:missing=True;info=None
        except OSError:
            risks['metadata_unavailable']+=1;info=None
        if missing and change!='removed':risks['unexpected_missing_paths']+=1
        if info is not None:
            if not isinstance(info,dict) or not isinstance(info.get('capabilities'),bool):raise ValueError('Invalid capability evidence')
            mode=info['mode']
            if not isinstance(mode,int) or isinstance(mode,bool):raise ValueError('Invalid file metadata')
            if stat.S_ISREG(mode):
                risks['world_writable_regular_files']+=int(bool(mode&0o002))
                if kind=='unowned_or_multiple_owners':
                    risks['unowned_privileged_regular_files']+=int(bool(mode&0o6000))
                    risks['unowned_capability_files']+=int(info.get('capabilities') is True)
        if kind=='rpm_content_match':category='package_matches'
        elif kind=='rpm_content_difference':
            if row.get('config') is True:category='package_configuration_differences'
            elif path in POLICY_FILES:category='generated_policy_differences'
            elif path=='/usr/lib64/gconv/gconv-modules.cache':category='generated_conversion_cache_differences'
            else:category='other_package_differences'
        elif kind=='unowned_or_multiple_owners':category='unowned_present' if info is not None else 'unowned_missing' if missing else 'other_review'
        elif kind=='generated_package_file_review':category='generated_review'
        elif kind=='metadata_or_nonregular_review':category='metadata_review'
        else:category='other_review'
        counts[category]+=1
    return {'categories':dict(counts),'metadata':dict(risks),'entries':len(rows)}

def classify_account_check(returncode,text):
    lines=[s for s in text.splitlines() if s.strip()]
    if returncode==0:return 'pass',0
    missing=sum('directory' in s and 'does not exist' in s for s in lines)
    summary=sum('no changes' in s.lower() for s in lines)
    if returncode==2 and missing>0 and missing+summary==len(lines):return 'warning',missing
    return 'fail',len(lines) or 1

def account_structure(text):
    if not isinstance(text,str) or len(text)>1048576:raise ValueError('Account metadata unavailable')
    seen=set();bad=0;root=0
    for line in text.splitlines():
        if not line or line.startswith('#'):continue
        fields=line.split(':')
        if len(fields)!=7 or not fields[2].isdigit() or not fields[3].isdigit():bad+=1;continue
        uid=int(fields[2]);bad+=int(uid in seen or uid>4294967294);seen.add(uid)
        if uid==0:
            root+=int(fields[0]=='root');bad+=int(fields[0]!='root')
    return bad+int(root!=1)

def account_text():
    p=pathlib.Path('/etc/passwd');st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>1048576:raise ValueError('Unsafe account metadata source')
    return p.read_text()

def command(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=15,env={**os.environ,'LC_ALL':'C'})
    return p.returncode,p.stdout+p.stderr

def native_checks(run=command,which=shutil.which,read_accounts=account_text):
    checks=[]
    for key,name,args in [('selinux','getenforce',[]),('nginx','nginx',['-t']),('accounts','pwck',['-r']),('groups','grpck',['-r'])]:
        exe=which(name)
        if not exe:
            checks.append({'id':key,'state':'not_applicable' if key=='nginx' else 'unavailable','warning_count':0});continue
        if key=='nginx':
            checks.append({'id':key,'state':'observer_required','warning_count':0});continue
        try:
            rc,text=run([exe]+args)
            if key=='selinux':state='pass' if rc==0 and text.strip()=='Enforcing' else 'fail';count=0 if state=='pass' else 1
            elif key=='accounts':
                state,count=classify_account_check(rc,text);problems=account_structure(read_accounts())
                if problems:state='fail';count+=problems
            else:state='pass' if rc==0 else 'fail';count=0 if rc==0 else 1
        except (OSError,ValueError,subprocess.TimeoutExpired):state,count='unavailable',0
        checks.append({'id':key,'state':state,'warning_count':count})
    return checks

def enrich(rows,inspect=metadata,checks=None):
    out=summarize(rows,inspect)
    checks=native_checks() if checks is None else checks
    if not isinstance(checks,list) or not all(isinstance(r,dict) for r in checks) or {r.get('id') for r in checks}!=CHECK_IDS or len(checks)!=len(CHECK_IDS):raise ValueError('Native check inventory differs')
    if any(r.get('state') not in {'pass','warning','fail','unavailable','not_applicable','observer_required'} or not isinstance(r.get('warning_count'),int) or isinstance(r.get('warning_count'),bool) or not 0<=r['warning_count']<=20000 for r in checks):raise ValueError('Invalid native result')
    if any(r['state'] in {'not_applicable','observer_required'} and r['id']!='nginx' for r in checks):raise ValueError('Required native check cannot be skipped')
    checks=[{k:r[k] for k in ['id','state','warning_count']} for r in checks]
    out.update(schema_version=1,observed_at=time.time(),checks=checks,baseline_changed=False,state='review_required',metadata_risk_count=sum(out['metadata'][k] for k in METADATA[:3]),native_failure_count=sum(r['state'] in ['fail','unavailable'] for r in checks),limit='The management probe completes nginx validation outside this read-only worker. Native checks validate current configuration only. Package matches refer to the installed RPM database. Generated-file classification does not authorize changes, attest third-party origins or accept an AIDE baseline.')
    return out
