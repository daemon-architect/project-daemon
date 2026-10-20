from pathlib import Path
p=Path(__file__).parent
s=(p/'environment.js.before').read_text()
old='export function render(model,environment,onChange){';assert old in s;s=s.replace(old,'function renderLegacy(model,environment,onChange){',1)
s+='\n'+(p/'controls.js').read_text()+"\nexport function render(model,environment,onChange,updates){return controlsLayout(renderLegacy(model,environment,onChange),model,environment,updates);}\n"
old='export function refreshTrafficEvidence(model){const panel=';assert old in s
s=s.replace(old,'export function refreshTrafficEvidence(model){current=model;controlsObserve(model,true);controlsRefresh();const panel=')
s=s.replace("/next/environment.css?v=intelligence-20261014b","/next/environment.css?v=R53")
# Both original badge helpers use the same human-facing vocabulary.
s=s.replace("+esc(value)+'</span>'","+esc(controlLabel(value))+'</span>'").replace("+esc(s)+'</span>'","+esc(controlLabel(s))+'</span>'")
s=s.replace("e.textContent='unknown'","e.textContent='Stale'")
(p/'environment.js').write_text(s)
(p/'environment.css').write_text((p/'environment.css.before').read_text()+'\n'+(p/'controls.css').read_text())
s=(p/'command.js.before').read_text().replace('./environment.js?v=R52','./environment.js?v=R53').replace('Version R52','Version R53');s=s.replace('function environmentView(){return internetUpdatePanel()+environmentViewWithoutUpdates();}','function environmentView(){return environmentViewWithoutUpdates();}')
s=s.replace('environmentModule.render(state.cache.environment,state.scope,()=>{const y=scrollY;render();scrollTo(0,y)});','environmentModule.render(state.cache.environment,state.scope,()=>{const y=scrollY;render();scrollTo(0,y)},internetUpdatePanel());')
s=s.replace("{...state.cache.environment,stale:true}","{...state.cache.environment,stale:true,_fetch_failed:true}")
s=s.replace("environmentModule.render(state.cache.environment,state.scope","environmentModule.render(state.failures.has('environment')?{...state.cache.environment,stale:true,_fetch_failed:true}:state.cache.environment,state.scope")
(p/'command.js').write_text(s)
s=(p/'index.html.before').read_text().replace('Version R52','Version R53').replace('/tag/phoenix/R52','/tag/phoenix/R53').replace('?v=R52','?v=R53');s=s.replace('<tbody>','<tbody><tr><td>R53</td><td>phoenix-R53</td><td>2026-10-19</td></tr>',1);(p/'index.html').write_text(s)
