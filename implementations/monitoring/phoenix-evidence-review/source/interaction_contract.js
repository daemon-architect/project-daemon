// Actual deployed function bodies; excerpt for tests, not a standalone app.
function canRender(){return !state.mapDragging&&!document.querySelector("dialog[open],details[open],[role=menu]:not([hidden]),[aria-haspopup][aria-expanded=true],#workspace button:hover,#workspace a:hover,#navigation a:hover,#workspace :active")&&!["INPUT","SELECT","TEXTAREA"].includes(document.activeElement?.tagName)&&!(document.getSelection?.()?.type==="Range")}

function flushPendingRender(){if(state.pending&&canRender()){state.pending=false;const y=scrollY,top=$("#workspace").scrollTop;render();$("#workspace").scrollTop=top;scrollTo(0,y)}}

function syncPageStatus(){
 const result=state.signedIn?pageDataStatus({signedIn:true,loading:state.loading,pending:state.pending,keys:neededSources(),failed:[...state.failures],loaded:[...fetchedAt.keys()],version:PHOENIX_UI_VERSION}):pageDataStatus({signedIn:false});
 $('#source-status').textContent=result.label;$('#source-status').dataset.state=result.kind;
}

function neededSources(){
 const sets={
  workqueue:["workQueue"],
  updates:["improvements"],
  operate:["environment","improvements"],
  command:['improvements','protonEgress','bandwidth','bandwidthActivity','inventory','services','security','coverage','operations','environment','mediaPipeline','wazuh'],
  services:['services'],availability:['services','inventory'],
  plex:['plex','plexHealth','mediaPipeline','services'],livetv:['mediaPipeline','plexHealth'],
  topology:['inventory','services','coverage','security','caladanNetwork','improvements'],
  records:['enterprise','improvements'],operations:['inventory','services','operations','recovery','traffic','improvements'],
  assets:state.assetView==='security'?['wazuh','inventory']:state.assetView==='media'?['plex','plexHealth','mediaPipeline','services']:state.assetView==='storage'?['arrakis','caladanNetwork','improvements','inventory','services']:state.assetView==='certificates'?['pki']:['inventory','services','operations'],
  investigations:state.stream==='cases'?['cases']:state.stream==='shodan'?['shodan']:state.stream==='monit'?['cerberus']:['security','coverage','inventory','services']
 };
 const keys=new Set(sets[state.page]||['inventory','services']);
 if(state.page==='topology'&&['checks','rollout'].includes(state.atlasView))for(const stage of rolloutStages)for(const key of stage.sources||[])keys.add(key);
 if(state.selected?.kind==='source')keys.add(state.selected.id);
 if(state.contextSystem){keys.add('inventory');keys.add('wazuh');}
 if(state.selected?.kind==='machine')for(const k of ['inventory','services','operations','coverage','environment'])keys.add(k);
 if(state.selected?.kind==='service')keys.add('services');
 if(state.selected?.kind==='job')keys.add('operations');
 if(state.selected?.kind==='pending')keys.add('enterprise');
 return [...keys].filter(k=>Object.hasOwn(endpoints,k));
}
