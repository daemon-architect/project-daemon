"""Narrow R69.7 review overlay. Never exports the full site-specific source bundle."""
import ast

def add_import(source,text):
    lines=source.splitlines(keepends=True);tree=ast.parse(source);index=1 if lines and lines[0].startswith('#!') else 0
    for position,node in enumerate(tree.body):
        if position==0 and isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):index=max(index,node.end_lineno)
        elif isinstance(node,ast.ImportFrom) and node.module=='__future__':index=max(index,node.end_lineno)
        else:break
    lines[index:index]=[text+'\n'];return ''.join(lines)

def replace_function(source,name,replacement):
    tree=ast.parse(source);nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name]
    if len(nodes)!=1:raise ValueError('Unexpected function base')
    node=nodes[0];lines=source.splitlines(keepends=True);return ''.join(lines[:node.lineno-1])+replacement.rstrip()+'\n'+''.join(lines[node.end_lineno:])

def patch_server(source):
    if 'from evidence_time import artifact_time' in source:raise ValueError('Already patched')
    source=add_import(source,'from evidence_time import artifact_time')
    tree=ast.parse(source);node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='telemetry');old=''.join(source.splitlines(keepends=True)[node.lineno-1:node.end_lineno])
    start=old.index('        timestamp =');stop=old.index('        return payload, metadata',start) if '        return payload, metadata' in old else old.index('        return (payload, metadata)',start)
    new=old[:start]+"        metadata.update(artifact_time(payload,path.stat().st_mtime,datetime.now(timezone.utc).timestamp(),freshness_seconds))\n"+old[stop:]
    source=replace_function(source,'telemetry',new)
    source=source.replace('"status": "degraded" if source.get("stale") else overall,','"status": overall if source.get("available") and source.get("timestamp_basis")=="producer" and not source.get("stale") else ("degraded" if source.get("available") and source.get("timestamp_basis")=="producer" else "unknown"),',1)
    tree=ast.parse(source);world=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='world');world_source=''.join(source.splitlines(keepends=True)[world.lineno-1:world.end_lineno])
    old_gate='if isinstance(current, dict):'
    if world_source.count(old_gate)!=1:raise ValueError('Unexpected world evidence gate')
    world_source=world_source.replace(old_gate,'if isinstance(current, dict) and source.get("available") and source.get("timestamp_basis")=="producer" and not source.get("stale"):',1)
    source=replace_function(source,'world',world_source)
    # Preserve the v1 compatibility shape while explicitly retiring its completeness claim.
    source=source.replace('"model_confidence": "unknown" if not source["available"] or source["stale"] else "observed",','"model_confidence": "legacy_partial", "authoritative": False, "topology_scope": "Legacy partial compatibility model", "replacement": "/api/v1/environment",',1)
    if '"authoritative": False' not in source or 'source.get("timestamp_basis")=="producer"' not in source:raise ValueError('Unexpected API status base')
    ast.parse(source);return source

def patch_api(source,helpers):
    start=source.index('export function freshness(')
    if source.count('export function freshness(')!=1 or source.count('export function safeURL(')!=1:raise ValueError('Unexpected API helper base')
    return source[:start]+helpers.rstrip()+'\n'

