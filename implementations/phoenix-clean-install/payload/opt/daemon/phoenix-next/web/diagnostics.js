// Explicit, bounded evidence fields only. Never render arbitrary source objects.
const esc=v=>String(v??'Not reported').slice(0,1400).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const yes=v=>v===true?'Yes':v===false?'No':'Not reported';
export function diagnosticHTML(key,d={},focus=''){
 const rows=[],notes=[],next=[];const add=(label,value)=>{if(value!==undefined&&value!==null&&value!=='')rows.push([label,value]);};
 if(key==='protonEgress'){
  add('Collector finding',d.message);add('Gateway status',d.gateway_status);add('VPN interface up',yes(d.interface_up));add('Tunnel probe passed',yes(d.tunnel_probe_passed));add('Proton reachable',yes(d.proton_reachable));add('Packet loss',d.gateway_loss);add('Gateway latency',d.gateway_delay);add('Handshake age (seconds)',d.handshake_age_seconds);add('ISP fallback available',yes(d.wan_fallback_available));
  notes.push(d.interface_up===false?'The VPN interface is reported down.':d.tunnel_probe_passed===false?'The tunnel probe failed; the record does not establish whether the provider or the local path caused it.':'Gateway and probe results describe the observed connection; they do not prove every client uses the same route.');
  next.push('Compare the gateway loss, latency and handshake age in Cerberus. Media acquisition must remain gated while Proton is unverified.');
 }else if(key==='mediaPipeline'){
  const checks=Array.isArray(d.checks)?d.checks:[];
  const selected=checks.filter(c=>!focus||c.name===focus||focus==='Download storage'&&/stor|capacity|staging/i.test(c.name)||focus==='Download VPN'&&/privacy/i.test(c.name));
  for(const c of (selected.length?selected:checks).slice(0,35))add(c.name+' · '+c.status,c.detail);
  const apps=d.automation?.apps||{};
  for(const name of ['radarr','sonarr','prowlarr']){
   if(focus&&!focus.toLowerCase().includes(name))continue;
   const app=apps[name]||{};
   for(const w of (app.warnings||[]).slice(0,15))add(name+' · '+(w.type||'notice'),w.message);
   if(app.available===false)add(name,'Application API unavailable; no current application-level diagnosis was collected.');
  }
  for(const [name,job] of [['Media import',d.automation?.['media-import']],['Library safety scanning',d.automation?.['plex-library-safety']]]){
   if(job&&(!focus||focus===name)){add(name+' worker result',job.worker?.Result);add(name+' worker state',job.worker?.ActiveState);add(name+' state',job.state);}
  }
  if(!focus||/download|storage|capacity|staging/i.test(focus)){add('SABnzbd API responding',yes(d.downloader?.api_ok));add('Queue state',d.downloader?.queue?.status);add('Queue paused',yes(d.downloader?.queue?.paused));add('Capacity protection',d.downloader?.capacity_guard?.reason);add('VPN gate finding',d.downloader?.vpn?.reason);}
  notes.push('Application messages below the health check explain its notice count. A failed worker state alone does not establish the failing command or file; if that evidence is absent, the cause is not yet collected.');
  next.push('Open the named application’s System / Health view for its live notice. For a failed automation worker, inspect that worker’s current service log before retrying it.');
 }else if(key==='plexHealth'){
  for(const issue of (d.issues||[]).slice(0,20))add('Reported issue',issue);
  add('Indexing state',d.automatic_indexing?.state);add('Pending libraries',d.automatic_indexing?.pending_libraries);add('Indexing finding',d.automatic_indexing?.reason);add('Trusted HTTPS',yes(d.trusted_tls));add('Media mount verified',yes(d.media_mount_verified));add('Backup success',yes(d.backup?.success));add('Restore verified',yes(d.backup?.restore_verified));
 }else if(key==='caladanNetwork'){
  add('Active storage interface',d.active);for(const m of (d.members||[]).slice(0,8))add(m.name,[m.link,m.speed,m.name===d.active?'Active member':'Standby member'].filter(Boolean).join(' · '));
  notes.push('An active 1 Gb member explains reduced available link speed. A down 10 Gb member does not by itself identify whether the card, cable or switch port failed.');
 }else if(key==='plex'){
  add('Session collection available',yes(d.sessions_available));add('Reported sessions',d.sessions_total_reported);add('Stream bandwidth (bits/second)',d.estimated_playback_bandwidth_bps);add('Metrics delivery verified',yes(d.metrics_delivery_verified));add('Collector finding',d.ip_note);
  for(const s of (d.sessions||[]).slice(0,20))add(s.user||'Viewer',[s.title,s.state,s.decision,s.ip].filter(Boolean).join(' · '));
 }else if(key==='environment'){
  for(const c of (d.defense||[]).slice(0,8))add(c.name+' · '+c.status,c.detail);
  for(const i of (d.incidents||[]).slice(0,25))add(i.title,i.detail);
 }else{
  add('Reported reason',d.reason);add('Collector message',d.message);
  for(const c of (Array.isArray(d.checks)?d.checks:[]).slice(0,25))add(c.name||c.id,c.detail||c.reason);
 }
 if(!rows.length)notes.push('This source has not supplied a diagnostic reason. The indicator cannot establish the underlying cause from the available evidence.');
 return '<section class="indicator-evidence"><h3>What the evidence says</h3>'+rows.map(([k,v])=>'<div class="event-fact"><strong>'+esc(k)+'</strong><p>'+esc(v)+'</p></div>').join('')+notes.map(v=>'<p>'+esc(v)+'</p>').join('')+(next.length?'<h3>Next check</h3>'+next.map(v=>'<p>'+esc(v)+'</p>').join(''):'')+'</section>';
}
