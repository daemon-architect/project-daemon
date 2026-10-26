function autonomyPanel(a={}){
 const current=a.available===true&&Number(a.observed_at)>0&&Date.now()/1000-Number(a.observed_at)>=-5&&Date.now()/1000-Number(a.observed_at)<600;
 const hosts=Array.isArray(a.hosts)?a.hosts:[];
 const issues=hosts.flatMap(h=>(h.issues||[]).map(i=>({host:h.name,attribution:h.integrity_attribution,...i})));
 const days=Math.max(0,Number(a.healthy_observation_seconds)||0)/86400;
 return '<section class="coverage-health"><h3>Unattended operation</h3>'+status(!current?'Inspection unavailable or stale':issues.length?'Automation needs attention':'Registered workflows passed',current&&!issues.length?'good':'warn')+
 '<p>'+esc(hosts.length)+' Enterprise hosts · '+esc(hosts.reduce((n,h)=>n+(Number(h.timer_count)||0),0))+' scheduled checks · Last inspected '+esc(clock(a.observed_at))+'.</p>'+
 '<p>Continuous healthy observations: '+esc(days.toFixed(1))+' / 7 days. Recovery tests and application acceptance are separate completion gates.</p>'+
 '<details><summary>Findings and affected systems ('+esc(issues.length)+')</summary>'+issues.slice(0,100).map(i=>'<p><strong>'+esc(i.host)+'</strong> · '+esc(i.unit||'Host inspection')+'<br>'+esc(i.reason)+' · '+esc(i.kind)+(i.kind==='security_finding'&&i.attribution?.available?'<br>Integrity attribution: '+esc(i.attribution.entries)+' files · '+esc(i.attribution.counts?.rpm_content_match||0)+' package-content matches · '+esc(i.attribution.counts?.rpm_content_difference||0)+' content differences · '+esc(i.attribution.status)+' · '+esc(clock(i.attribution.observed_at)):'')+'</p>').join('')+
 (!issues.length?'<p>'+(current?'No findings in the registered workflow checks.':'No current result; health cannot be inferred.')+'</p>':'')+
 '<details><summary>Application recovery checks</summary>'+hosts.filter(h=>h.application_recovery?.available).map(h=>'<p><strong>'+esc(h.name)+'</strong> · '+esc(clock(h.application_recovery.observed_at))+'<br>'+h.application_recovery.checks.map(r=>esc(r.unit)+' · '+esc(r.action.replaceAll('_',' '))+(r.after_state?' · '+esc(r.after_state):'')).join('<br>')+'</p>').join('')+'</details>'+
 '<p>Read-only inspection runs every five minutes. Integrity findings do not reset baselines, and this inspection does not restart applications. A separate bounded worker may start failed allowlisted services; manual stops are preserved.</p></details></section>';
}
