# Functions embedded into the existing read-only management probe.
import math

def provenance_evidence(value,now):
    try:
        if value.get('schema_version')!=1 or value.get('baseline_accepted') is not False:raise ValueError()
        stamp=value['observed_at'];valid_stamp=lambda n:type(n) in [int,float] and math.isfinite(n) and 0<=now-n<=36*3600
        if not valid_stamp(stamp):raise ValueError()
        apps=value['apps']
        if not isinstance(apps,list) or len(apps)!=3 or {r.get('app') for r in apps}!={'Sonarr','Radarr','Prowlarr'}:raise ValueError()
        out=[]
        for row in apps:
            app=row['app'];at=row.get('observed_at');state=row.get('state')
            if not valid_stamp(at) or state=='unavailable':out.append({'app':app,'available':False,'state':'unavailable'});continue
            if state not in ['matches_reference','review_required']:raise ValueError()
            counts=row['counts'];keys={'matches','different','missing','unreadable','unexpected'}
            if set(counts)!=keys or any(type(v) is not int or not 0<=v<=20000 for v in counts.values()):raise ValueError()
            version=row['version_components']
            if not isinstance(version,list) or len(version)!=4 or any(type(v) is not int or not 0<=v<100000000 for v in version):raise ValueError()
            if row.get('reference_antivirus_passed') is not True or row.get('baseline_changed') is not False:raise ValueError()
            if type(row.get('signature_age_seconds')) not in [int,float] or not math.isfinite(row['signature_age_seconds']) or not 0<=row['signature_age_seconds']<=48*3600:raise ValueError()
            matched=row['aide_paths_matching_reference']
            if type(matched) is not int or not 0<=matched<=counts['matches']:raise ValueError()
            clean=not sum(v for k,v in counts.items() if k!='matches')
            if (state=='matches_reference')!=clean:raise ValueError()
            out.append({'app':app,'available':True,'observed_at':at,'state':state,'version_components':version,'counts':counts,'aide_paths_matching_reference':matched,'reference_antivirus_passed':True,'baseline_changed':False})
        return {'available':all(x['available'] for x in out),'observed_at':stamp,'apps':out,'baseline_accepted':False}
    except (KeyError,TypeError,ValueError,OverflowError,AttributeError):return {'available':False,'apps':[],'baseline_accepted':False}
