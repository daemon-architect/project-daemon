import {safeURL} from './api.js?v=review-R69.8';
const intelligenceView=(()=>{
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const date=t=>t?new Date(t*1000).toLocaleString():'Not observed';
function current(t,ttl=180){const age=Date.now()/1000-Number(t);return Number(t)>0&&age>=-5&&age<=ttl;}
function badge(s,t,ttl=180){const value=current(t,ttl)?s:'unknown';return '<span class="status '+(['passed','verified','current','within baseline'].includes(value)?'good':['failed'].includes(value)?'bad':'warn')+'" data-oi-observed="'+Number(t||0)+'" data-oi-ttl="'+ttl+'">'+esc(controlLabel(value))+'</span>';}
function list(items){return '<ul>'+items.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>';}
function spark(points){if(points.length<2)return '<span class="oi-learning">Collecting a baseline</span>';const vals=points.map(p=>p[1]),max=Math.max(...vals,1),lo=points[0][0],span=Math.max(1,points.at(-1)[0]-lo);return '<svg viewBox="0 0 240 44" role="img" aria-label="Recent observed samples" class="oi-spark"><polyline fill="none" stroke="currentColor" stroke-width="2" points="'+points.map(p=>((p[0]-lo)/span*240).toFixed(1)+','+(42-p[1]/max*38).toFixed(1)).join(' ')+'"/></svg>';}
let trafficModel=null;
function trafficPaths(model){
 trafficModel=model;
 const i=model?.intelligence;if(!i)return '<p>Path evidence unavailable.</p>';
 const live=!model.stale&&current(i.observed_at)&&current(model.observed_at);
 return (i.paths||[]).map(p=>{
  const checks=(model.checks||[]).filter(c=>(p.checks||[]).includes(c.id));
  const at=p.id==='media'?p.observed_at:checks.length?Math.min(...checks.map(c=>Number(c.observed_at)||0)):0;
  const ttl=p.id==='media'?45:checks.length?Math.min(...checks.map(c=>c.max_age_seconds||180)):180;
  const valid=live&&current(at,ttl),status=valid?p.status:'unknown';
  const reason=!live?'Environment snapshot is stale; awaiting a successful refresh.':!at?'Not tested: no source-side observation is available.':!current(at,ttl)?'Evidence expired; awaiting the next successful source check.':p.id==='operator'?'Partial verification: management listeners respond from CTRL; the complete Mac/WG1 path has not been tested.':p.status==='unknown'?'Current observations do not establish this boundary.':'Status applies only to the checks and limitations below.';
  return '<div class="oi-path"><h3>'+esc(p.name)+'</h3>'+badge(status,at,ttl)+'<p>'+esc(reason)+'</p><small>Observed '+esc(date(at))+' · evidence lifetime '+ttl+' seconds</small><p>'+esc(p.evidence_type)+'</p><dl>'+(p.facts||[]).map(f=>'<dt>'+esc(f.label)+'</dt><dd>'+esc(valid?f.value:'Unverified · evidence expired or unavailable')+'</dd>').join('')+'</dl>'+checks.map(c=>'<p><strong>'+esc(c.name||c.id)+'</strong> · '+esc(live&&current(c.observed_at,c.max_age_seconds||180)?c.status:'unverified / expired')+'<br><small>'+esc(date(c.observed_at))+'</small></p>').join('')+'<p>'+esc(p.limit)+'</p></div>';
 }).join('');
}

function intelligenceRender(model,scope){const i=model?.intelligence;if(!i)return '';const live=!model.stale&&current(i.observed_at);const names=new Map((model.nodes||[]).map(n=>[n.id,n]));const issues=i.diagnoses.filter(d=>scope==='all'||(model.incidents||[]).some(x=>x.id===d.id&&names.get(x.node)?.environment===scope));
 return '<section class="workspace-section oi-workbench"><div class="sectionhead"><div><span class="eyebrow">OPERATIONS INTELLIGENCE</span><h2>What needs your attention—and why</h2></div><a href="https://cerberus.daemon.home.arpa/ui/daemon_dashboard" target="_blank" rel="noopener noreferrer">Cerberus live dashboard ↗</a></div><p>Measured symptoms, correlated dependencies and bounded next steps. A correlation is not a confirmed root cause.</p>'+(!live?'<div class="empty">Interpretation is historical. Fresh observations are required before taking action.</div>':'')+
 '<div class="oi-issues">'+(issues.map(d=>'<details class="oi-issue"><summary><strong>'+esc(d.title)+'</strong>'+badge(live?d.status:'unknown',d.observed_at,d.max_age_seconds)+'<span>'+esc(d.category)+'</span></summary><div class="oi-evidence"><section><h3>Observed evidence</h3><p>'+esc(d.observation)+'</p><small>'+esc(date(d.observed_at))+'</small><h3>Assessment</h3><p>'+esc(d.conclusion)+'</p>'+d.hypotheses.map(h=>'<p><strong>'+esc(h.name)+'</strong> · '+esc(h.status)+'<br>'+esc(h.evidence)+'<br><small>'+esc(h.classification)+'</small></p>').join('')+(d.unknown_dependencies.length?'<h3>Unverified dependencies</h3>'+list(d.unknown_dependencies):'')+'<h3>Potential downstream impact</h3>'+list(d.potential_impact.length?d.potential_impact:['No downstream association is recorded.'])+'</section><section><h3>Next steps</h3><ol>'+d.next_steps.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ol><div class="model-controls"><button data-page="'+esc(d.page)+'">Open '+esc(d.page==='plex'?'media evidence':d.page==='investigations'?'security evidence':'dependency workspace')+' ↗</button>'+(d.vmid?'<button data-machine="'+Number(d.vmid)+'">Inspect system & guarded controls ↗</button>':'')+'</div><p>No automatic restart, rule change or privacy override is issued from this assessment.</p></section></div></details>').join('')||'<p>No attention items in this scope. Check feed coverage before interpreting this as healthy.</p>')+'</div>'+
 '<details class="oi-section"><summary>Performance baselines · '+i.trends.length+' measured signals</summary><p>Up to 24 hours retained on Phoenix; samples at least two minutes apart. Baselines begin with deployment and need ten prior samples. Elevated means over twice the median with an absolute margin; this is a diagnostic prompt.</p><div class="oi-trends">'+i.trends.map(t=>'<article><h3>'+esc(t.name)+'</h3>'+badge(live?t.status:'unknown',t.observed_at,t.id.startsWith('gateway_')?45:180)+'<div class="oi-value">'+esc(live&&current(t.observed_at,t.id.startsWith('gateway_')?45:180)&&t.value!==null?t.value+' '+t.unit:'Unknown')+'</div>'+spark(t.history)+'<p>Median '+esc(t.median===null?'learning':t.median+' '+t.unit)+' · '+t.samples+' samples · '+Math.round(t.span_seconds/60)+' minutes covered</p><small>'+esc(t.interpretation)+'</small></article>').join('')+'</div></details>'+
 '<details class="oi-section"><summary>Traffic paths & security boundaries · evidence and limits</summary><div class="oi-traffic-paths">'+trafficPaths(model)+'</div></details>'+
 '<details class="oi-section"><summary>Security visibility & recent changes</summary><p>Missing telemetry is a visibility gap. Inventory changes are not proof of exposure or compromise. Actor attribution is shown only where an audit source supplies it.</p><div class="oi-coverage">'+i.coverage.map(c=>'<div><strong>'+esc(c.name)+'</strong>'+badge(live?c.status:'unknown',c.observed_at,c.limit)+'</div>').join('')+'</div>'+i.changes.slice(0,12).map(c=>'<details><summary>'+esc(c.name+' · '+c.event)+'</summary><p>'+esc(date(c.observed_at))+' · Fields: '+esc(c.fields.join(', '))+'</p><p>'+esc(c.security_relevance)+'</p><p>Actor: '+esc(c.actor)+'</p></details>').join('')+'<button data-page="operations">Action history & completion records ↗</button></details>'+
 '<details class="oi-section"><summary>Recovery safety & accountability</summary><p>Use the existing system inspector and Operations workflow for changes. Those controls retain their existing authorization and target-specific guards.</p><dl>'+Object.entries(i.recovery_policy).filter(([k])=>k!=='automatic_remediation').map(([k,v])=>'<dt>'+esc(k.replaceAll('_',' '))+'</dt><dd>'+esc(v)+'</dd>').join('')+'</dl><button data-page="operations">Review guarded operations ↗</button><p>Actions lacking a validated guard or recovery procedure remain unavailable. Completion receipts and independent service verification are separate evidence.</p></details></section>';
}
setInterval(()=>{const panel=document.querySelector('.oi-traffic-paths');if(panel&&trafficModel)panel.innerHTML=trafficPaths(trafficModel);for(const e of document.querySelectorAll('[data-oi-observed]'))if(!current(e.dataset.oiObserved,Number(e.dataset.oiTtl))){e.textContent='Stale';e.className='status warn';}const w=document.querySelector('.oi-workbench');if(w)for(const el of w.querySelectorAll('.oi-value')){const b=el.parentElement.querySelector('[data-oi-observed]');if(b&&!current(b.dataset.oiObserved,Number(b.dataset.oiTtl)))el.textContent='Unknown';}},5000);

intelligenceRender.paths=trafficPaths;
return intelligenceRender;
})();
const style=document.createElement('link');style.rel='stylesheet';style.href='/next/environment.css?v=R53';document.head.appendChild(style);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const when=t=>t?new Date(t*1000).toLocaleString(): 'Not observed';
const good=new Set(['verified','reachable','running','available','passed','current']);
const tone=s=>good.has(s)?'good':['failed'].includes(s)?'bad':['degraded','partial'].includes(s)?'warn':'';
const nodeBadge=n=>'<span data-model-health="'+esc(n.id)+'">'+badge(state(n))+'</span>';
const badge=s=>'<span class="status '+tone(s)+'">'+esc(controlLabel(s))+'</span>';
let selected='',search='',page=0,kind='all';
let current=null,scope='all',redraw=null;
function modelCurrent(){const age=Date.now()/1000-Number(current?.observed_at);return !!current&&!current.stale&&Number.isFinite(age)&&age>=-5&&age<=180}
function sourceCurrent(s){const age=Date.now()/1000-Number(s?.observed_at);return modelCurrent()&&s?.status==='current'&&Number(s.observed_at)>0&&Number.isFinite(age)&&age>=-5&&age<=s.max_age_seconds}
function state(n){if(!n)return 'unknown';return sourceCurrent(current?.sources?.find(s=>s.id===n.source))?n.status:'unknown'}
function sourceReason(s){
 if(!modelCurrent())return 'Environment model expired or unavailable';
 if(!Number(s.observed_at))return 'No observation available';
 const age=Date.now()/1000-Number(s.observed_at);
 if(age < -5)return 'Observation time is ahead of the clock';
 if(age>s.max_age_seconds)return 'Observation exceeded the freshness limit';
 return s.status==='current'?'Within freshness limit':'Collector did not provide valid current evidence';
}
const ageLabel=s=>{const age=Date.now()/1000-Number(s.observed_at);return !Number(s.observed_at)?'Never observed':age < -5?'Clock mismatch':Math.floor(Math.max(0,age))+' seconds old'};
function coverageView(model){
 const sources=model.sources||[],count=sources.filter(sourceCurrent).length;
 return '<section class="workspace-section model-coverage"><div class="sectionhead"><h2>Monitoring coverage</h2><span id="model-source-total" class="count">'+count+' / '+sources.length+' current feeds</span></div><p>Operational evidence used by this dependency model. A current feed establishes freshness, not complete security coverage or system health.</p><div class="model-coverage-list">'+sources.map(s=>{
  const objects=model.nodes.filter(n=>n.source===s.id),environments=[...new Set(objects.map(n=>n.environment))];
  return '<details data-model-source="'+esc(s.id)+'"><summary><strong>'+esc(s.name)+'</strong><span data-model-source-health="'+esc(s.id)+'">'+badge(sourceCurrent(s)?'current':'unknown')+'</span><span>'+objects.length+' mapped objects</span></summary><div class="model-source-detail"><p data-model-source-reason="'+esc(s.id)+'">'+esc(sourceReason(s))+'</p><dl><dt>Last observation</dt><dd>'+esc(when(s.observed_at))+'</dd><dt>Age</dt><dd data-model-source-age="'+esc(s.id)+'">'+esc(ageLabel(s))+'</dd><dt>Freshness limit</dt><dd>'+Number(s.max_age_seconds)+' seconds</dd><dt>Environments</dt><dd>'+esc(environments.join(', ')||'Cross-cutting evidence')+'</dd></dl><p>'+({policy:'Current configuration and loaded runtime checks for two named block rules, plus fixed kernel route lookups. This is not a complete policy-routing or NAT simulation.',firewall:'Correlates sampled Cerberus blocks with source-side probes. It does not establish every firewall rule or route.',inventory:'Power state, storage catalog and configured dependencies. Running does not establish application health.',services:'Observed service checks. A responding listener does not establish hardware integrity or user login.',media:'Existing media delivery and source-side isolation checks; individual checks have their own observation times.',proton:'Existing egress verification. This view does not simulate a provider outage.',caladan:'Observed storage link state, including fallback where reported.'}[s.id]||'Evidence is limited to the mapped objects and checks shown.')+'</p><div class="model-tags">'+objects.slice(0,12).map(rowButton).join('')+'</div>'+(objects.length>12?'<p>'+Number(objects.length-12)+' further objects are listed in Environment inventory.</p>':'')+'</div></details>';
 }).join('')+'</div></section>';
}

const rowButton=n=>'<button class="model-node-link" data-model-node="'+esc(n.id)+'">'+esc(n.name)+'</button>';
function selectedPanel(nodes,edges){
 const n=nodes.find(n=>n.id===selected);
 if(!n)return '<div class="model-explanation"><h2>Follow a dependency</h2><p>Select a system, storage pool or service to see the evidence behind its status and what depends on it.</p><p>Relationships describe configuration. They do not claim to trace every packet or prove the cause of an incident.</p></div>';
 const upstream=edges.filter(e=>e.to===n.id),downstream=nodes.filter(x=>n.dependents.includes(x.id));
 const hosts=n.kind==='machine'?[n]:edges.filter(e=>e.to===n.id).map(e=>nodes.find(x=>x.id===e.from)).filter(x=>x?.kind==='machine');
 const controls=hosts.filter(x=>/^vm:\d+$/.test(x.id)).map(x=>'<button data-machine="'+x.id.slice(3)+'">Inspect '+esc(x.name)+' &amp; review controls ↗</button>').join('');
 const link=e=>{const x=nodes.find(n=>n.id===e.from);return x?'<li>'+rowButton(x)+'<span>'+esc(e.kind)+' · '+esc(e.evidence)+'</span></li>':''};
 return '<div class="model-explanation"><div class="sectionhead"><h2>'+esc(n.name)+'</h2>'+nodeBadge(n)+'</div><p>'+esc(state(n)==='unknown'?'Verification is unavailable. Last recorded finding: '+(n.detail||'No finding recorded.'):n.detail)+'</p><dl><dt>Evidence</dt><dd>'+esc(n.source)+' · '+esc(when(n.observed_at))+'</dd><dt>Environment</dt><dd>'+esc(n.environment)+(n.zone?.length?' · VLAN / bridge '+esc(n.zone.join(', ')):'')+'</dd></dl>'+(safeURL(n.url)?'<a class="model-open" href="'+esc(safeURL(n.url))+'" target="_blank" rel="noopener noreferrer">Open service ↗</a>':'')+'<div class="model-controls">'+controls+'</div><h3>Depends on</h3><ul class="model-dependencies">'+(upstream.map(link).join('')||'<li>No verified association in this model.</li>')+'</ul><h3>Potential downstream impact · '+downstream.length+'</h3><p>Dependency-based exposure, not confirmed service failure.</p><div class="model-tags">'+(downstream.slice(0,30).map(rowButton).join('')||'<span>No downstream association recorded.</span>')+'</div></div>';
}
function diagram(nodes,edges){
 const all=new Map(nodes.map(n=>[n.id,n]));let shown;
 if(selected&&all.has(selected)){
  const focus=all.get(selected);const upstream=edges.filter(e=>e.to===selected).map(e=>e.from);
  shown=[...new Set([...upstream,selected,...focus.dependents])].map(id=>all.get(id)).filter(Boolean).slice(0,20);
 }else{
  const priority=['host:cerberus','host:forge','host:arrakis','host:caladan','network:proton','share:plex-media','share:media-download-rw','vm:523','vm:529','vm:531','vm:532','service:phoenix','service:plex','service:media-requests','service:usenet-downloader'];
  shown=priority.map(id=>all.get(id)).filter(Boolean);
 }
 const layers=[['physical'],['network','storage'],['machine'],['service']];const pos=new Map();
 layers.forEach((types,col)=>{const group=shown.filter(n=>types.includes(n.kind));group.forEach((n,i)=>pos.set(n.id,{x:col*290+22,y:48+i*65}));});
 const height=Math.max(360,...[...pos.values()].map(p=>p.y+64));let svg='';
 for(const e of edges){const a=pos.get(e.from),b=pos.get(e.to);if(!a||!b)continue;svg+='<path d="M '+(a.x+240)+' '+(a.y+23)+' C '+(a.x+270)+' '+(a.y+23)+', '+(b.x-25)+' '+(b.y+23)+', '+b.x+' '+(b.y+23)+'" class="model-edge"><title>'+esc(e.kind+' · '+e.evidence)+'</title></path>'}
 for(const n of shown){const p=pos.get(n.id);if(!p)continue;svg+='<g role="button" tabindex="0" data-model-node="'+esc(n.id)+'" aria-label="Inspect '+esc(n.name)+'" class="model-graph-node '+(selected===n.id?'selected':'')+'"><title>'+esc(n.name+' · '+state(n))+'</title><rect x="'+p.x+'" y="'+p.y+'" width="240" height="46" rx="7"/><circle cx="'+(p.x+14)+'" cy="'+(p.y+23)+'" r="4" class="'+tone(state(n))+'"/><text x="'+(p.x+27)+'" y="'+(p.y+20)+'">'+esc(n.name.length>25?n.name.slice(0,24)+'…':n.name)+'</text><text class="model-graph-sub" x="'+(p.x+27)+'" y="'+(p.y+36)+'">'+esc(n.kind+' · '+state(n))+'</text></g>'}
 return '<div class="model-map" tabindex="0" aria-label="Dependency map; scroll horizontally on small screens"><svg viewBox="0 0 1180 '+height+'" style="min-height:'+height+'px" role="group" aria-label="Configured dependencies">'+['Physical systems','Network / storage','Virtual machines','Services'].map((n,i)=>'<text class="model-column" x="'+(i*290+22)+'" y="25">'+n+'</text>').join('')+svg+'</svg></div>';
}
function recoveryView(model){
 const rows=model.recovery||[];
 return '<section class="workspace-section"><div class="sectionhead"><h2>VM recovery evidence</h2><span class="count">Running enterprise services</span></div><p>Backup presence, storage location and isolated restore results are separate evidence. External media shares are not included in VM disk backups.</p><div class="tablewrap"><table><thead><tr><th>System</th><th>Newest backup</th><th>Storage providers</th><th>Restore evidence</th></tr></thead><tbody>'+rows.map(r=>{
  const test=r.restore_test;let result='Not established by this model';
  if(test)result=test.state==='verified'?'Isolated boot and local services verified':test.state==='boot_verified_services_need_review'?'Boot verified; service checks need review':test.state==='restoring'?'Isolated restore in progress':test.state==='booting'?'Isolated boot in progress':'Restore test needs review';
  const schedule=r.restore_schedule;const scheduled=schedule?'<details><summary>Automatic verification</summary><p>'+esc(r.source_current&&!model.stale?(schedule.timer?.ActiveState==='active'&&schedule.timer?.UnitFileState==='enabled'?'Monthly isolated MON test enabled':'Schedule not confirmed active'):'Schedule evidence is stale')+'</p><p>'+esc(schedule.check_schedule)+'; defers while Forge is busy or short on resources.</p><p>'+esc(schedule.reason)+'</p><p>Last eligibility check: '+esc(when(schedule.checked_at))+'</p></details>':'';
  return '<tr><td><button class="model-node-link" data-machine="'+Number(r.vmid)+'">'+esc(r.name)+'</button>'+'</td><td>'+(r.source_current&&!model.stale?esc(r.latest?when(r.latest.created_at):'No archive observed'):'Inventory stale or unavailable')+'<br><small>'+r.archive_count+' catalogued archives</small></td><td>'+esc(r.providers.join(', ')||'Unknown')+'</td><td>'+esc(result)+(test?'<details><summary>Test evidence</summary><p>Backup: '+esc(test.backup)+'</p><p>Started '+esc(when(test.started_at))+'</p><p>Verified: '+esc(test.verified_at?when(test.verified_at):'Not yet verified')+' · Cleanup: '+esc(({temporary_vm_removed:'Temporary machine removed',pending:'Pending',not_needed:'Not needed',needs_review:'Needs review'})[test.cleanup]||'Not recorded')+'</p><p>Network isolation: '+esc(test.isolation_verified?'Confirmed: no network interfaces':test.network_connected===false?'Configured disconnected; final check pending':'Not established')+'</p>'+(test.guest_checks?'<p>Restored filesystem: '+esc(test.guest_checks.root_readable?'Readable':'Not verified')+'</p><ul>'+Object.entries(test.guest_checks.services||{}).map(([name,status])=>'<li>'+esc(name)+': '+esc(status)+'</li>').join('')+'</ul>':'')+'<p>'+esc(test.scope||'Temporary VM has no production network access.')+'</p></details>':'')+scheduled+'</td></tr>';
 }).join('')+'</tbody></table></div><p class="count">A second storage provider protects against loss of one backup destination; it does not provide automatic compute failover.</p></section>';
}

function auditDeliveryView(model){
 const a=model.audit_delivery;if(!a)return '';
 return '<section class="workspace-section"><div class="sectionhead"><h2>Operation audit delivery</h2><span data-audit-feed>'+badge(a.current?'current':'unknown')+'</span></div><p>Request and worker completion receipts indexed by Security Onion through the existing Enterprise logging path.</p><p>'+esc(a.scope)+'</p><details id="audit-delivery-details"><summary>Inspect recent request receipts · '+a.rows.length+' jobs</summary><p>Collection: '+esc(when(a.observed_at))+' · <span data-audit-count>'+esc(a.current?a.indexed_requests_24h+' request events indexed in 24 hours':'Current indexed count unavailable')+'</span></p><div class="tablewrap"><table><thead><tr><th>Operation</th><th>Requested</th><th>Request receipt</th><th>Completion receipt</th><th>Correlation</th></tr></thead><tbody>'+a.rows.map(r=>'<tr><td><button class="model-node-link" data-job="'+esc(r.job_id)+'">'+esc(String(r.action||'Unknown').replaceAll('_',' '))+'</button><br>'+esc(model.nodes.find(n=>n.id==='vm:'+r.vmid)?.name||'Global operation')+'</td><td>'+esc(when(r.requested_at))+'</td><td><span data-audit-receipt="'+esc(r.job_id)+'">'+badge(r.status)+'</span><br>'+esc(r.indexed_at||'No matching receipt in sample')+'</td><td><span data-audit-completion="'+esc(r.job_id)+'">'+badge(r.completion_status||'unknown')+'</span><br>'+esc(r.completion_indexed_at||'No matching completion in sample')+'</td><td><details><summary>Request identifier</summary><p>'+esc(r.request_id||'Not recorded for this older job')+'</p><p>Job: '+esc(r.job_id)+'</p></details></td></tr>').join('')+'</tbody></table></div></details></section>';
}

function policyEvidence(c){
 const p=c.policy;
 if(!p)return '<p>Current rule and route context unavailable.</p>';
 const state=Date.now()/1000-p.observed_at>180?'unknown':p.status;
 const routes=(p.routes||[]).map(r=>'<li>'+esc(r.side==='source'?'Return lookup to source':'Lookup to destination')+': '+esc(r.target)+' — '+(r.available?esc(r.interface||'Interface unavailable')+'; '+esc(r.destination||'Destination unavailable')+(r.mask?' / mask '+esc(r.mask):'')+(r.gateway?'; gateway '+esc(r.gateway):'; no gateway reported')+'; FIB '+esc(r.fib||'0'):'lookup unavailable')+'</li>').join('');
 return '<div class="model-policy-proof"><h4>Current rule and route context</h4><p data-policy-state data-policy-observed="'+Number(p.observed_at)+'">'+esc(({consistent:'Enabled block loaded on expected interface',changed:'Configuration/runtime differs — review',unknown:'Current policy evidence unavailable'})[state]||'Current policy evidence unavailable')+'</p><p>'+esc(p.description)+'<br>Observed '+esc(when(p.observed_at))+'</p>'+(p.runtime?'<p>Configured: '+esc(p.enabled?'enabled':'disabled')+' · '+esc(p.action)+' · '+esc(p.device)+'<br>Loaded matching rules: '+Number(p.runtime.length)+'</p>':'')+'<ul>'+routes+'</ul><p>Comparison covers enabled block action and the expected runtime interface, direction, logging and quick behavior. Alias membership and full rule ordering are not evaluated. Kernel IPv4 lookups provide route context. The observed packet was blocked; these lookups do not prove forwarding, policy-routing, NAT or an allowed end-to-end path.</p></div>';
}
function firewallEvidence(c){
 if(!c.firewall)return c.source_port?'<p class="count">'+(c.status==='passed'?'Positive control connected.':'No matching indexed Cerberus block in this bounded sample. A timeout alone does not identify the blocking device.')+'</p>':'';
 const f=c.firewall;
 return '<details class="model-firewall-proof"><summary>Matched Cerberus block · '+esc(f.interface_name||f.interface||'Interface not recorded')+'</summary><p>'+esc(f.match)+'</p><p>'+esc(c.source)+':'+esc(c.source_port)+' → '+esc(c.destination)+':'+esc(c.port)+' · '+esc(when(f.event_time))+'</p><p>Rule ID: '+esc(f.rule_id||'Not recorded')+' · Rule number: '+esc(f.rule_number||'Not recorded')+'</p><p>Cached rule description: '+esc(f.rule_name||'Not recorded')+'<br>Label observed: '+esc(when(f.rule_label_observed_at))+'</p><p>Historical packet evidence; current observations follow separately.</p>'+policyEvidence(c)+'</details>';
}

function renderLegacy(model,environment,onChange){
 current=model;scope=environment;redraw=onChange;
 if(!model?.available)return '<div class="headline"><h1>Operate</h1></div><div class="empty">Waiting for the environment collector. No health status is assumed.</div>';
 const nodes=model.nodes||[],edges=model.edges||[],visible=nodes.filter(n=>(scope==='all'||n.environment===scope)&&(kind==='all'||n.kind===kind)&&[n.name,n.environment,n.kind].join(' ').toLowerCase().includes(search.toLowerCase()));
 const nPages=Math.max(1,Math.ceil(visible.length/25));page=Math.min(page,nPages-1);
 const issues=(model.incidents||[]).filter(i=>scope==='all'||nodes.find(n=>n.id===i.node)?.environment===scope);const unknown=nodes.filter(n=>state(n)==='unknown').length;
 return '<div class="headline"><div><span class="eyebrow">EVIDENCE & DEPENDENCIES</span><h1>Operate</h1><p class="lead">See what is responding, what depends on it, and where proof is still missing.</p></div><span class="count">Updated '+esc(when(model.observed_at))+'</span></div>'+
 '<div id="model-expiry-note" class="empty" hidden>Some displayed evidence has expired. Unknown statuses are shown until the workspace can refresh without interrupting your controls.</div>'+
 (model.stale?'<div class="empty">Collector data is stale. Health is unknown until fresh evidence arrives.</div>':'')+
 '<div class="model-metrics"><button data-model-summary="objects"><strong>'+nodes.length+'</strong><span>Mapped objects ↗</span></button><button data-model-summary="dependencies"><strong>'+edges.length+'</strong><span>Dependency links ↗</span></button><button data-model-summary="issues"><strong>'+issues.length+'</strong><span>Checks needing attention ↗</span></button><button data-model-summary="unknown"><strong id="model-unknown-total">'+unknown+'</strong><span>Unknown health ↗</span></button></div><dialog id="model-summary-dialog"><button data-model-summary-close aria-label="Close evidence">Close</button><div id="model-summary-content"></div></dialog>'+
 intelligenceView(model,scope)+coverageView(model)+
 '<section class="workspace-section"><div class="sectionhead"><h2>Dependency map</h2><button data-model-reset>Reset focus</button></div><p class="model-caption">'+(selected?'Selected object and related dependencies; up to 20 objects.':'Core enterprise services. Use the inventory below to explore every mapped object.')+'</p>'+diagram(nodes,edges)+selectedPanel(nodes,edges)+'</section>'+
 '<section class="workspace-section"><div class="sectionhead"><h2>Detection and switch health</h2><span class="count">Checked every 5 minutes</span></div><div class="model-paths">'+(model.defense||[]).map(c=>'<details><summary><strong>'+esc(c.name)+'</strong><span data-defense-health="'+esc(c.id)+'">'+badge(c.status)+'</span></summary><p data-defense-detail="'+esc(c.id)+'">'+esc(c.detail)+'</p><small>'+esc(when(c.observed_at))+'</small></details>').join('')+'</div></section>'+
 '<section class="workspace-section"><div class="sectionhead"><h2>Protected paths</h2><span class="count">Read-only verification</span></div><div class="model-paths">'+(model.paths||[]).map(p=>'<details><summary><strong>'+esc(p.name)+'</strong>'+'<span data-model-path="'+esc(p.id)+'">'+badge(p.status)+'</span></summary><p>'+esc(p.detail)+'</p>'+(model.checks||[]).filter(c=>p.checks.includes(c.id)).map(c=>'<div class="model-check"><div><strong>'+esc(c.name)+'</strong><small>'+esc(c.source+' → '+c.destination+':'+c.port)+' · '+esc(when(c.observed_at))+'</small></div>'+'<span data-model-check="'+esc(c.id)+'">'+badge(c.status)+'</span><span>'+esc(c.latency_ms)+' ms</span></div>'+firewallEvidence(c)).join('')+'</details>').join('')+'</div></section>'+
 '<section class="workspace-section"><div class="sectionhead"><h2>Needs attention</h2><span class="count">Evidence, not a verdict</span></div>'+(issues.slice(0,30).map(i=>'<details class="model-issue"><summary><strong>'+esc(i.title)+'</strong>'+badge(i.stale?'unknown':i.status)+'</summary><p>'+esc(i.detail)+'</p><p>'+esc(i.causality)+'</p><small>'+esc(i.evidence)+' · '+esc(when(i.observed_at))+'</small><div class="model-tags">'+(i.node?'<button data-model-node="'+esc(i.node)+'">Inspect dependency impact ('+i.impact.length+')</button>':'')+'</div></details>').join('')||'<p>No attention items in the currently available checks. This is not a complete security assessment.</p>')+'</section>'+
 '<section class="workspace-section"><div class="sectionhead"><h2>Environment inventory</h2><span class="count">'+visible.length+' matching objects</span></div><div class="model-controls"><input id="model-search" type="search" placeholder="Search names or environments" aria-label="Search environment model" value="'+esc(search)+'"><select id="model-kind" aria-label="Object type">'+['all','physical','machine','storage','service','network'].map(k=>'<option '+(kind===k?'selected ':'')+'value="'+k+'">'+(k==='all'?'All object types':k)+'</option>').join('')+'</select></div><div class="tablewrap"><table><thead><tr><th>Object</th><th>Type</th><th>Environment</th><th>Evidence status</th><th>Dependents</th></tr></thead><tbody>'+visible.slice(page*25,page*25+25).map(n=>'<tr><td>'+rowButton(n)+'</td><td>'+esc(n.kind)+'</td><td>'+esc(n.environment)+'</td><td>'+nodeBadge(n)+'</td><td>'+n.dependents.length+'</td></tr>').join('')+'</tbody></table></div><div class="model-controls"><button data-model-page="-1" '+(!page?'disabled':'')+'>Previous</button><span>Page '+(page+1)+' of '+nPages+'</span><button data-model-page="1" '+(page+1>=nPages?'disabled':'')+'>Next</button></div></section>'+
 recoveryView(model)+auditDeliveryView(model)+
 '<section class="workspace-section"><h2>Changes & collection</h2><details><summary>Configuration history · '+(model.changes||[]).length+' recorded changes</summary><p>Tracks names, classification, service URLs and dependency associations from the initial baseline onward. Actor attribution requires an audit source.</p>'+(model.changes||[]).slice(0,25).map(c=>'<p><strong>'+esc(c.name)+'</strong> · '+esc(c.event)+' · '+esc(c.fields.join(', '))+'<br><small>'+esc(when(c.at))+'</small></p>').join('')+'</details><details><summary>Collection performance and evidence freshness</summary><p>Build '+esc(model.performance?.build_ms)+' ms. Refresh every '+model.interval_seconds+' seconds. No remote collection runs when opening this page.</p>'+(model.sources||[]).map(s=>'<div class="model-check"><span>'+esc(s.name)+'<small>'+esc(when(s.observed_at))+'</small></span><span data-model-source-secondary="'+esc(s.id)+'">'+badge(sourceCurrent(s)?'current':'unknown')+'</span>'+'</div>').join('')+'</details></section>';
}
document.addEventListener('click',e=>{const n=e.target.closest('[data-model-node]');if(n){selected=n.dataset.modelNode;redraw?.();const dialog=document.getElementById('controls-evidence-dialog'),panel=document.getElementById('controls-evidence-content');if(dialog&&panel&&current?.nodes){panel.innerHTML=selectedPanel(current.nodes,current.edges||[]);if(!dialog.open)dialog.showModal();}return}if(e.target.closest('[data-model-reset]')){selected='';redraw?.()}const p=e.target.closest('[data-model-page]');if(p){page+=Number(p.dataset.modelPage);redraw?.()}});
document.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)&&e.target.matches('g[data-model-node]')){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))}});
document.addEventListener('change',e=>{if(e.target.id==='model-kind'){kind=e.target.value;page=0;redraw?.()}if(e.target.id==='model-search'){search=e.target.value;page=0;redraw?.();document.querySelector('#model-search')?.focus()}});

