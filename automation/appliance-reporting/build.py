from pathlib import Path
p=Path(__file__).parent
s=(p/'workbench.js.before').read_text()
needle="data=await api('soc/coverage');";assert needle in s
s=s.replace(needle,needle+"data.reportingWazuh=await api('security/infrastructure').catch(()=>({available:false}));")
needle="+'</small></td><td class=\"'";assert needle in s
s=s.replace(needle,"+'</small></td><td>'+applianceRoutes(h)+'</td><td class=\"'",1)
s=s.replace('colspan="5"','colspan="6"')
needle="+'</h3><dl><dt>Elastic endpoint coverage";assert needle in s
s=s.replace(needle,"+'</h3><h4>Reporting destinations</h4>'+applianceRoutes(h)+'<p class=\"muted\">Configured reporting paths verified on 19 October 2026; receipt status comes from current collectors. LOG reading proves collection, not end-to-end Wazuh indexing. Security Onion host-log matches prove indexed receipt. Network sightings alone do not prove log delivery.</p><dl><dt>Elastic endpoint coverage")
s+='\n'+(p/'routes.js').read_text();(p/'workbench.js').write_text(s)
s=(p/'index.html.before').read_text().replace('?v=R50','?v=R51').replace('<th>System</th>','<th>System</th><th>Reports to / receipt</th>');(p/'index.html').write_text(s)
s=(p/'command.js.before').read_text();needle="status(connection,active?'good':s&&networkFresh?'':'warn')+'</td>'" # actual cell continues
old="status(connection,active?'good':s&&networkFresh?'':'warn')+'</td><td>'"
assert old in s
s=s.replace(old,"status(connection,active?'good':s&&networkFresh?'':'warn')+'<br><small>'+esc(a?'Native agent → Enterprise Wazuh (WAZUH-01)':s?'Via LOG-01 → Enterprise Wazuh (WAZUH-01)':'Reporting destination unverified')+'</small></td><td>'")
s=s.replace('Version R50','Version R51');(p/'command.js').write_text(s)
