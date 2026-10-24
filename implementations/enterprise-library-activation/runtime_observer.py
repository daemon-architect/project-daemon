"""Extend the existing update observer; no new timer, privileges, repair or reboot action."""
import ast,json,pathlib,time
PROBE_PATH=pathlib.Path('/usr/local/libexec/daemon-library-activation-probe.py')
ASSESSOR=pathlib.Path('/usr/local/sbin/daemon-enterprise-vulnerability-monitor')
EXPECTED={'CTRL-01','FORGE-01','DAEMON-GIT-01','DAEMON-OPS-01','DAEMON-LOG-01','DAEMON-MON-01','DAEMON-CA-ISSUING','PLEX-01','MEDIA-OPS-01','MEDIA-DOWNLOAD-01','ARGUS-01'}

def targets(source):
    tree=ast.parse(source)
    values=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TARGETS' for t in n.targets)]
    assert len(values)==1
    rows=values[0]
    assert len(rows)==len(EXPECTED) and {r[0] for r in rows}==EXPECTED
    assert all(len(r)==3 and r[2] in (None,540,541) for r in rows)
    return rows

def observe(remote,forge_address):
    probe=PROBE_PATH.read_text()
    result={'observed_at':time.time(),'hosts':[],'scope':'Same eleven Enterprise Linux targets as the passive package assessor; replaced Brotli/Unbound library mappings only'}
    rows=targets(ASSESSOR.read_text())
    assert next(x[1] for x in rows if x[0]=='FORGE-01')==forge_address
    deadline=time.monotonic()+90
    for name,address,vmid in rows:
        try:
            assert time.monotonic()<deadline,'Runtime audit deadline exhausted'
            code=probe
            if vmid:
                code="import json,subprocess; p=subprocess.run(['qm','guest','exec',"+repr(str(vmid))+",'--timeout','20','--','python3','-c',"+repr(probe)+"],capture_output=True,text=True,timeout=30); assert p.returncode==0; d=json.loads(p.stdout); assert d.get('exitcode')==0; print(d['out-data'])"
            row=remote(address,code,min(25,max(1,int(deadline-time.monotonic()))))
            assert 0<=time.time()-row['observed_at']<90
            row['name']=name;result['hosts'].append(row)
        except Exception as e:result['hosts'].append({'name':name,'state':'unavailable','error_type':type(e).__name__})
    return result

def notices(result,now):
    if not result or not 0<=now-result.get('observed_at',0)<1800:
        return ['Runtime library activation evidence is unavailable or stale; patch installation alone is not activation proof.']
    out=[]
    for row in result.get('hosts',[]):
        if row['state'] in ('unavailable','incomplete'):
            out.append(row['name']+': runtime library activation observation is incomplete; no clean result inferred.')
        elif row.get('affected_processes',0):
            out.append(row['name']+': '+str(row['affected_processes'])+' processes retain replaced security libraries. Plan service restart or VM-process maintenance; no automatic restart is performed.')
    return out
