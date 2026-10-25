// Additive host views: guest action authorization remains unchanged.
function clusterHostInventory(storageOnly=false){
 if(!['all','enterprise'].includes(state.scope))return '';
 const inv=state.cache.inventory,hosts=inv?.hosts||[];
 const current=freshness(inv).kind==='good'&&!state.failures.has('inventory');
 if(!hosts.length)return '<section class="prose"><h2>Cluster hosts</h2><p>Cluster-member inventory has not arrived. Host state is unknown.</p></section>';
 return '<section class="cluster-host-inventory"><div class="sectionhead"><h2>'+ (storageOnly?'Storage by hypervisor':'Physical hypervisors')+'</h2><span>'+esc(freshness(inv).label)+' · '+esc(clock(inv?.observed_at))+'</span></div>'+hosts.filter(h=>!state.search||h.node.toLowerCase().includes(state.search.toLowerCase())).map(h=>{
  const host=h.host||{},mem=host.memory||{},cpu=host.cpuinfo||{};
  const health=current?h.status:'unknown';
  const name=String(h.node||'Unknown');
  let body='<h3>'+esc(name)+' · '+status(health,health==='online'?'good':'warn')+'</h3>';
  if(storageOnly){
   body+=table(['Storage','Type','Availability','Used','Free','Total','Scope'],(h.storage||[]).map(p=>'<tr><td>'+esc(p.storage)+'</td><td>'+esc(p.type)+'</td><td>'+esc(current?(p.active?'Available':'Unavailable'):'Unknown / stale')+'</td><td>'+bytes(p.used)+'</td><td>'+bytes(p.avail)+'</td><td>'+bytes(p.total)+'</td><td>'+esc(p.shared?'Shared storage reference':'Host-local')+'</td></tr>'));
  }else{
   body+=table(['Platform','CPU threads','Memory','Root free','Network'],['<tr><td>'+esc(host.pveversion||'Unavailable')+'</td><td>'+esc(cpu.cpus??'Unknown')+'</td><td>'+bytes(mem.total)+'</td><td>'+bytes(host.rootfs?.avail)+'</td><td>'+esc((h.network||[]).filter(n=>n.active).map(n=>n.iface).join(', ')||'Not observed')+'</td></tr>']);
  }
  return '<article class="prose">'+body+'</article>';
 }).join('')+'<p class="count">Shared storage is listed per host; these capacities must not be added together. Cluster membership does not imply automatic guest failover. Guest controls retain their existing authorization.</p></section>';
}
const assetsBeforeClusterInventory=assets;
assets=function(){const content=assetsBeforeClusterInventory();return (!state.assetView||state.assetView==='machines')?content+clusterHostInventory(false):content;};
const storageBeforeClusterInventory=storageView;
storageView=function(){return storageBeforeClusterInventory()+clusterHostInventory(true);};
