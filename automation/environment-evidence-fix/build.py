from pathlib import Path
p=Path(__file__).parent
helper=(p/'paths.js').read_text()
for name in ['environment.js','intelligence.js']:
 s=(p/(name+'.before')).read_text();lines=s.splitlines();matches=[i for i,l in enumerate(lines) if "<summary>Traffic paths & security boundaries" in l];assert len(matches)==1
 lines[matches[0]]=" '<details class=\"oi-section\"><summary>Traffic paths & security boundaries · evidence and limits</summary><div class=\"oi-traffic-paths\">'+trafficPaths(model)+'</div></details>'+"
 s='\n'.join(lines)+'\n';needle='function intelligenceRender(model,scope)' if name=='environment.js' else 'export function render(model,scope)';assert needle in s;s=s.replace(needle,helper+'\n'+needle,1)
 if name=='environment.js':
  s=s.replace('return intelligenceRender;','intelligenceRender.paths=trafficPaths;\nreturn intelligenceRender;',1)
  s+='\nexport function refreshTrafficEvidence(model){const panel=document.querySelector(".oi-traffic-paths");if(panel)panel.innerHTML=intelligenceView.paths(model);}\n'
 # Re-render just the path evidence as it expires, without replacing the open details element.
 s=s.replace('function trafficPaths(model){','let trafficModel=null;\nfunction trafficPaths(model){\n trafficModel=model;',1)
 s=s.replace("setInterval(()=>{for(const e", "setInterval(()=>{const panel=document.querySelector('.oi-traffic-paths');if(panel&&trafficModel)panel.innerHTML=trafficPaths(trafficModel);for(const e",1)
 (p/name).write_text(s)
s=(p/'command.js.before').read_text();needle=" const observedWAN=state.cache.shodan?.public_ip;";assert needle in s
s=s.replace(needle," if(state.page==='operate'&&environmentModule?.refreshTrafficEvidence)environmentModule.refreshTrafficEvidence(state.failures.has('environment')?{...state.cache.environment,stale:true}:state.cache.environment);\n"+needle)
s=s.replace('./environment.js?v=intelligence-20261014b','./environment.js?v=R52').replace('Version R51','Version R52');(p/'command.js').write_text(s)
s=(p/'index.html.before').read_text().replace('Version R51','Version R52').replace('/tag/phoenix/R51','/tag/phoenix/R52').replace('?v=R51','?v=R52');s=s.replace('<tbody>','<tbody><tr><td>R52</td><td>phoenix-R52</td><td>2026-10-19</td></tr>',1);(p/'index.html').write_text(s)
