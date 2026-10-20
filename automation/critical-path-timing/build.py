from pathlib import Path
p=Path(__file__).parent
s=(p/'environment.js.before').read_text();s+='''
let criticalReport=null,criticalReadFailed=false;
export function refreshCriticalPath(report,failed=false){criticalReadFailed=failed;if(report)criticalReport=report;controlsRefresh();}
function criticalPath(p){
 if(p.id!=='media'||!criticalReport)return p;
 return {...p,observed_at:criticalReport.observed_at,status:criticalReadFailed?'unknown':criticalReport.status==='online'?'verified':criticalReport.status==='fallback'?'failed':'unknown',facts:[['Tunnel probe',criticalReport.tunnel_probe_passed],['Gateway status',criticalReport.gateway_status],['Media acquisition',criticalReport.media_acquisition],['WAN fallback available',criticalReport.wan_fallback_available]].map(([label,value])=>({label,value:String(value??'Not reported')})),critical_direct:true};
}
'''
s=s.replace("const ttl=isMedia?45:","const ttl=isMedia?25:")
s=s.replace("const modelFresh=model.available&&!model.stale&&controlsCurrent(model.observed_at,180);","const modelFresh=isMedia&&p.critical_direct?!criticalReadFailed:model.available&&!model.stale&&controlsCurrent(model.observed_at,180);")
s=s.replace("const cadence=p.id==='operator'?152:","const cadence=isMedia?10:p.id==='operator'?152:")
s=s.replace("'Expected in '+Math.ceil(remaining/60)+'m'","'Expected in '+(remaining<60?remaining+'s':Math.ceil(remaining/60)+'m')")
s=s.replace("'Tunnel verifier and acquisition gate; outage behavior not tested'","'Supervisor every 10s · display every 5s · stale after 25s; outage behavior not tested'")
s=s.replace("(model.intelligence?.paths||model.paths||[]).filter(p=>","(model.intelligence?.paths||model.paths||[]).map(criticalPath).filter(p=>")
(p/'environment.js').write_text(s)
s=(p/'command.js.before').read_text().replace('./environment.js?v=R54','./environment.js?v=R55').replace('Version R54','Version R55')
s+='''
let criticalPollBusy=false;
async function refreshCriticalTrafficPath(){
 if(criticalPollBusy||state.page!=='operate'||!state.signedIn||document.hidden||state.refreshPaused||!environmentModule?.refreshCriticalPath)return;
 criticalPollBusy=true;
 try{const report=await request('proton-egress');if(state.signedIn&&state.page==='operate')environmentModule.refreshCriticalPath(report,false);}
 catch(error){environmentModule?.refreshCriticalPath(null,true);}
 finally{criticalPollBusy=false;}
}
setInterval(refreshCriticalTrafficPath,5000);
'''
(p/'command.js').write_text(s)
s=(p/'index.html.before').read_text().replace('Version R54','Version R55').replace('/tag/phoenix/R54','/tag/phoenix/R55').replace('?v=R54','?v=R55');s=s.replace('<tbody>','<tbody><tr><td>R55</td><td>phoenix-R55</td><td>2026-10-19</td></tr>',1);(p/'index.html').write_text(s)
