function clarityOverview(){
 const now=Date.now()/1000, cache=state.cache;
 const current=(key,data,limit)=>!!data&&!state.failures.has(key)&&Number(data.observed_at)>0&&now-Number(data.observed_at)>=0&&now-Number(data.observed_at)<limit;
 const stamp=data=>data?.observed_at?'Checked '+clock(data.observed_at):'No observation received';
 const services=availabilityServices(state.scope),serviceFresh=current('services',cache.services,180);
 const failed=services.filter(s=>serviceState(s)==='unreachable').length,held=services.filter(s=>serviceState(s)==='held').length;
 const updates=cache.improvements?.internet_updates,updateFresh=current('improvements',updates,1800);
 const media=cache.mediaPipeline,mediaFresh=current('mediaPipeline',media,180),checks=media?.checks||[],mediaReview=checks.filter(c=>c.status!=='healthy').length;
 const rows=[
  {name:'Service checks · '+environments[state.scope],value:!serviceFresh?'Status unavailable':failed+' unreachable · '+held+' held',detail:!serviceFresh?'Refresh service evidence before relying on counts.':services.length+' configured checks. Stopped systems are listed separately.',time:stamp(cache.services),route:'availability',action:'Inspect services',tone:!serviceFresh||failed||held?'warn':'good'},
  {name:'Enterprise updates',value:!updateFresh?'Status unavailable':updates.maintenance_hold?'Installations held':updates.state==='ready'?'Scheduled updates ready':'Review update results',detail:updates?.maintenance_hold?'Migration hold remains active. Checks continue; reboots are coordinated.':'Open per-system schedules, results and pending reboots.',time:stamp(updates),route:'updates',action:'View update results',tone:!updateFresh||updates?.maintenance_hold||updates?.state!=='ready'?'warn':'good'},
  {name:'Media pipeline',value:!mediaFresh?'Status unavailable':mediaReview+' checks need review',detail:!mediaFresh?'Current download and import health cannot be confirmed.':mediaReview?checks.filter(c=>c.status!=='healthy').slice(0,2).map(c=>String(c.name||'Check')+': '+String(c.detail||c.status)).join(' · ').slice(0,230):'Download, import and library checks passed; playback is a separate check.',time:stamp(media),route:'plex',action:'Inspect media checks',tone:!mediaFresh||mediaReview?'warn':'good'},
 ];
 return '<section class="clarity-overview" aria-labelledby="clarity-title"><div class="sectionhead"><h2 id="clarity-title">Operational status</h2><a href="#workqueue">Work queue ↗</a></div><p class="count">Service checks follow the selected environment; update and media status cover shared infrastructure.</p><div class="clarity-grid">'+rows.map(r=>'<button class="clarity-item '+r.tone+'" data-page="'+r.route+'"><span class="clarity-label">'+esc(r.name)+'</span><strong>'+esc(r.value)+'</strong><span class="clarity-detail">'+esc(r.detail)+'</span><span class="clarity-foot"><time>'+esc(r.time)+'</time><span>'+esc(r.action)+' ↗</span></span></button>').join('')+'</div></section>';
}
