"""Build and validate a native file-only reconciliation on a prepared SO host."""
import copy,re,posixpath
REQUISITES={'require','require_in','require_any','watch','watch_in','watch_any','listen','listen_in','onchanges','onchanges_in','onchanges_any','onfail','onfail_in','onfail_any','prereq','prereq_in','use','use_in'}
def build_high(low):
    if not isinstance(low,list):raise ValueError('Native lowstate list missing')
    high={};provenance=[]
    for index,item in enumerate(low):
        if not isinstance(item,dict) or item.get('state')!='file' or item.get('fun') not in ['recurse','managed','directory']:continue
        name=item.get('name')
        if not isinstance(name,str) or not (posixpath.normpath(name)=='/usr/sbin' or posixpath.normpath(name).startswith('/usr/sbin/')):continue
        if item.get('user') not in [0,'root'] or item.get('group') not in [0,'root']:raise ValueError('Native renderer did not enforce ownership')
        if item.get('clean') or any(item.get(k) for k in ['onlyif','unless','check_cmd','force_symlinks']):raise ValueError('Unexpected mutation or command gate in ownership subset')
        sources=item.get('source');sources=sources if isinstance(sources,list) else [sources]
        if item['fun']=='directory':sources=[]
        elif not sources or not all(isinstance(s,str) and re.fullmatch(r'salt://[A-Za-z0-9_./-]+',s) and '..' not in s[7:].split('/') for s in sources):raise ValueError('Unreviewed native source')
        ident=item.get('__id__')
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+',ident):raise ValueError('Unreviewed native state identity')
        ident='daemon_ownership__'+ident+'__'+str(index)
        if ident in high:raise ValueError('Duplicate native ownership state')
        arguments=[{k:copy.deepcopy(v)} for k,v in item.items() if not k.startswith('__') and k not in {'state','fun','order','show_changes'}|REQUISITES]
        arguments += [{'order':index},{'show_changes':False}]
        # Preserve one source order and existing file modes. The separate native
        # test must prove content is already current before any metadata apply.
        high[ident]={'file':[item['fun']]+arguments};provenance.append({'state':ident,'native_sls':item.get('__sls__'),'source_count':len(sources)})
    if not 1<=len(high)<=128:raise ValueError('Unexpected ownership-state count')
    return high,provenance

def metadata_only(changes):
    paths=set()
    def walk(value):
        if not isinstance(value,dict):raise ValueError('Unrecognized native change shape')
        for key,item in value.items():
            if key in {'user','group','uid','gid'}:
                if isinstance(item,bool) or item not in (0,'root'):raise ValueError('Ownership change is not to root')
            elif isinstance(key,str) and (key=='/usr/sbin' or key.startswith('/usr/sbin/')):
                if not isinstance(item,dict):raise ValueError('Unexpected non-metadata administrative change')
                paths.add(key);walk(item)
            else:raise ValueError('Content, deletion, mode or unrecognized change requires review')
    walk(changes);return paths

def validate_results(results,expected,applied=False):
    if not isinstance(results,dict) or len(results)!=expected:raise ValueError('Incomplete native ownership result')
    paths=set()
    for key,value in results.items():
        if not key.startswith('file_|-daemon_ownership__') or not isinstance(value,dict):raise ValueError('Non-file operation in native result')
        name=posixpath.normpath(value.get('name',''))
        if not (name=='/usr/sbin' or name.startswith('/usr/sbin/')) or key.rsplit('_|-',1)[-1] not in ['recurse','managed','directory']:raise ValueError('Unexpected native target')
        if value.get('result') is False or (applied and value.get('result') is not True):raise ValueError('Native ownership state failed')
        changes=value.get('changes') or {};paths.update(metadata_only(changes))
        if changes:paths.add(name)
    return paths