// Expire visible health without replacing focused controls or open evidence panels.
setInterval(()=>{
 if(document.body.dataset.workspace!=='operate'||!current)return;
 const expired=!modelCurrent()||current.sources.some(s=>!sourceCurrent(s));
 const banner=document.querySelector('#model-expiry-note');if(banner)banner.hidden=!expired;
 const index=new Map(current.nodes.map(n=>[n.id,n]));
 const sourceTotal=document.querySelector('#model-source-total');if(sourceTotal)sourceTotal.textContent=current.sources.filter(sourceCurrent).length+' / '+current.sources.length+' current feeds';
 const unknownTotal=document.querySelector('#model-unknown-total');if(unknownTotal)unknownTotal.textContent=current.nodes.filter(n=>state(n)==='unknown').length;
 for(const source of current.sources){
  const secondary=document.querySelector('[data-model-source-secondary="'+CSS.escape(source.id)+'"]');if(secondary)secondary.innerHTML=badge(sourceCurrent(source)?'current':'unknown');
  const container=document.querySelector('[data-model-source="'+CSS.escape(source.id)+'"]');if(!container)continue;
  container.querySelector('[data-model-source-health]').innerHTML=badge(sourceCurrent(source)?'current':'unknown');
  container.querySelector('[data-model-source-reason]').textContent=sourceReason(source);
  container.querySelector('[data-model-source-age]').textContent=ageLabel(source);
 }

 for(const e of document.querySelectorAll('[data-model-health]')){const n=index.get(e.dataset.modelHealth);if(!n)continue;const observed=state(n);if(e.textContent!==observed)e.innerHTML=badge(observed);}
 for(const e of document.querySelectorAll('.model-graph-node')){const n=index.get(e.dataset.modelNode);if(!n)continue;const observed=state(n),dot=e.querySelector('circle'),label=e.querySelector('.model-graph-sub');if(dot)dot.setAttribute('class',tone(observed));if(label)label.textContent=n.kind+' · '+observed;}

 const now=Date.now()/1000,old=current.stale||now-current.observed_at>180;
 for(const c of current.defense||[]){
  if(!modelCurrent()||now-c.observed_at>720||now<c.observed_at-5){
   const el=document.querySelector('[data-defense-health="'+CSS.escape(c.id)+'"]');if(el)el.innerHTML=badge('unknown');
   const detail=document.querySelector('[data-defense-detail="'+CSS.escape(c.id)+'"]');if(detail)detail.textContent='Current evidence unavailable; old results are not proof of health.';
  }
 }
 const audit=current.audit_delivery;
 if(audit&&(!modelCurrent()||!audit.current||now-audit.observed_at>300||now-audit.observed_at < -5)){
  for(const el of document.querySelectorAll('[data-audit-feed],[data-audit-receipt],[data-audit-completion]'))el.innerHTML=badge('unknown');
  const count=document.querySelector('[data-audit-count]');if(count)count.textContent='Current indexed count unavailable';
 }

 for(const e of document.querySelectorAll('[data-model-path]')){const p=current.paths.find(p=>p.id===e.dataset.modelPath);if(!p)continue;const health=(old||p.status==='verified'&&p.id.startsWith('boundary-')&&current.sources.some(s=>s.id==='firewall'&&(s.status!=='current'||now-s.observed_at>s.max_age_seconds)))?'unknown':p.id==='media'?state(index.get('network:proton')):p.status;if(e.textContent!==health)e.innerHTML=badge(health);}
 for(const e of document.querySelectorAll('[data-policy-state]')){if(old||now-Number(e.dataset.policyObserved)>180||now<Number(e.dataset.policyObserved)-5)e.textContent='Current policy evidence unavailable';}
 for(const e of document.querySelectorAll('[data-model-check]')){const c=current.checks.find(c=>c.id===e.dataset.modelCheck);if(c&&(old||now-c.observed_at>(c.max_age_seconds||180)||c.firewall&&now-c.firewall.collected_at>300))e.innerHTML=badge('unknown');}
 for(const e of document.querySelectorAll('[data-model-issue]')){const i=current.incidents.find(i=>i.id===e.dataset.modelIssue);if(i&&(old||now-i.observed_at>300))e.innerHTML=badge('unknown');}

},15000);

