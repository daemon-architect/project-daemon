"""Read-only AIDE/RPM attribution. Never changes a baseline or monitored file."""
import collections, datetime, hashlib, json, os, pathlib, re, stat, time
import sys
sys.path.insert(0,'/usr/local/lib/daemon')
from integrity_validation import enrich
ROOT=pathlib.Path('/var/lib/daemon/integrity')
ALGORITHMS={8:'sha256',9:'sha384',10:'sha512'}
def parse_report(text):
    entries={};section=None
    for line in text.splitlines():
        if line in ('Added entries:','Removed entries:','Changed entries:'):
            section=line.split()[0].lower();continue
        if line.startswith('Detailed information'):break
        if section:
            match=re.match(r'^[a-z?][^:]*: (/.*)$',line)
            if match:entries[match.group(1)]=section
    expected=[int(x) for x in re.findall(r'^\s*(?:Added|Removed|Changed) entries:\s+(\d+)\s*$',text,re.M)]
    if expected and sum(expected)!=len(entries):raise ValueError('Integrity parser count mismatch')
    return entries

def digest_matches(path,expected,algorithm):
    if algorithm not in ALGORITHMS:return 'unsupported_digest'
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):return 'nonregular'
            h=hashlib.new(ALGORITHMS[algorithm])
            while True:
                block=stream.read(1024*1024)
                if not block:break
                h.update(block)
            after=os.fstat(stream.fileno());current=os.stat(path,follow_symlinks=False)
            identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            if identity(before)!=identity(after) or identity(after)!=identity(current):return 'changed_during_read'
        return 'rpm_content_match' if h.hexdigest()==expected else 'rpm_content_difference'
    except OSError:return 'unreadable_or_missing'

def main():
    import rpm
    os.umask(0o077)
    reports=sorted(p for p in ROOT.glob('*.log') if re.fullmatch(r'\d{8}T\d{6}Z.log',p.name))
    if not reports:raise RuntimeError('No timestamped AIDE report')
    report=reports[-1];text=report.read_text(errors='replace');entries=parse_report(text)
    if not entries and 'AIDE found NO differences' not in text:raise RuntimeError('Unrecognized or empty integrity result')
    owners={}
    for h in rpm.TransactionSet().dbMatch():
        names=h[rpm.RPMTAG_FILENAMES];digests=h[rpm.RPMTAG_FILEDIGESTS];modes=h[rpm.RPMTAG_FILEMODES];flags=h[rpm.RPMTAG_FILEFLAGS]
        for name,digest,mode,flag in zip(names,digests,modes,flags):
            if name in entries:owners.setdefault(name,[]).append({'package':str(h['name']),'digest':digest,'mode':mode,'config':bool(flag&rpm.RPMFILE_CONFIG),'algorithm':h[rpm.RPMTAG_FILEDIGESTALGO],'ghost':bool(flag&rpm.RPMFILE_GHOST)})
    details=[]
    for name,change in entries.items():
        matches=owners.get(name,[]);row={'path':name,'aide_change':change}
        if len(matches)!=1:row['classification']='unowned_or_multiple_owners'
        else:
            owner=matches[0];row.update(package=owner['package'],config=owner['config'])
            if owner['ghost']:row['classification']='generated_package_file_review'
            elif not stat.S_ISREG(owner['mode']):row['classification']='metadata_or_nonregular_review'
            elif not owner['digest']:row['classification']='unhashed_package_file_review'
            elif change=='removed':row['classification']='removed_package_path_review'
            else:row['classification']=digest_matches(name,owner['digest'],owner['algorithm'])
        details.append(row)
    report_age=time.time()-datetime.datetime.strptime(report.stem,'%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc).timestamp()
    counts=dict(collections.Counter(x['classification'] for x in details))
    out={'observed_at':time.time(),'report_date':report.stem,'report_age_seconds':report_age,'entries':len(entries),'counts':counts,'baseline_changed':False,'status':'source_stale' if not 0<=report_age<=36*3600 else ('review_required' if entries else 'no_differences'),'limit':'RPM database content matches attribute file bytes only; metadata, package database authenticity, removals and authorized local changes still require evidence. No automatic baseline acceptance.'}
    out['validation']=enrich(details)
    from provenance_context import collect
    out['validation']['provenance_context']=collect(details)
    from configuration_validation import collect as configuration_collect
    out['validation']['configuration_validation']=configuration_collect(details)
    from trust_policy import configured as trust_collect
    out['validation']['trust_policy']=trust_collect(details,report.stem)
    for name,value in [('triage-details.json',{'summary':out,'entries':details}),('triage-current.json',out)]:
        p=ROOT/name;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value));tmp.chmod(0o600);os.replace(tmp,p)
    print(json.dumps(out))
if __name__=='__main__':main()
