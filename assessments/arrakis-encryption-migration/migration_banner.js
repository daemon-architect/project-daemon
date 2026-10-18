function migrationFailureBanner(){
 const model=state.cache.environment;if(!model)return '';
 const stale=Date.now()/1000-Number(model.observed_at||0)>180;
 const issues=(model.incidents||[]).filter(i=>String(i.id).startsWith('migration:'));
 if(!issues.length&&!stale)return '';
 const rows=stale?[{title:'Arrakis backup monitoring is stale',detail:'Current backup health cannot be confirmed. Open Operate to inspect the evidence.'}]:issues;
 return '<section role="alert" aria-live="assertive" style="border:1px solid #ed8b83;border-left:4px solid #ed8b83;padding:16px 20px;margin:0 0 18px;background:#2a151b;border-radius:8px"><strong style="color:#ffb9b1">Arrakis recovery copy — attention required</strong>'+rows.slice(0,6).map(i=>'<p style="margin:8px 0"><b>'+esc(i.title)+'</b><br>'+esc(i.detail)+'</p>').join('')+'<small>Open Operate → Checks needing attention for evidence. Original Arrakis data remains in place.</small></section>';
}