export function focus(id){if(/^vm:\d+$/.test(id))selected=id;}

document.addEventListener('click',e=>{
 const dialog=document.querySelector('#model-summary-dialog');
 if(e.target.closest('[data-model-summary-close]'))dialog?.close();
 const trigger=e.target.closest('[data-model-summary]');if(!trigger||!current||!dialog)return;
 const mode=trigger.dataset.modelSummary,nodes=current.nodes||[],byid=new Map(nodes.map(n=>[n.id,n]));let body='';
 const heading={objects:'Mapped objects',dependencies:'Observed dependencies',issues:'Checks needing attention',unknown:'Why health is unknown'}[mode];
 if(mode==='issues'){
  const items=(current.incidents||[]).filter(i=>scope==='all'||byid.get(i.node)?.environment===scope);
  body=items.slice(0,60).map(i=>'<article class="event-fact"><h3>'+esc(i.title)+'</h3>'+badge(!modelCurrent()||Date.now()/1000-i.observed_at>(i.max_age_seconds||300)?'unknown':i.status)+'<p>'+esc(i.detail)+'</p><p>'+esc(i.causality)+'</p><small>'+esc(i.evidence)+' · '+esc(when(i.observed_at))+'</small></article>').join('')||'<p>No current attention records in the selected environment. Missing evidence is listed separately under Unknown health.</p>';
 }else if(mode==='dependencies'){
  body=(current.edges||[]).slice(0,100).map(x=>'<p><strong>'+esc(byid.get(x.from)?.name||x.from)+' → '+esc(byid.get(x.to)?.name||x.to)+'</strong><br>'+esc(x.kind)+' · '+esc(x.evidence)+'</p>').join('');
 }else{
  const items=nodes.filter(n=>mode!=='unknown'||state(n)==='unknown');
  body=items.slice(0,100).map(n=>{const source=current.sources.find(s=>s.id===n.source);return '<article class="event-fact"><h3>'+esc(n.name)+'</h3>'+badge(state(n))+'<p>'+esc(state(n)==='unknown'?sourceCurrent(source)?n.detail:sourceReason(source):n.detail)+'</p><small>'+esc(source?.name||n.source)+' · '+esc(when(n.observed_at))+'</small></article>'}).join('')||'<p>No matching observations.</p>';
 }
 document.querySelector('#model-summary-content').innerHTML='<h2>'+esc(heading)+'</h2><p>Observation records explain the indicator. A reported failure does not establish its root cause unless the evidence says so. Up to 100 records are shown; attention records are capped at 60.</p>'+body;dialog.showModal();
});

