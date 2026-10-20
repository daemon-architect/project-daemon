// Presentation only. Existing collection, authorization and action gates remain authoritative.
let controlsTab='attention',controlsFetchedAt=0,controlsModelAt=0,controlsPrevious=null,controlsEvents=[],controlsLatest=null,controlsScope='all';
function controlLabel(s){return ({passed:'Verified',verified:'Verified',current:'Verified',reachable:'Verified',running:'Verified',available:'Verified',partial:'Partial',consistent:'Partial',failed:'Failed',degraded:'Failed',offline:'Offline',unknown:'Not verified',stale:'Stale',untested:'Not tested',stopped:'Offline'})[s]||String(s||'Not verified');}
function controlsAge(t){if(!Number(t))return 'Not recorded';const n=Math.max(0,Math.round(Date.now()/1000-Number(t)));return n<60?n+'s ago':n<3600?Math.floor(n/60)+'m '+n%60+'s ago':Math.floor(n/3600)+'h '+Math.floor(n%3600/60)+'m ago';}
function controlsCurrent(t,ttl){const n=Date.now()/1000-Number(t);return Number(t)>0&&n>=-5&&n<=ttl;}
function controlsPath(model,p){
 const checks=(model.checks||[]).filter(c=>(p.checks||[]).includes(c.id)),isMedia=p.id==='media';
 const at=isMedia?p.observed_at:checks.length?Math.min(...checks.map(c=>Number(c.observed_at)||0)):0;
 const ttl=isMedia?45:checks.length?Math.min(...checks.map(c=>c.max_age_seconds||180)):180;
 const modelFresh=model.available&&!model.stale&&controlsCurrent(model.observed_at,180);
 const firewall=(model.sources||[]).find(s=>s.id==='firewall');
 const proofFresh=!p.id.startsWith('boundary-')||p.status!=='verified'||(firewall?.status==='current'&&controlsCurrent(firewall.observed_at,firewall.max_age_seconds||300));
 const status=!at?'untested':!modelFresh||!controlsCurrent(at,ttl)||!proofFresh?'stale':p.status;
 const cadence=p.id.startsWith('boundary-')?900:null;
 const remaining=cadence?Math.ceil(Number(at)+cadence-Date.now()/1000):null;
 return {status,at,ttl,checks,next:!at?'No scheduled result':remaining===null?'Cadence not supplied':remaining>0?'Expected in '+Math.ceil(remaining/60)+'m':'Expected check overdue',why:!at?'No source-side test evidence':!modelFresh?'Environment feed stale or unavailable':!proofFresh?'Firewall correlation feed expired':!controlsCurrent(at,ttl)?'Check evidence expired':p.id==='operator'?'Listener checks only; full client path unverified':p.id==='media'?'Tunnel verifier and acquisition gate; outage behavior not tested':p.id.startsWith('boundary-')?checks.filter(c=>c.status==='verified').length+' firewall-correlated checks / '+checks.length+' checks; inspect scope':p.limit||p.detail};
}
function controlsPaths(model){return (model.intelligence?.paths||model.paths||[]).filter(p=>controlsScope==='all'||controlsScope==='enterprise'||controlsScope==='dmz'&&['media','boundary-downloader'].includes(p.id)||['range','sandbox'].includes(controlsScope)&&p.id==='isolation');}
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
 const tab=e.target.closest('[data-controls-tab]');if(tab){controlsSelect(tab.dataset.controlsTab);controlsRefresh();return;}
 const dialog=document.getElementById('controls-evidence-dialog');if(e.target.closest('[data-controls-close]')||e.target===dialog){dialog?.close();return;}
 const button=e.target.closest('[data-controls-evidence]');if(!button||!controlsLatest||!dialog)return;
 const p=controlsPaths(controlsLatest).find(x=>x.id===button.dataset.controlsEvidence);if(!p)return;const v=controlsPath(controlsLatest,p);
 const content=document.getElementById('controls-evidence-content');content.innerHTML='<h2>'+esc(p.name)+'</h2>'+controlsStatusHTML(v.status)+'<p>'+esc(v.why)+'</p><p>Check observed '+esc(when(v.at))+' · evidence expires after '+v.ttl+' seconds.</p><p>This is the evidence snapshot when opened. Close and reopen to inspect newer results.</p>'+v.checks.map(c=>'<article><h3>'+esc(c.name)+'</h3>'+controlsStatusHTML(controlsCurrent(c.observed_at,c.max_age_seconds||180)&&!controlsLatest.stale?c.status:'stale')+'<p>'+esc(c.detail)+'</p><small>'+esc(when(c.observed_at))+'</small>'+firewallEvidence(c)+'</article>').join('')+(p.facts||[]).map(f=>'<p><strong>'+esc(f.label)+'</strong>: '+esc(v.status==='stale'?'Unverified — expired evidence':f.value)+'</p>').join('')+'<p>'+esc(p.limit||p.detail)+'</p>';
 dialog.showModal();
});
setInterval(controlsRefresh,1000);