def patch_script(source):
    if source.count("const PHOENIX_UI_VERSION='R69.7';")!=1:raise ValueError('Unexpected UI version')
    source=source.replace('endpoints,request,freshness,SessionExpired,safeURL','endpoints,request,freshness,SessionExpired,safeURL,pageDataStatus',1).replace('api.js?v=bandwidth-activity-R57','api.js?v=review-R69.8',1).replace("const PHOENIX_UI_VERSION='R69.7';","const PHOENIX_UI_VERSION='R69.8';",1)
    source=source.replace("'./investigation.js?v=cases-20261011'","'./investigation.js?v=review-R69.8'",1).replace("'./environment.js?v=R55'","'./environment.js?v=review-R69.8'",1)
    old='function canRender(){return !state.mapDragging&&!document.querySelector("dialog[open],details[open],[role=menu]:not([hidden]),[aria-haspopup][aria-expanded=true],#workspace:hover,#workspace :hover,#navigation:hover,#navigation :hover")&&!["INPUT","SELECT","TEXTAREA"].includes(document.activeElement?.tagName)}'
    new='function canRender(){return !state.mapDragging&&!document.querySelector("dialog[open],details[open],[role=menu]:not([hidden]),[aria-haspopup][aria-expanded=true],#workspace button:hover,#workspace a:hover,#navigation a:hover,#workspace :active")&&!["INPUT","SELECT","TEXTAREA"].includes(document.activeElement?.tagName)&&!(document.getSelection?.()?.type==="Range")}'
    if source.count(old)!=1:raise ValueError('Unexpected interaction guard')
    source=source.replace(old,new,1)
    old='function flushPendingRender(){if(state.pending&&canRender()){state.pending=false;const y=scrollY;render();scrollTo(0,y)}}'
    new='function flushPendingRender(){if(state.pending&&canRender()){state.pending=false;const y=scrollY,top=$("#workspace").scrollTop;render();$("#workspace").scrollTop=top;scrollTo(0,y)}}'
    if source.count(old)!=1:raise ValueError('Unexpected pending render')
    source=source.replace(old,new,1)
    anchor='function render(){\n document.body.dataset.workspace=state.page;';assert source.count(anchor)==1;source=source.replace(anchor,'function render(){\n state.pending=false;\n document.body.dataset.workspace=state.page;',1)
    old=' $("#source-status").textContent=state.signedIn?(state.failures.size?state.failures.size+" sources unavailable":"Page source checks completed · Version "+PHOENIX_UI_VERSION):"Protected workspace";'
    assert source.count(old)==1;source=source.replace(old,' syncPageStatus();',1)
    anchor='async function load(options={}){';assert source.count(anchor)==1
    sync="""function syncPageStatus(){
 const result=state.signedIn?pageDataStatus({signedIn:true,loading:state.loading,pending:state.pending,keys:neededSources(),failed:[...state.failures],loaded:[...fetchedAt.keys()],version:PHOENIX_UI_VERSION}):pageDataStatus({signedIn:false});
 $('#source-status').textContent=result.label;$('#source-status').dataset.state=result.kind;
}

"""
    source=source.replace(anchor,sync+anchor,1)
    source=source.replace("state.loading=true;$('#refresh').disabled=true;","state.loading=true;$('#refresh').disabled=true;syncPageStatus();",1)
    old=" if(state.reloadRequested||key!==viewKey()){state.reloadRequested=false;queueMicrotask(()=>load({reuse:true}))}"
    new=" $('#connection').textContent=neededSources().some(k=>state.failures.has(k))?'Some page data is unavailable':state.pending?'New data available · View kept open':'Authenticated · page updated';\n syncPageStatus();\n"+old
    assert source.count(old)==1;source=source.replace(old,new,1)
    anchor=" const keys=new Set(sets[state.page]||['inventory','services']);"
    if source.count(anchor)!=1:raise ValueError('Unexpected source loader')
    source=source.replace(anchor,anchor+"\n if(state.page==='topology'&&['checks','rollout'].includes(state.atlasView))for(const stage of rolloutStages)for(const key of stage.sources||[])keys.add(key);",1)
    old="Caladan is Enterprise infrastructure storage on tagged management VLAN80 over bond0. Four onboard 1 Gb members connect through RelayX ether39/eno3, ether35/eno4, ether36/eno1 and ether40/eno2. The observed view shows current LACP membership. Four 1 Gb members provide up to 4 Gb aggregate capacity across distributed connections; a single connection remains limited to 1 Gb. The removed 10 Gb card is excluded."
    new="Use the observed storage-fabric view for installed interfaces, current bond members, switch connections and VLAN evidence. Aggregate throughput depends on verified active members and traffic distribution; one connection is limited by its selected member link."
    if source.count(old)!=1:raise ValueError('Unexpected hardcoded design context')
    source=source.replace(old,new,1)
    return source

def patch_environment(source):
    if 'import {safeURL}' in source:raise ValueError('Already patched')
    source="import {safeURL} from './api.js?v=review-R69.8';\n"+source
    old="(n.url?'<a class=\"model-open\" href=\"'+esc(n.url)+'\" target=\"_blank\" rel=\"noopener noreferrer\">Open service ↗</a>':'')"
    new="(safeURL(n.url)?'<a class=\"model-open\" href=\"'+esc(safeURL(n.url))+'\" target=\"_blank\" rel=\"noopener noreferrer\">Open service ↗</a>':'')"
    if source.count(old)!=1:raise ValueError('Unexpected model service link')
    return source.replace(old,new,1)

def patch_index(source):
    for old,new in [('>Version R69.7</button>','>Version R69.8</button>'),('Phoenix Version R69.7</h2>','Phoenix Version R69.8</h2>'),('command.js?v=publisher-provenance-R69.7-final','command.js?v=review-R69.8-final2')]:
        if source.count(old)!=1:raise ValueError('Unexpected index base')
        source=source.replace(old,new,1)
    marker='<h3>R69.7 — Publisher reference verification</h3>';assert source.count(marker)==1
    return source.replace(marker,'<h3>R69.8 — Evidence and interface review</h3><p>Producer timestamps take precedence over file copies. Clock mismatches and incomplete loads remain explicit. Page-scoped status, interaction-aware refresh, retained scroll and validated service links.</p>'+marker,1)

def patch_stale_assignments(source,target,expected_count):
    tree=ast.parse(source);edits=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Assign) or len(node.targets)!=1:continue
        t=node.targets[0]
        if not (isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id==target and isinstance(t.slice,ast.Constant) and t.slice.value=='stale'):continue
        comparisons=[n for n in ast.walk(node.value) if isinstance(n,ast.Compare) and len(n.ops)==1 and isinstance(n.ops[0],ast.Gt) and 'time.time()' in ast.unparse(n.left)]
        if len(comparisons)!=1:continue
        limit=ast.unparse(comparisons[0].comparators[0]);value=target
        if target=='value':value="{'observed_at':observed,'available':value.get('available',True),'stale':value.get('stale',False)}"
        replacement=f"{target}['stale'] = observation_stale({value},{limit},time.time())"
        edits.append((node.lineno,node.end_lineno,replacement))
    if len(edits)!=expected_count:raise ValueError('Unexpected stale assignment inventory')
    lines=source.splitlines(keepends=True)
    for first,last,text in sorted(edits,reverse=True):
        indent=lines[first-1][:len(lines[first-1])-len(lines[first-1].lstrip())];lines[first-1:last]=[indent+text+'\n']
    patched=''.join(lines)
    if 'from evidence_time import artifact_time' in patched:patched=patched.replace('from evidence_time import artifact_time','from evidence_time import artifact_time,observation_stale',1)
    else:patched=add_import(patched,'from evidence_time import observation_stale')
    ast.parse(patched);return patched