export function refreshTrafficEvidence(model){current=model;controlsObserve(model,true);controlsRefresh();const panel=document.querySelector(".oi-traffic-paths");if(panel)panel.innerHTML=intelligenceView.paths(model);}

// Presentation only. Existing collection, authorization and action gates remain authoritative.
let controlsTab='attention',controlsFetchedAt=0,controlsModelAt=0,controlsPrevious=null,controlsEvents=[],controlsLatest=null,controlsScope='all';
function controlLabel(s){return ({passed:'Verified',verified:'Verified',current:'Verified',reachable:'Verified',running:'Verified',available:'Verified',partial:'Partial',consistent:'Partial',failed:'Failed',degraded:'Failed',offline:'Offline',unknown:'Not verified',stale:'Stale',untested:'Not tested',stopped:'Offline'})[s]||String(s||'Not verified');}
function controlsAge(t){if(!Number(t))return 'Not recorded';const n=Math.max(0,Math.round(Date.now()/1000-Number(t)));return n<60?n+'s ago':n<3600?Math.floor(n/60)+'m '+n%60+'s ago':Math.floor(n/3600)+'h '+Math.floor(n%3600/60)+'m ago';}
function controlsCurrent(t,ttl){const n=Date.now()/1000-Number(t);return Number(t)>0&&n>=-5&&n<=ttl;}
function controlsPath(model,p){
 const checks=(model.checks||[]).filter(c=>(p.checks||[]).includes(c.id)),isMedia=p.id==='media';
 const at=isMedia?p.observed_at:checks.length?Math.min(...checks.map(c=>Number(c.observed_at)||0)):0;
 const ttl=isMedia?25:checks.length?Math.min(...checks.map(c=>c.max_age_seconds||180)):180;
 const modelFresh=isMedia&&p.critical_direct?!criticalReadFailed:model.available&&!model.stale&&controlsCurrent(model.observed_at,180);
 const firewall=(model.sources||[]).find(s=>s.id==='firewall');
 const proofFresh=!p.id.startsWith('boundary-')||p.status!=='verified'||(firewall?.status==='current'&&controlsCurrent(firewall.observed_at,firewall.max_age_seconds||300));
 const status=!at?'untested':!modelFresh||!controlsCurrent(at,ttl)||!proofFresh?'stale':p.status;
 const cadence=isMedia?10:p.id==='operator'?152:p.id.startsWith('boundary-')?900:null;
 const remaining=cadence?Math.ceil(Number(at)+cadence-Date.now()/1000):null;
 return {status,at,ttl,checks,next:!at?'No scheduled result':remaining===null?'Cadence not supplied':remaining>0?'Expected in '+(remaining<60?remaining+'s':Math.ceil(remaining/60)+'m'):'Expected check overdue',why:!at?'No source-side test evidence':!modelFresh?'Environment feed stale or unavailable':!proofFresh?'Firewall correlation feed expired':!controlsCurrent(at,ttl)?'Check evidence expired':p.id==='operator'?'Shared management access · listeners checked every 2m plus collector scheduling; Mac/WG1 leg not directly tested':p.id==='media'?'Supervisor every 10s · display every 5s · stale after 25s; outage behavior not tested':p.id.startsWith('boundary-')?checks.filter(c=>c.status==='verified').length+' firewall-correlated checks / '+checks.length+' checks; inspect scope':p.limit||p.detail};
}
function controlsPaths(model){return (model.intelligence?.paths||model.paths||[]).map(criticalPath).filter(p=>p.id==='operator'||controlsScope==='all'||controlsScope==='enterprise'||controlsScope==='dmz'&&['media','boundary-downloader'].includes(p.id)||['range','sandbox'].includes(controlsScope)&&p.id==='isolation');}
function controlsSignals(model){
 const signals=new Map();for(const p of controlsPaths(model)){const v=controlsPath(model,p);signals.set('path:'+p.id,{name:p.name,status:v.status});}
 const nodes=new Map((model.nodes||[]).map(n=>[n.id,n]));
 for(const i of model.incidents||[]){if(controlsScope!=='all'&&nodes.get(i.node)?.environment!==controlsScope)continue;signals.set('incident:'+i.id,{name:i.title,status:!model.stale&&controlsCurrent(i.observed_at,i.max_age_seconds||300)?i.status:'stale'});}
 return signals;
}
function controlsObserve(model,received=false){
 controlsLatest=model;if(received&&!model._fetch_failed)controlsFetchedAt=Date.now()/1000;
 const next=controlsSignals(model);
 if(controlsPrevious){for(const [id,v] of next){const old=controlsPrevious.get(id);if(old&&old.status!==v.status)controlsEvents.unshift({at:Date.now()/1000,name:v.name,from:old.status,to:v.status});}for(const [id,v] of controlsPrevious){if(id.startsWith('incident:')&&!next.has(id))controlsEvents.unshift({at:Date.now()/1000,name:v.name,from:v.status,to:'No longer reported'});}}
 controlsPrevious=next;controlsEvents=controlsEvents.slice(0,12);
}
function controlsStatusHTML(s){return '<span class="status '+(['passed','verified'].includes(s)?'good':['failed','degraded'].includes(s)?'bad':'warn')+'">'+esc(controlLabel(s))+'</span>';}
function controlsRefresh(){
 if(!document.querySelector('#controls-console')||!controlsLatest)return;
 const m=controlsLatest;controlsObserve(m);
 const text=(id,v)=>{const e=document.getElementById(id);if(e&&e.textContent!==v)e.textContent=v;};
 text('controls-poll',(m._fetch_failed?'Last page refresh failed · last received ':'Page data received ')+controlsAge(controlsFetchedAt)+' · polling every 15s while visible');
 text('controls-collector','Environment collector '+controlsAge(m.observed_at)+' · nominal interval '+(m.interval_seconds||'unreported')+'s');
 text('controls-model-state',m.stale||!controlsCurrent(m.observed_at,180)?'Collector stale / unavailable':'Collector current');
 for(const p of controlsPaths(m)){const v=controlsPath(m,p),row=document.querySelector('[data-controls-path="'+CSS.escape(p.id)+'"]');if(!row)continue;for(const [field,value] of Object.entries({status:controlLabel(v.status),checked:controlsAge(v.at),next:v.next,reason:v.why})){const e=row.querySelector('[data-path-'+field+']');if(e&&e.textContent!==value)e.textContent=value;}row.dataset.status=v.status;}
 const failures=[...controlsPrevious.values()].filter(v=>['failed','degraded','stale'].includes(v.status));
 const notice=document.getElementById('controls-attention-banner');if(notice){notice.hidden=!failures.length;const msg=failures.length+' items need attention: '+failures.slice(0,3).map(x=>x.name+' — '+controlLabel(x.status)).join('; ');if(notice.textContent!==msg)notice.textContent=msg;}
 const history=document.getElementById('controls-notifications');if(history){const html=controlsEvents.length?controlsEvents.map(e=>'<li><strong>'+esc(e.name)+'</strong> · '+esc(controlLabel(e.from))+' → '+esc(controlLabel(e.to))+' <time>'+esc(new Date(e.at*1000).toLocaleTimeString())+'</time></li>').join(''):'<li>No state changes observed during this page session.</li>';if(history.innerHTML!==html)history.innerHTML=html;}
 const count=document.getElementById('controls-notice-count');if(count)count.textContent=String(controlsEvents.length);
}
function controlsSelect(tab){controlsTab=tab;document.querySelectorAll('[data-controls-group]').forEach(e=>{e.hidden=e.dataset.controlsGroup!==tab;});document.querySelectorAll('[data-controls-tab]').forEach(e=>e.setAttribute('aria-selected',String(e.dataset.controlsTab===tab)));}
function controlsLayout(html,model,environment,updates){
 if(!model?.available)return html;
 if(controlsScope!==environment){controlsPrevious=null;controlsEvents=[];}controlsScope=environment;
 if(!controlsFetchedAt||controlsModelAt!==model.observed_at){controlsModelAt=model.observed_at;controlsObserve(model,true);}else controlsObserve(model);
 const t=document.createElement('template');t.innerHTML=html;
 const groups={attention:[],paths:[],systems:[],activity:[]},extra=[],metrics=[];
 for(const e of [...t.content.children]){
  if(e.classList.contains('headline'))continue;
  if(e.id==='model-expiry-note'){e.textContent='Some source evidence is stale. Check observation times and limits; controls remain available under their existing guards.';groups.attention.push(e.outerHTML);continue;}
  if(e.classList.contains('oi-workbench')){
   e.querySelector('.sectionhead')?.remove();e.querySelector('.oi-traffic-paths')?.closest('details')?.remove();
   for(const d of [...e.querySelectorAll(':scope > details')]){const label=d.querySelector('summary')?.textContent||'';groups[label.includes('recent changes')?'activity':label.includes('Recovery')?'systems':'paths'].push(d.outerHTML);d.remove();}
   groups.attention.push(e.outerHTML);continue;
  }
  const title=e.querySelector('h2')?.textContent||'';
  if(title==='Protected paths'){e.id='controls-protected-evidence';e.hidden=true;extra.push(e.outerHTML);continue;}
  if(title==='Needs attention')continue; // Existing richer diagnosis cards above retain the same incidents.
  if(e.classList.contains('model-metrics')){metrics.push(e.outerHTML);continue;}if(e.tagName==='DIALOG'){extra.push(e.outerHTML);continue;}
  const group=/inventory|Dependency|Recovery|recovery/.test(title)?'systems':/Changes|audit|Audit|delivery|Delivery/.test(title)?'activity':/Detection|coverage|Coverage|Sources/.test(title)?'paths':'attention';groups[group].push(e.outerHTML);
 }
 if(updates)groups.attention.unshift(updates);
 const rows=controlsPaths(model).map(p=>{const v=controlsPath(model,p);return '<tr data-controls-path="'+esc(p.id)+'" data-status="'+esc(v.status)+'"><td><strong>'+esc(p.name)+'</strong><small data-path-reason>'+esc(v.why)+'</small></td><td data-path-status>'+esc(controlLabel(v.status))+'</td><td data-path-checked>'+esc(controlsAge(v.at))+'</td><td data-path-next>'+esc(v.next)+'</td><td><button data-controls-evidence="'+esc(p.id)+'">Evidence</button></td></tr>';}).join('');
 groups.paths.unshift('<section class="workspace-section"><h2>Traffic paths & security boundaries</h2><p>Page refresh retrieves evidence; it does not execute a network check. Expected times are estimates, not confirmation a check ran.</p><div class="tablewrap"><table class="controls-path-table"><thead><tr><th>Path / scope</th><th>Result</th><th>Last checked</th><th>Next expected check</th><th>Details</th></tr></thead><tbody>'+rows+'</tbody></table></div></section>');
 groups.systems.unshift('<div class="controls-links"><button data-page="operations">Guarded power & maintenance actions ↗</button><button data-page="operations" data-operation-view="recovery">Recovery workflows ↗</button></div>');
 groups.activity.unshift('<div class="controls-links"><button data-page="operations">Requests, results & audit receipts ↗</button></div><section class="workspace-section"><h2>State changes this session</h2><p>Changes are observed while this page is open. Disappearing alerts mean no longer reported, not verified recovery. Persistent operation records remain in action history.</p><ol id="controls-notifications"></ol></section>');
 const nav=[['attention','Attention'],['paths','Traffic paths'],['systems','Systems & recovery'],['activity','Activity']];
 const output='<div id="controls-console"><div class="headline"><div><h1>Environment controls</h1><p>Current evidence, bounded actions and verifiable results.</p></div></div><div class="controls-timing"><span id="controls-poll"></span><span id="controls-collector"></span><strong id="controls-model-state"></strong></div><div id="controls-attention-banner" role="status" hidden></div><nav class="controls-tabs" role="tablist" aria-label="Environment controls">'+nav.map(([id,label])=>'<button role="tab" data-controls-tab="'+id+'" aria-controls="controls-'+id+'" aria-selected="'+(id===controlsTab)+'">'+label+(id==='activity'?' <span id="controls-notice-count">'+controlsEvents.length+'</span>':'')+'</button>').join('')+'</nav>'+metrics.join('')+nav.map(([id])=>'<div id="controls-'+id+'" data-controls-group="'+id+'" role="tabpanel" '+(id!==controlsTab?'hidden':'')+'>'+groups[id].join('')+'</div>').join('')+extra.join('')+'<dialog id="controls-evidence-dialog"><button data-controls-close>Close evidence</button><div id="controls-evidence-content"></div></dialog></div>';
 queueMicrotask(controlsRefresh);return output;
}
document.addEventListener('click',e=>{
 if(e.target?.id==='controls-evidence-dialog'){e.target.close();return;}
 const tab=e.target.closest('[data-controls-tab]');if(tab){controlsSelect(tab.dataset.controlsTab);controlsRefresh();return;}
 const dialog=document.getElementById('controls-evidence-dialog');if(e.target.closest('[data-controls-close]')||e.target===dialog){dialog?.close();return;}
 const button=e.target.closest('[data-controls-evidence]');if(!button||!controlsLatest||!dialog)return;
 const p=controlsPaths(controlsLatest).find(x=>x.id===button.dataset.controlsEvidence);if(!p)return;const v=controlsPath(controlsLatest,p);
 const content=document.getElementById('controls-evidence-content');content.innerHTML='<h2>'+esc(p.name)+'</h2>'+controlsStatusHTML(v.status)+'<p>'+esc(v.why)+'</p><p>Check observed '+esc(when(v.at))+' · evidence expires after '+v.ttl+' seconds.</p><p>This is the evidence snapshot when opened. Close and reopen to inspect newer results.</p>'+v.checks.map(c=>'<article><h3>'+esc(c.name)+'</h3>'+controlsStatusHTML(controlsCurrent(c.observed_at,c.max_age_seconds||180)&&!controlsLatest.stale?c.status:'stale')+'<p>'+esc(c.detail)+'</p><small>'+esc(when(c.observed_at))+'</small>'+firewallEvidence(c)+'</article>').join('')+(p.facts||[]).map(f=>'<p><strong>'+esc(f.label)+'</strong>: '+esc(v.status==='stale'?'Unverified — expired evidence':f.value)+'</p>').join('')+'<p>'+esc(p.limit||p.detail)+'</p>';
 dialog.showModal();
});
setInterval(controlsRefresh,1000);

export function render(model,environment,onChange,updates){return controlsLayout(renderLegacy(model,environment,onChange),model,environment,updates);}

let criticalReport=null,criticalReadFailed=false;
export function refreshCriticalPath(report,failed=false){criticalReadFailed=failed;if(report)criticalReport=report;controlsRefresh();}
function criticalPath(p){
 if(p.id!=='media'||!criticalReport)return p;
 return {...p,observed_at:criticalReport.observed_at,status:criticalReadFailed?'unknown':criticalReport.status==='online'?'verified':criticalReport.status==='fallback'?'failed':'unknown',facts:[['Tunnel probe',criticalReport.tunnel_probe_passed],['Gateway status',criticalReport.gateway_status],['Media acquisition',criticalReport.media_acquisition],['WAN fallback available',criticalReport.wan_fallback_available]].map(([label,value])=>({label,value:String(value??'Not reported')})),critical_direct:true};
}
