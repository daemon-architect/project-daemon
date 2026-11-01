// Configured segments are not live connectivity or firewall-policy evidence.
const escape=v=>String(v??'Not recorded').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const legacyScope={20:'enterprise',80:'enterprise',60:'range',160:'sandbox',70:'dmz'};
export function networkSegments(configuration,scope='all',guests=[]){
 if(configuration?.schema!=='daemon.network-topology.v1'||!Array.isArray(configuration.zones))return [];
 const inventory=Array.isArray(guests)?guests:[];
 return configuration.zones.filter(z=>z&&Number.isInteger(z.vlan)&&z.vlan>0&&z.vlan<4095&&(scope==='all'||String(z.environment||legacyScope[z.vlan]||'').toLowerCase()===scope)).map(z=>({...z,members:inventory.filter(g=>g&&!g.template&&Number.isInteger(g.vmid)&&(Array.isArray(g.interfaces)?g.interfaces:[]).some(n=>n&&n.bridge===z.bridge&&(Number(n.vlan)===z.vlan||z.host_only===true&&n.vlan==null)))}));
}
export function networkContextHTML(configuration,scope,guests,{current=false,observed='Not observed'}={}){
 const segments=networkSegments(configuration,scope,guests),names={all:'All environments',enterprise:'Enterprise',range:'Range',sandbox:'Sandbox',dmz:'DMZ'};
 let html='<span class="eyebrow">NETWORK DEFINITIONS</span><h2>'+escape(names[scope]||scope)+'</h2><p>Configured networks and guest attachments. These definitions do not prove packet forwarding or effective firewall permissions.</p><p class="count">Inventory '+escape(current?'observed '+observed:'unavailable or stale; member power states are unverified')+'</p>';
 if(!segments.length)return html+'<p class="empty">No network definition is configured for this selection.</p>';
 for(const z of segments){
  html+='<details class="prose network-definition" data-configured-vlan="'+z.vlan+'"><summary>'+escape(z.name)+' · VLAN '+z.vlan+' · '+z.members.length+' guest attachments</summary><p>'+escape(z.purpose)+'</p>';
  for(const [label,value] of [['Subnet',z.subnet],['Forge bridge',z.bridge],['Routing model',z.host_only===true?'Host-only definition; no gateway configured':z.host_only===false?'Routed definition; effective access needs policy evidence':'Not configured']])html+='<div class="event-fact"><strong>'+label+'</strong><p>'+escape(value)+'</p></div>';
  for(const asset of (Array.isArray(z.assets)?z.assets:[]).slice(0,32)){
   html+='<p><strong>'+escape(asset.name)+'</strong> · '+escape(asset.role)+'</p>';
   const link=asset.configured_link;
   if(link)html+='<p class="count">Configured link: '+escape(link.mode)+' · '+escape(link.member_count)+' × '+escape(link.member_rate_mbps)+' Mb/s. Current negotiation requires separate link evidence.</p>';
   if(asset.link_evidence==='caladan-network-current.json')html+='<button data-source="caladanNetwork">Inspect current Caladan links ↗</button>';
  }
  html+='<h3>Attached guests</h3>'+(z.members.length?z.members.map(g=>'<p><button class="linkbutton" data-machine="'+g.vmid+'">'+escape(g.name)+'</button> · '+escape(current?g.status:'Unverified')+'</p>').join(''):'<p>No matching guest attachments in the loaded inventory.</p>')+'</details>';
 }
 return html;
}
