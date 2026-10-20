function applianceRoutes(h){
 if(!['arrakis','caladan','cerberus','relayx'].includes(String(h.name||'').toLowerCase().split('.')[0]))return '<small>Inspect agent policy and evidence</small>';
 const norm=n=>String(n||'').toLowerCase().split('.')[0],name=norm(h.name),w=data.reportingWazuh||{},n=w.network_coverage||{},a=(w.endpoint_coverage?.agents||[]).find(x=>norm(x.name)===name),s=(n.sources||[]).find(x=>norm(x.name)===name);
 const current=x=>x?.available&&Number.isFinite(Number(x.observed_at))&&Date.now()/1000-Number(x.observed_at)>=0&&Date.now()/1000-Number(x.observed_at)<180;
 const logCurrent=!data.stale&&data.ingest_available&&!data.ingest?.timed_out&&!data.ingest?.failed_shards;
 const latest=(h.log_evidence||[]).map(x=>x.last_seen).filter(Boolean).sort().at(-1);
 const onion=logCurrent?(latest?'Indexed host logs · latest '+date(latest):'No matching host logs in the observation window'):'Receipt unverified · evidence stale/unavailable';
 let wazuh;
 if(name==='cerberus')wazuh='Native Wazuh agent → Enterprise Wazuh (WAZUH-01)<br><small>'+esc(current(w.endpoint_coverage)&&a?'Agent '+a.status:'Agent status unverified · stale/unavailable')+'</small>';
 else wazuh='LOG-01 collector → Enterprise Wazuh (WAZUH-01)<br><small>'+esc(current(n)&&s?(s.watched_files?s.interval_events+' events read in last interval · arrival '+date(s.last_log_at):'No source files watched'):'Collection unverified · stale/unavailable')+'</small>';
 return '<div>Via LOG-01 → Security Onion (ARGUS-01)<br><small>'+esc(onion)+'</small></div><div style="margin-top:10px">'+wazuh+'</div>';
}
