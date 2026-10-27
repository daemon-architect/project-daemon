#!/usr/bin/env python3
"""Inspect or update only the existing RelayX health event body over pinned SSH."""
import argparse,hashlib,json,os,pathlib,re,subprocess,time
NAME='daemon-relayx-health'
CANDIDATE_SHA='a83e8ebfd9e78819a1e624246125675fbe52089dc2c7fa59724f55365812e70b'

def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def quote(text):return '"'+text.replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('\n','\\n').replace('\r','\\r')+'"'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config',type=pathlib.Path);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',type=pathlib.Path);a=p.parse_args()
    assert not a.config.is_symlink();assert a.config.stat().st_mode & 0o077 == 0,'Configuration must be mode 0600'
    cfg=json.loads(a.config.read_text());assert set(cfg)=={'target','identity_file','known_hosts_file','expected_source_sha256','checkpoint_directory'}
    assert re.fullmatch(r'[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+',cfg['target']),'Use a fixed user and verified management host'
    assert re.fullmatch('[a-f0-9]{64}',cfg['expected_source_sha256'])
    for key in ['identity_file','known_hosts_file','checkpoint_directory']:assert pathlib.Path(cfg[key]).is_absolute()
    source=(pathlib.Path(__file__).resolve().parent/'observer-v2.rsc').read_text();assert sha(source)==CANDIDATE_SHA,'Candidate source changed; review first'
    ssh=['ssh','-F','/dev/null','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','IdentitiesOnly=yes','-o','ConnectTimeout=8','-o','UserKnownHostsFile='+cfg['known_hosts_file'],'-i',cfg['identity_file'],cfg['target']]
    def call(command):
        v=subprocess.run(ssh+[command],capture_output=True,text=True,timeout=35)
        if v.returncode:raise RuntimeError('Pinned switch transport failed; inspect protected local diagnostics')
        return v.stdout.strip()
    def rows(path):return json.loads(call(':put [:serialize to=json ['+path+' print as-value]]'))
    def current():
        values=[v for v in rows('/system scheduler') if v['name']==NAME];assert len(values)==1,'Requires exactly one existing native scheduler';return values[0]
    def stable(v):return {k:x for k,x in v.items() if k not in ['on-event','run-count','next-run']}
    def invariants():
        fields={'/interface bonding':['name','mode','slaves','disabled','lacp-rate','min-links','transmit-hash-policy'],'/interface bridge port':['interface','bridge','pvid','frame-types','ingress-filtering','hw','disabled'],'/interface bridge vlan':['bridge','vlan-ids','tagged','untagged','disabled'],'/ip firewall filter':None,'/ip service':None}
        result={}
        for path,keys in fields.items():
            values=[v for v in rows(path) if not v.get('dynamic')]
            result[path]=[{k:x for k,x in v.items() if k in keys} for v in values] if keys else values
        return result
    if a.rollback:
        cp=a.rollback
        assert not cp.is_symlink() and cp.stat().st_mode & 0o077 == 0 and cp.stat().st_uid==os.geteuid()
        saved=json.loads(cp.read_text());assert saved['target']==cfg['target'] and saved['candidate_sha256']==CANDIDATE_SHA
        before=current();restore=saved['scheduler']['on-event']
        assert stable(before)==stable(saved['scheduler']),'Scheduler settings changed after deployment'
        assert sha(before['on-event'])==CANDIDATE_SHA,'Current source changed; review before rollback'
        assert call('{ :local candidate [:parse '+quote(restore)+']; :put "PARSE_OK"; }')=='PARSE_OK'
        if not a.apply:
            print(json.dumps({'state':'ROLLBACK_PREVIEW','restore_sha256':sha(restore),'changed':False}));return
        assert call('/system scheduler set [find where name='+quote(NAME)+'] on-event='+quote(restore))==''
        after=current();assert sha(after['on-event'])==sha(restore) and stable(before)==stable(after)
        print(json.dumps({'state':'RESTORED','source_sha256':sha(restore),'indexing_reacceptance':'PENDING'}));return
    before=current();old=before['on-event'];assert sha(old)==cfg['expected_source_sha256'],'Live baseline changed; review first';assert before.get('interval')=='00:05:00' and not before.get('disabled')
    assert call('{ :local candidate [:parse '+quote(source)+']; :put "PARSE_OK"; }')=='PARSE_OK','Native parser rejected candidate'
    if not a.apply or old==source:
        print(json.dumps({'state':'ALREADY_CURRENT' if old==source else 'PREVIEW','source_sha256':sha(old),'candidate_sha256':sha(source),'native_parse':'PASS','changed':False}));return
    cp=pathlib.Path(cfg['checkpoint_directory'])/str(time.time_ns());cp.mkdir(parents=True,mode=0o700);cp.chmod(0o700)
    snapshot={'target':cfg['target'],'scheduler':before,'invariants':invariants(),'candidate_sha256':sha(source)}
    q=cp/'checkpoint.json';fd=os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as stream:json.dump(snapshot,stream,indent=2);stream.flush();os.fsync(stream.fileno())
    assert sha(current()['on-event'])==sha(old),'Concurrent scheduler change'
    try:
        assert call('/system scheduler set [find where name='+quote(NAME)+'] on-event='+quote(source))==''
        after=current();assert after['on-event']==source and stable(before)==stable(after)
        assert invariants()==snapshot['invariants'],'Forwarding or management configuration changed concurrently'
    except Exception:
        if current()['on-event']==source:
            assert call('/system scheduler set [find where name='+quote(NAME)+'] on-event='+quote(old))==''
        raise
    print(json.dumps({'state':'APPLIED','source_sha256':sha(source),'checkpoint':str(cp),'interval_unchanged':True,'management_and_forwarding_unchanged':True,'execution_or_indexing_acceptance':'PENDING'}))
if __name__=='__main__':main()
