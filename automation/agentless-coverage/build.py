from pathlib import Path
import re

def build(source):
 s=source
 old="function agentStatus(h){if(data.stale||!data.fleet_available)return 'Unknown · Fleet unavailable or stale';if(!h.agents.length)return 'No matching Fleet registration';return h.agents.map(a=>(a.status||'Unknown')+' · '+(a.name||'Unnamed')).join('; ')}"
 new="""function applianceAgentless(h){return ['arrakis','caladan','cerberus','relayx'].includes(String(h.name||'').toLowerCase().split('.')[0])&&!h.agents.length}
function agentStatus(h){const appliance=applianceAgentless(h);if(data.stale||!data.fleet_available)return appliance?'Agentless policy · current coverage unverified':'Unknown · Fleet unavailable or stale';if(appliance)return 'Agentless appliance · no Elastic endpoint agent';if(!h.agents.length)return 'Unenrolled / unmatched · endpoint coverage unverified';return h.agents.map(a=>(a.status||'Unknown')+' · '+(a.name||'Unnamed')).join('; ')}"""
 assert old in s;s=s.replace(old,new)
 old="metric==='all'||(metric==='online'";assert old in s;s=s.replace(old,"metric==='all'||(metric==='agentless'&&applianceAgentless(h))||(metric==='online'")
 s=s.replace('<dt>Agent coverage</dt>','<dt>Elastic endpoint coverage</dt>')
 old="+h.agents.map(a=>esc(a.name)+' — '+esc(date(a.last_checkin))).join('<br>')+"
 assert old in s;s=s.replace(old,"+(h.agents.length?h.agents.map(a=>esc(a.name)+' — '+esc(date(a.last_checkin))).join('<br>'):'None · no matching endpoint agent')+")
 old="+'</dd></dl><p class=\"muted\">*Counts"
 assert old in s;s=s.replace(old,"+'</dd></dl>'+(applianceAgentless(h)?'<p class=\"warn\">Agentless appliance: remote logs and observed network traffic only. Elastic endpoint process/file telemetry and prevention are not provided. Log delivery is reported separately and does not imply an installed agent.</p>':'')+'<p class=\"muted\">*Counts")
 old="[hosts.filter(h=>h.log_evidence.length).length,'Systems with host-log evidence','logs']"
 assert old in s;s=s.replace(old,"[hosts.filter(applianceAgentless).length,'Agentless appliances','agentless'],"+old)
 s=s.replace("logs:'Systems contributing host-log evidence'","agentless:'Agentless appliances · remote evidence only',logs:'Systems contributing host-log evidence'")
 s=s.replace("'Sources responding'","'Collectors responding · agent coverage varies by system'")
 return s

if __name__=='__main__':
 p=Path(__file__).parent
 (p/'workbench.js').write_text(build((p/'workbench.js.before').read_text()))
 s=(p/'index.html.before').read_text().replace('/soc/workbench.js"','/soc/workbench.js?v=R50"')
 s=s.replace('<th>Elastic Agent</th>','<th>Endpoint coverage / agentless</th>')
 (p/'index.html').write_text(s)
