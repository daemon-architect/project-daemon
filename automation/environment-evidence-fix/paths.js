function trafficPaths(model){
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
