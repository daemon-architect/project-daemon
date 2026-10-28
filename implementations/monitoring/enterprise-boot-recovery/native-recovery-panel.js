function nativeRecoverySection(hosts){
 const tracked=hosts.filter(h=>Object.keys(h.native_boot_recovery||{}).length||Object.keys(h.archive_sync||{}).length);
 if(!tracked.length)return '';
 const blocks=tracked.map(h=>{
  const boot=h.native_boot_recovery,archive=h.archive_sync;let body='';
  if(boot&&Object.keys(boot).length){
   body+='<div class="native-recovery-block"><h4>'+esc(h.name)+' · Boot recovery</h4>';
   if(!boot.available)body+=status('Recovery evidence unavailable or stale','warn');
   else{
    body+=status(boot.state==='healthy'?'Boot checks complete':boot.state.replaceAll('_',' '),boot.state==='healthy'?'good':'warn');
    body+='<p class="native-recovery-meta">Checked '+esc(clock(boot.observed_at))+' · Checks every minute · '+esc(boot.start_attempt_count||0)+' start attempts in this check</p>';
    body+='<ul class="native-boot-decisions">'+(boot.checks||[]).map(r=>'<li><div><strong>'+esc(r.name)+'</strong><span>'+esc(r.state.replaceAll('_',' '))+'</span></div><p>'+esc(r.message||'Recovery inspection is in progress.')+'</p></li>').join('')+'</ul>';
    if(boot.events?.length)body+='<details><summary>Recent boot-recovery actions</summary><ul>'+boot.events.map(e=>'<li>'+esc(clock(e.at))+' · '+esc(e.name)+' · '+esc(e.event.replaceAll('_',' '))+'</li>').join('')+'</ul></details>';
   }
   body+='</div>';
  }
  if(archive&&Object.keys(archive).length){
   body+='<div class="native-recovery-block"><h4>'+esc(h.name)+' · Log archive</h4>';
   if(!archive.available)body+=status('Archive completion evidence unavailable or stale','warn');
   else{
    body+=status(archive.state==='healthy'?'Archive copy completed':archive.state.replaceAll('_',' '),['healthy','copying'].includes(archive.state)?'good':'warn');
    body+='<p>'+esc(archive.message||'Review archive delivery.')+'</p><p class="native-recovery-meta">Checked '+esc(clock(archive.observed_at))+' · Copies every 15 minutes<br>Last completed copy: '+esc(archive.last_completion_at?clock(archive.last_completion_at):'Not yet recorded')+' · Expected NAS mount '+(archive.source_verified?'verified':'not verified')+'</p>';
   }
   body+='</div>';
  }
  return body;
 }).join('');
 return '<details class="native-recovery-section"><summary>Boot and storage recovery</summary><p>Forge checks approved Enterprise boot starts every minute. The controller publishes these observations during its five-minute inspection.</p>'+blocks+'</details>';
}
