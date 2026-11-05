const anomalyUI=(()=>{
/* Read-only native-model evidence. No credentials, event bodies or mutation API. */
const titles={'daemon-enterprise-host-activity':'Host activity','daemon-enterprise-severity-shift':'Severity and rule diversity'};
const featureTitles={alert_count:'Alerts per five minutes',mean_severity:'Mean rule level',max_severity:'Highest rule level',rule_diversity:'Distinct rules'};
const percent=v=>Number.isFinite(v)?Math.round(v*100)+'%':'Not reported';
const value=v=>Number.isFinite(v)?Number(v.toFixed(2)).toLocaleString():'Not reported';
function current(d){return d?.available===true&&Number.isFinite(d.observed_at)&&Date.now()/1000-d.observed_at>=-5&&Date.now()/1000-d.observed_at<=180;}
function label(m,fresh){return !fresh?'Evidence unavailable / stale':m.state==='running'?'Producing confident results':m.state==='initializing'?'Learning':m.state==='stopped'?'Stopped':m.state==='stale'?'Results stale':m.state==='failed'?'Model failed':'Unavailable';}
function features(row,model){return (row.feature_data||[]).map(f=>{const n=f.feature_name||(model.features||[]).find(x=>x.id===f.feature_id)?.name||'Observed feature';return (featureTitles[n]||n)+': '+value(f.data)}).join(' · ')||'No feature values returned';}
function anomalySection(d,parentFresh,ui){
 const {esc,status,clock}=ui,fresh=parentFresh&&current(d),models=d?.detectors||[],monitor=d?.alert_monitor,r=d?.retention;
 return '<section class="coverage-anomalies" aria-labelledby="anomaly-heading"><div class="sectionhead"><h3 id="anomaly-heading">Behaviour anomalies</h3>'+status(fresh?'Current model evidence':'Evidence unavailable / stale',fresh?'good':'warn')+'</div><p>Native Wazuh indexer models compare Enterprise alert volume, severity and rule diversity. '+esc(d?.scope_count??'Unverified')+' configured agents; configured scope and learned host coverage are different measures.</p><div class="anomaly-models">'+models.map((m,i)=>{const latest=(m.recent_results||[])[0];return '<article><h4>'+esc(titles[m.name]||m.name)+'</h4>'+status(label(m,fresh),fresh&&m.state==='running'?'good':'warn')+'<p>'+esc(m.name==='daemon-enterprise-host-activity'?String(m.initialized_models??'Unknown')+' entity models initialized':'Enterprise aggregate model')+'</p><p>Latest input window: '+esc(clock(m.latest_result_at))+'<br>Latest result confidence: '+esc(percent(latest?.confidence))+'</p><button type="button" data-anomaly-model="'+i+'">Inspect results</button></article>'}).join('')+'</div>'+(models.length?'':'<p>No native model receipt is available. This does not establish absence of threats.</p>')+'<p>Observed '+esc(clock(d?.observed_at))+' · Collection every minute · Models every five minutes, with a two-minute ingestion delay.</p><p>'+esc(monitor?.available?'Review monitor '+(monitor.enabled?'enabled':'disabled')+' · '+String(monitor.states?.ACTIVE??0)+' active / '+String(monitor.states?.ERROR??0)+' error alerts':'Review-monitor evidence unavailable')+'. Internal review only; no automatic blocking or external notifications.</p><details><summary>Limits and result retention</summary><p>Anomaly grades measure unusual behaviour, not compromise. Confidence below 50% is shown as learning. Recent results and feature values support a review; source events still require correlation. Sparse failed-login history is not represented as a trained failed-login model. Agentless appliances are represented only through forwarded alerts on their collector, not separate endpoint models.</p><p>'+esc(r?.available?'Ordinary model results retained for 30 days; confident anomalies are preserved for review. Last cleanup '+clock(r.observed_at)+' · '+String(r.deleted??0)+' ordinary results removed.':'Retention receipt unavailable or stale.')+'</p><p>Model evidence expires after three minutes. Existing Wazuh rules and alert history remain independent.</p></details></section>';
}
function installAnomalyControls(getData,ui){
 const {esc,status,clock,table}=ui,dialog=document.createElement('dialog');dialog.className='queue-dialog anomaly-dialog';dialog.setAttribute('aria-label','Behaviour anomaly evidence');document.body.append(dialog);
 document.addEventListener('click',e=>{const b=e.target.closest('[data-anomaly-model]');if(!b)return;const d=getData()||{},m=d.detectors?.[Number(b.dataset.anomalyModel)];if(!m)return;const fresh=current(d),rows=m.recent_results||[];
 dialog.innerHTML='<div class="sectionhead"><h2>'+esc(titles[m.name]||m.name)+'</h2><button type="button" data-anomaly-close>Close</button></div>'+status(label(m,fresh),fresh&&m.state==='running'?'good':'warn')+'<p>'+esc(m.detail||'Observation unavailable')+'</p><p>Native state '+esc(m.native_state||'Unknown')+' · Job '+esc(m.job_enabled===true?'enabled':m.job_enabled===false?'disabled':'unverified')+' · Model memory '+esc(Number.isFinite(m.model_memory_bytes)?(m.model_memory_bytes/1048576).toFixed(2)+' MiB':'not reported')+'</p><p>'+esc(d.scope_count??'Unverified')+' configured agents · '+esc(m.initialized_models??'Unknown')+' initialized '+(m.name==='daemon-enterprise-host-activity'?'entity models':'aggregate models')+' · Window delay two minutes.</p>'+table(['Input window ends','Entity','Observed features','Grade','Confidence'],rows.slice(0,30).map(r=>'<tr><td>'+esc(clock(Number(r.data_end_time)/1000))+'</td><td>'+esc((r.entity||[]).map(x=>x.value).join(', ')||'Enterprise aggregate')+'</td><td>'+esc(features(r,m))+'</td><td>'+esc(percent(r.anomaly_grade))+'</td><td>'+esc(percent(r.confidence))+'</td></tr>'))+'<p>Grade ≥70% and confidence ≥70% within the last 15 minutes feed the internal review monitor. A high grade requires investigation; zero or missing anomalies are not a clean verdict.</p><p>Observation '+esc(clock(d.observed_at))+' · '+esc(rows.length)+' recent results in the bounded sample. This view is read-only.</p>';
 dialog.querySelector('[data-anomaly-close]').onclick=()=>dialog.close();dialog.showModal();
 });
 dialog.addEventListener('click',e=>{if(e.target!==dialog)return;const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();});
}

return {anomalySection,installAnomalyControls};})();
import {functionalPanel,restorePanel,assuranceDetail} from './assurance.js?v=R69.12';
function provenanceContext(c){
 if(!c)return '';
 const ca=c.certificate_retirement,p=c.publisher_layout;
 let text='<div class="provenance-context"><p><strong>Package change evidence</strong></p>';
 text+=ca?.state==='signed_package_retirement'?'<p><strong>Certificate package:</strong> '+esc(ca.retired_paths)+' retired paths explained by signed old/new packages and a completed native upgrade. All '+esc(ca.historical_pem_matches)+' original PEM hashes match the old signed source; '+esc(ca.associated_hash_aliases)+' alias names correspond to those certificates. Current trust packages verify. · '+esc(clock(ca.observed_at))+'</p>':'<p>Certificate retirement evidence needs review; no removal is automatically accepted.</p>';
 if(p?.state==='native_update_layout_consistent')text+='<p><strong>Prowlarr update layout:</strong> '+esc(p.runtime_matches)+' installed runtime files match the verified publisher bundle. The '+esc(p.updater_missing)+' absent updater files are consistent with this release’s built-in updater: upstream source moves the updater out before mirroring the application. The ordered local update log records successful completion. · '+esc(clock(p.observed_at))+' · Reference '+esc(clock(p.reference_observed_at))+'</p>';
 else if(p?.state!=='not_applicable')text+='<p>Prowlarr layout evidence needs review; runtime or updater differences remain unresolved.</p>';
 return text+'<p>Original AIDE findings remain visible. These checks do not accept a baseline, establish the exact historical actor, prove malware absence or restore retired trust roots. Historical alias targets were not captured.</p></div>';
}

function configurationValidation(c){
 if(!c)return '';
 const u=c.units,a=c.antivirus,p=c.account_permissions,b=c.boot_metadata;
 const ok=c.available===true&&c.state==='passed';
 const reasons={unit_inventory_invalid:'Unit inventory is invalid',unit_path_invalid:'Unit inventory contains an unsafe path',unit_type_invalid:'A selected unit has an unsupported type',unsafe_unit_permissions:'A unit has unsafe ownership or write permissions',unit_inventory_unavailable:'No current local definitions could be verified',local_unit_inventory_excess:'Unit inventory exceeds the bounded limit',unit_load_unavailable:'A current definition cannot be loaded',manager_definition_stale:'systemd requires a definition reload',unit_definition_review:'Native unit validation reported an error or warning',unit_inventory_changed:'Unit content changed during validation',unsafe_configuration_file:'Configuration ownership, permissions or type needs review',configuration_changed:'Configuration changed during validation',unreviewed_antivirus_configuration:'Antivirus options differ from the reviewed profile',antivirus_configuration_invalid:'Antivirus mirror or frequency needs review',antivirus_update_owner_unavailable:'Signature updater is missing, inactive or disabled',antivirus_definition_age_unknown:'Definition timestamp could not be verified',antivirus_definitions_stale_or_future:'Definitions are stale or the timestamp is in the future',account_metadata_missing:'A required account database is missing',account_file_permissions_review:'Account database ownership, permissions or ACL needs review',boot_environment_schema_changed:'Boot environment has unknown or duplicate variables',boot_environment_incomplete:'Saved entry or boot marker is invalid',saved_boot_entry_missing:'The saved boot entry is missing',saved_boot_entry_unsafe:'The saved boot entry has unsafe metadata',boot_environment_unreadable:'Native boot environment could not be read',native_check_unavailable:'Native check could not finish'};
 const why=r=>reasons[r?.reason]||'Evidence unavailable or needs review';
 const row=(label,value,passed)=>'<tr><th scope="row">'+esc(label)+'</th><td>'+esc(value)+'</td><td>'+status(passed?'Passed':'Review required',passed?'good':'warn')+'</td></tr>';
 const lines=row('Local unit definitions',u?.state==='passed'?u.unit_definitions+' definitions / '+u.local_fragments+' fragments; manager definitions current':why(u),u?.state==='passed')+row('Antivirus updates',a?.state==='passed'?'Official mirror; updater enabled and active; '+a.checks_per_day+' checks/day; definitions '+Math.round(a.signature_age_seconds/3600)+' h old at check':why(a),a?.state==='passed')+row('Account file permissions',p?.state==='passed'?p.protected_account_files+' protected files; credential values unread':why(p),p?.state==='passed')+row('Saved boot entry',b?.state==='passed'?'Entry present; native success marker '+b.boot_success_marker:why(b),b?.state==='passed');
 return '<details class="configuration-validation"><summary>Current configuration · '+(ok?'Checks passed':'Review required')+' · '+(Number.isFinite(c.observed_at)?esc(clock(c.observed_at)):'Observation unavailable')+'</summary><div class="table-scroll"><table><thead><tr><th>Check</th><th>Observed result</th><th>Status</th></tr></thead><tbody>'+lines+'</tbody></table></div><p>The existing daily integrity job owns these checks. Boot markers record native boot metadata; application and restore checks remain separate. Current conformance does not approve historical changes or accept an integrity baseline.</p></details>';
}


function trustPolicy(v){
 if(!v)return '';
 if(v.available!==true)return '<p class="trust-policy-summary">Current trust-policy check unavailable; original integrity review remains open.</p>';
 const n=(v.derived_export?.missing||0)+(v.derived_export?.unexpected||0)+(v.derived_export?.different||0)+(v.compatibility_links?.missing||0)+(v.compatibility_links?.unexpected||0)+(v.compatibility_links?.different||0);
 return '<details class="trust-policy-summary"><summary>Public trust policy · '+esc(v.state==='current_policy_verified'?'Verified current exports':'Review required')+'</summary><p>'+esc(v.derived_certificates)+' derived certificates; '+esc(v.vendor_sources?.checked)+' vendor files checked against installed RPM metadata; '+esc(n)+' export/link discrepancies. '+esc(clock(v.observed_at))+'</p><p>'+esc(v.missing_historical_trust_paths)+' historical missing paths: '+esc(v.missing_paths_still_required)+' required by current policy, '+esc(v.missing_paths_outside_current_policy)+' outside current policy. Local anchors: '+esc(v.local_anchor_count)+' present, '+esc(v.unrecognized_local_anchor_count)+' unrecognized.</p><p>Native extraction runs in a temporary directory. System trust and AIDE baseline stay unchanged; current-policy consistency does not approve historical removals.</p></details>';
}
function referenceReadiness(v){
 if(!v)return '';
 if(v.available!==true)return '<p class="reference-readiness-summary">Verification retry status unavailable or older than one hour; no successful retry inferred.</p>';
 const labels={ready:'Verification permitted; completion requires its result',evidence_current:'Evidence current; redundant verification skipped',blocked_security_review:'Security review required; retry blocked',waiting_signatures:'Waiting for current antivirus definitions',waiting_resources:'Waiting for memory or working space',retry_budget:'Daily retry budget reached',retry_cooldown:'Waiting for retry cooldown'};
 return '<p class="reference-readiness-summary"><strong>'+esc(labels[v.state]||'Review required')+'</strong> · '+esc(clock(v.observed_at))+'<br>Readiness checked every 15 minutes with up to 2 minutes jitter; at most 3 verification starts per 24 hours and 2 hours between retries. '+esc(v.recent_attempts)+' starts recorded in the last 24 hours. Completed evidence refreshes after 22 hours.</p>';
}

function nativeIntegrityValidation(v){
 if(v?.available!==true)return '<p>Native integrity validation is unavailable; no clean result is inferred.</p>';
 const c=v.categories,m=v.metadata,checks=Array.isArray(v.checks)?v.checks:[];
 const fields=['package_matches','package_configuration_differences','generated_policy_differences','generated_conversion_cache_differences','other_package_differences','unowned_present','unowned_missing','metadata_review','generated_review','other_review'];
 if(!c||!m||!fields.every(k=>Number.isInteger(c[k])&&c[k]>=0))return '<p>Native integrity validation is incomplete; review the collector.</p>';
 const labels={selinux:'SELinux',nginx:'nginx configuration',accounts:'Account databases',groups:'Group database'},states={pass:'Passed',warning:'Warning',fail:'Failed',unavailable:'Unavailable',not_applicable:'Not installed',observer_required:'Awaiting management check'};
 const lines=checks.map(r=>'<li>'+esc(labels[r.id]||'Unknown check')+': '+esc(states[r.state]||'Unknown')+(r.id==='accounts'&&r.state==='warning'?' · '+esc(r.warning_count)+' missing-home warning(s)':'')+(r.observed_at?' · '+esc(clock(r.observed_at)):'')+'</li>').join('');
 return trustPolicy(v.trust_policy)+configurationValidation(v.configuration_validation)+provenanceContext(v.provenance_context)+'<div class="integrity-validation-summary"><p><strong>Current native checks</strong> · '+esc(clock(v.observed_at))+'</p><ul>'+lines+'</ul><p><strong>File evidence:</strong> '+esc(c.package_matches)+' match the installed RPM database; '+esc(c.package_configuration_differences)+' configuration differences; '+esc(c.generated_policy_differences+c.generated_conversion_cache_differences)+' differences at generated policy/cache paths; '+esc(c.other_package_differences)+' other package-content differences.</p><p><strong>Permissions:</strong> '+esc(m.world_writable_regular_files)+' world-writable regular files; '+esc(m.unowned_privileged_regular_files)+' files without a unique RPM owner with privileged modes; '+esc(m.unowned_capability_files)+' files without a unique RPM owner with capabilities.</p><p><strong>Without a unique RPM owner:</strong> '+esc(c.unowned_present)+' present paths and '+esc(c.unowned_missing)+' missing paths. No files were removed by this check.</p><p>Baseline unchanged. Configuration checks and generated-file labels do not establish change authorization, third-party code origin or a malware-free system.</p></div>';
}


function applicationProvenance(p){
 if(!p)return '';
 const rows=Array.isArray(p.apps)?p.apps:[];
 const lines=rows.map(r=>{
  if(r.available!==true)return '<li>'+esc(r.app)+': Reference verification unavailable.</li>';
  const c=r.counts||{},version=Array.isArray(r.version_components)?r.version_components.join('.'):'';
  return '<li><strong>'+esc(r.app)+' '+esc(version)+'</strong> · '+esc(c.matches)+' matching files; '+esc(c.different)+' different, '+esc(c.missing)+' missing, '+esc(c.unreadable)+' unreadable and '+esc(c.unexpected)+' additional files. '+esc(r.aide_paths_matching_reference)+' AIDE paths match the reference. · '+esc(clock(r.observed_at))+'</li>';
 }).join('');
 return referenceReadiness(p.readiness)+'<div class="application-provenance-summary"><p><strong>Publisher bundle verification</strong> · '+(p.available===true?'Current results':'Incomplete or unavailable evidence')+'</p><ul>'+lines+'</ul><p>Comparisons require the publisher SHA-256 and a completed antivirus scan. An unavailable result is not a clean scan. This auditor never installs or runs downloaded code. Matches establish bytes against that publisher reference; they do not authorize historical changes or prove a malware-free system. AIDE baselines remain unchanged.</p></div>';
}

function autonomyPanel(a={}){
 const current=a.available===true&&Number(a.observed_at)>0&&Date.now()/1000-Number(a.observed_at)>=-5&&Date.now()/1000-Number(a.observed_at)<600;
 const hosts=Array.isArray(a.hosts)?a.hosts:[];
 const issues=hosts.flatMap(h=>(h.issues||[]).map(i=>({host:h.name,attribution:h.integrity_attribution,...i})));
 const days=Math.max(0,Number(a.healthy_observation_seconds)||0)/86400;
 const workflowOk=current&&a.workflow_state==='healthy'&&Number(a.workflow_issue_count)===0;
 const securityFindings=issues.filter(i=>i.kind==='security_finding').length;
 return '<section class="coverage-health"><h3>Unattended operation</h3>'+status(!current?'Inspection unavailable or stale':workflowOk?'Workflow checks passed':'Workflow checks need attention',workflowOk?'good':'warn')+(securityFindings?status(securityFindings+' security findings require review','warn'):'')+
 '<p>'+esc(hosts.length)+' Enterprise hosts · '+esc(hosts.reduce((n,h)=>n+(Number(h.timer_count)||0),0))+' scheduled checks · Last inspected '+esc(clock(a.observed_at))+'.</p>'+
 '<p>Continuous healthy observations: '+esc(days.toFixed(1))+' / 7 days. Recovery tests and application acceptance are separate completion gates.</p>'+
 '<details><summary>Findings and affected systems ('+esc(issues.length)+')</summary>'+issues.slice(0,100).map(i=>'<p><strong>'+esc(i.host)+'</strong> · '+esc(i.unit||'Host inspection')+'<br>'+esc(i.reason)+' · '+esc(i.kind)+(i.kind==='security_finding'&&i.attribution?.available?'<br>Integrity attribution: '+esc(i.attribution.entries)+' files · '+esc(i.attribution.counts?.rpm_content_match||0)+' package-content matches · '+esc(i.attribution.counts?.rpm_content_difference||0)+' content differences · '+esc(i.attribution.status)+' · '+esc(clock(i.attribution.observed_at)):'')+'</p>'+(i.kind==='security_finding'?nativeIntegrityValidation(i.attribution?.validation)+applicationProvenance(i.attribution?.application_provenance):'')).join('')+
 (!issues.length?'<p>'+(current?'No findings in the registered workflow checks.':'No current result; health cannot be inferred.')+'</p>':'')+
 nativeRecoverySection(hosts)+
 '<details><summary>Application recovery checks</summary>'+hosts.filter(h=>h.application_recovery?.available).map(h=>'<p><strong>'+esc(h.name)+'</strong> · '+esc(clock(h.application_recovery.observed_at))+'<br>'+h.application_recovery.checks.map(r=>esc(r.unit)+' · '+esc(r.action.replaceAll('_',' '))+(r.after_state?' · '+esc(r.after_state):'')).join('<br>')+(h.application_recovery.recent_events?.length?'<br><strong>Recent recovery actions</strong><br>'+h.application_recovery.recent_events.map(e=>esc(clock(e.at))+' · '+esc(e.unit)+' · '+esc(e.event.replaceAll('_',' '))+(e.state?' · '+esc(e.state):'')).join('<br>'):'')+'</p>').join('')+'</details>'+
 '<p>Read-only inspection runs every five minutes. Integrity findings do not reset baselines, and this inspection does not restart applications. A separate bounded worker may start failed allowlisted services; manual stops are preserved.</p></details></section>';
}

function nativeRecoverySection(hosts){
 const tracked=hosts.filter(h=>Object.keys(h.native_boot_recovery||{}).length||Object.keys(h.archive_sync||{}).length);
 if(!tracked.length)return '';
 const blocks=tracked.map(h=>{
  const boot=h.native_boot_recovery,archive=h.archive_sync;let body='';
  if(boot&&Object.keys(boot).length){
   body+='<div class="native-recovery-block"><h4>'+esc(h.name)+' · Boot recovery</h4>';
   if(!boot.available)body+=status('Recovery evidence unavailable or stale','warn');
   else{
    body+=status(boot.state==='healthy'?'Boot checks complete':boot.state.replaceAll('_',' '),boot.state==='healthy'?'good':'warn');
    body+='<p class="native-recovery-meta">Checked '+esc(clock(boot.observed_at))+' · Checks every minute · '+esc(boot.start_attempt_count||0)+' start attempts in this check</p>';
    body+='<ul class="native-boot-decisions">'+(boot.checks||[]).map(r=>'<li><div><strong>'+esc(r.name)+'</strong><span>'+esc(r.state.replaceAll('_',' '))+'</span></div><p>'+esc(r.message||'Recovery inspection is in progress.')+'</p></li>').join('')+'</ul>';
    if(boot.events?.length)body+='<details><summary>Recent boot-recovery actions</summary><ul>'+boot.events.map(e=>'<li>'+esc(clock(e.at))+' · '+esc(e.name)+' · '+esc(e.event.replaceAll('_',' '))+'</li>').join('')+'</ul></details>';
   }
   body+='</div>';
  }
  if(archive&&Object.keys(archive).length){
   body+='<div class="native-recovery-block"><h4>'+esc(h.name)+' · Log archive</h4>';
   if(!archive.available)body+=status('Archive completion evidence unavailable or stale','warn');
   else{
    body+=status(archive.state==='healthy'?'Archive copy completed':archive.state.replaceAll('_',' '),['healthy','copying'].includes(archive.state)?'good':'warn');
    body+='<p>'+esc(archive.message||'Review archive delivery.')+'</p><p class="native-recovery-meta">Checked '+esc(clock(archive.observed_at))+' · Copies every 15 minutes<br>Last completed copy: '+esc(archive.last_completion_at?clock(archive.last_completion_at):'Not yet recorded')+' · Expected NAS mount '+(archive.source_verified?'verified':'not verified')+'</p>';
   }
   body+='</div>';
  }
  return body;
 }).join('');
 return '<details class="native-recovery-section"><summary>Boot and storage recovery</summary><p>Forge checks approved Enterprise boot starts every minute. The controller publishes these observations during its five-minute inspection.</p>'+blocks+'</details>';
}

function migrationFailureBanner(){
 const model=state.cache.environment;if(!model)return '';
 const stale=Date.now()/1000-Number(model.observed_at||0)>180;
 const issues=(model.incidents||[]).filter(i=>String(i.id).startsWith('migration:'));
 if(!issues.length&&!stale)return '';
 const rows=stale?[{title:'Arrakis backup monitoring is stale',detail:'Current backup health cannot be confirmed. Open Operate to inspect the evidence.'}]:issues;
 return '<section role="alert" aria-live="assertive" style="border:1px solid #ed8b83;border-left:4px solid #ed8b83;padding:16px 20px;margin:0 0 18px;background:#2a151b;border-radius:8px"><strong style="color:#ffb9b1">Arrakis recovery copy — attention required</strong>'+rows.slice(0,6).map(i=>'<p style="margin:8px 0"><b>'+esc(i.title)+'</b><br>'+esc(i.detail)+'</p>').join('')+'<small>Open Operate → Checks needing attention for evidence. Metadata checks do not establish restore readiness.</small></section>';
}

// Explicit, bounded evidence fields only. Never render arbitrary source objects.
const diagnosticEscape=v=>String(v??'Not reported').slice(0,1400).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const diagnosticYes=v=>v===true?'Yes':v===false?'No':'Not reported';
function diagnosticHTML(key,d={},focus=''){
 const rows=[],notes=[],next=[];const add=(label,value)=>{if(value!==undefined&&value!==null&&value!=='')rows.push([label,value]);};
 if(key==='protonEgress'){
  add('Collector finding',d.message);add('Gateway status',d.gateway_status);add('VPN interface up',diagnosticYes(d.interface_up));add('Tunnel probe passed',diagnosticYes(d.tunnel_probe_passed));add('Proton reachable',diagnosticYes(d.proton_reachable));add('Packet loss',d.gateway_loss);add('Gateway latency',d.gateway_delay);add('Handshake age (seconds)',d.handshake_age_seconds);add('ISP fallback available',diagnosticYes(d.wan_fallback_available));
  notes.push(d.interface_up===false?'The VPN interface is reported down.':d.tunnel_probe_passed===false?'The tunnel probe failed; the record does not establish whether the provider or the local path caused it.':'Gateway and probe results describe the observed connection; they do not prove every client uses the same route.');
  next.push('Compare the gateway loss, latency and handshake age in Cerberus. Media acquisition must remain gated while Proton is unverified.');
 }else if(key==='mediaPipeline'){
  const checks=Array.isArray(d.checks)?d.checks:[];
  const selected=checks.filter(c=>!focus||c.name===focus||focus==='Download storage'&&/stor|capacity|staging/i.test(c.name)||focus==='Download VPN'&&/privacy/i.test(c.name));
  for(const c of (selected.length?selected:checks).slice(0,35))add(c.name+' · '+c.status,c.detail);
  const apps=d.automation?.apps||{};
  for(const name of ['radarr','sonarr','prowlarr']){
   if(focus&&!focus.toLowerCase().includes(name))continue;
   const app=apps[name]||{};
   for(const w of (app.warnings||[]).slice(0,15))add(name+' · '+(w.type||'notice'),w.message);
   if(app.available===false)add(name,'Application API unavailable; no current application-level diagnosis was collected.');
  }
  for(const [name,job] of [['Media import',d.automation?.['media-import']],['Library safety scanning',d.automation?.['plex-library-safety']]]){
   if(job&&(!focus||focus===name)){add(name+' worker result',job.worker?.Result);add(name+' worker state',job.worker?.ActiveState);add(name+' state',job.state);}
  }
  if(!focus||/download|storage|capacity|staging/i.test(focus)){add('SABnzbd API responding',diagnosticYes(d.downloader?.api_ok));add('Queue state',d.downloader?.queue?.status);add('Queue paused',diagnosticYes(d.downloader?.queue?.paused));add('Capacity protection',d.downloader?.capacity_guard?.reason);add('VPN gate finding',d.downloader?.vpn?.reason);}
  notes.push('Application messages below the health check explain its notice count. A failed worker state alone does not establish the failing command or file; if that evidence is absent, the cause is not yet collected.');
  next.push('Open the named application’s System / Health view for its live notice. For a failed automation worker, inspect that worker’s current service log before retrying it.');
 }else if(key==='plexHealth'){
  for(const issue of (d.issues||[]).slice(0,20))add('Reported issue',issue);
  add('Indexing state',d.automatic_indexing?.state);add('Pending libraries',d.automatic_indexing?.pending_libraries);add('Indexing finding',d.automatic_indexing?.reason);add('Trusted HTTPS',diagnosticYes(d.trusted_tls));add('Media mount verified',diagnosticYes(d.media_mount_verified));add('Backup success',diagnosticYes(d.backup?.success));add('Restore verified',diagnosticYes(d.backup?.restore_verified));
 }else if(key==='caladanNetwork'){
  add('Bond mode',d.mode);add('Transmit hash',d.hash_policy);add('Active storage interface',d.active); for(const m of (d.members||[]).slice(0,8))add(m.name,[m.link,m.speed,d.mode==='802.3ad'?(m.distributing?'LACP collecting / distributing':'Not distributing'):m.name===d.active?'Active member':'Standby member'].filter(Boolean).join(' · '));
  const v=d.migration?.verification||{},schedule=v.scheduled_recovery||{};
  add('Recovery metadata check',v.state?.replaceAll('_',' '));add('Verification observed',v.observed_at?clock(v.observed_at):undefined);add('Scheduled recovery',schedule.state?.replaceAll('_',' '));add('Active recovery jobs',schedule.active_tasks);add('Completed recovery jobs',schedule.completed_tasks);add('Expected recovery datasets',schedule.expected_datasets);add('Missing expected snapshots',schedule.missing_snapshots);add('Expected snapshot',schedule.expected_snapshot);add('Completion deadline',schedule.completion_deadline_local);add('Verification reason',v.reason_code?.replaceAll('_',' '));add('Check error category',v.error_type);
  for(const issue of (schedule.issues||[]).slice(0,8))add('Schedule finding',String(issue).replaceAll('_',' '));
  for(const row of (v.datasets||[]).slice(0,16))add('Recovery group · '+row.dataset,String(row.state||'Not reported').replaceAll('_',' '));
  if(v.state)notes.push(v.scope||'Metadata evidence is separate from file-content and application restore acceptance.');
  notes.push('Caladan uses four onboard 1 Gb members. The observed bond mode and LACP negotiation determine which links can carry traffic; a single connection remains limited to one member.');
 }else if(key==='plex'){
  add('Session collection available',diagnosticYes(d.sessions_available));add('Reported sessions',d.sessions_total_reported);add('Stream bandwidth (bits/second)',d.estimated_playback_bandwidth_bps);add('Metrics delivery verified',diagnosticYes(d.metrics_delivery_verified));add('Collector finding',d.ip_note);
  for(const s of (d.sessions||[]).slice(0,20))add(s.user||'Viewer',[s.title,s.state,s.decision,s.ip].filter(Boolean).join(' · '));
 }else if(key==='environment'){
  for(const c of (d.defense||[]).slice(0,8))add(c.name+' · '+c.status,c.detail);
  for(const i of (d.incidents||[]).slice(0,25))add(i.title,i.detail);
 }else{
  add('Reported reason',d.reason);add('Collector message',d.message);
  for(const c of (Array.isArray(d.checks)?d.checks:[]).slice(0,25))add(c.name||c.id,c.detail||c.reason);
 }
 if(!rows.length)notes.push('This source has not supplied a diagnostic reason. The indicator cannot establish the underlying cause from the available evidence.');
 return '<section class="indicator-evidence"><h3>What the evidence says</h3>'+rows.map(([k,v])=>'<div class="event-fact"><strong>'+diagnosticEscape(k)+'</strong><p>'+diagnosticEscape(v)+'</p></div>').join('')+notes.map(v=>'<p>'+diagnosticEscape(v)+'</p>').join('')+(next.length?'<h3>Next check</h3>'+next.map(v=>'<p>'+diagnosticEscape(v)+'</p>').join(''):'')+'</section>';
}

import {endpoints,request,freshness,SessionExpired,safeURL,pageDataStatus} from "./api.js?v=assurance-R69.10";
// BEGIN GENERATED NETWORK CONTEXT 9453e4fe7e1f3700c6b238cefcbd9440831c662741923017e68ab6c9193bde0d
const {networkContextHTML}=(()=>{
// Configured segments are not live connectivity or firewall-policy evidence.
const escape=v=>String(v??'Not recorded').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const legacyScope={20:'enterprise',80:'enterprise',60:'range',160:'sandbox',70:'dmz'};
function networkSegments(configuration,scope='all',guests=[]){
 if(configuration?.schema!=='daemon.network-topology.v1'||!Array.isArray(configuration.zones))return [];
 const inventory=Array.isArray(guests)?guests:[];
 return configuration.zones.filter(z=>z&&Number.isInteger(z.vlan)&&z.vlan>0&&z.vlan<4095&&(scope==='all'||String(z.environment||legacyScope[z.vlan]||'').toLowerCase()===scope)).map(z=>({...z,members:inventory.filter(g=>g&&!g.template&&Number.isInteger(g.vmid)&&(Array.isArray(g.interfaces)?g.interfaces:[]).some(n=>n&&n.bridge===z.bridge&&(Number(n.vlan)===z.vlan||z.host_only===true&&n.vlan==null)))}));
}
function networkContextHTML(configuration,scope,guests,{current=false,observed='Not observed'}={}){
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
return {networkContextHTML};
})();
// END GENERATED NETWORK CONTEXT
const $=s=>document.querySelector(s);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const count=n=>Number.isFinite(Number(n))?Number(n).toLocaleString():"—";
const clock=t=>t?new Date(typeof t==="number"?t*1000:t).toLocaleString("en-US",{timeZone:"America/New_York",month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"}):"Not observed";
endpoints.workQueue="reminders";
const pages={command:"Overview",workqueue:"Work queue",updates:"Updates",operate:"Operate",availability:"Availability",topology:"Network atlas",services:"Services",plex:"Plex",livetv:"Live TV",investigations:"Security & telemetry",assets:"Systems",operations:"Operations",records:"Activity & records"};
const environments={all:"All environments",enterprise:"Enterprise",range:"Range",sandbox:"Sandbox",dmz:"DMZ"};
const state={page:Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):"command",scope:"all",cache:{},failures:new Set(),signedIn:false,loading:false,selected:null,search:"",pageIndex:0,pending:false};
try{const saved=sessionStorage.getItem('phoenix-environment');if(Object.hasOwn(environments,saved))state.scope=saved}catch{}
// Compatibility for saved links from the retired dashboard.
const legacyPages={"system-events":{page:"investigations",stream:"connections",scope:"all"},"certificates":{page:"assets",assetView:"certificates"},"system-inventory":{page:"assets",assetView:"machines"},"git-records":{page:"records",recordView:"git"},"security-coverage":{page:"assets",assetView:"security",scope:"enterprise"},"network-plan":{page:"topology",atlasView:"design"},"network-checks":{page:"topology",atlasView:"checks"},"network-rollout":{page:"topology",atlasView:"rollout"},overview:{page:"command"},hostmap:{page:"topology",atlasView:"observed"},environmentmap:{page:"topology",atlasView:"observed"},network:{page:"topology",atlasView:"observed"},guests:{page:"assets",assetView:"machines"},services:{page:"services"},plexusage:{page:"plex",assetView:"media"},arrakis:{page:"assets",assetView:"storage"},storage:{page:"assets",assetView:"storage"},telemetry:{page:"investigations",stream:"connections"},cerberus:{page:"investigations",stream:"firewall"},networkalerts:{page:"investigations",stream:"detections"},labalerts:{page:"investigations",stream:"priorities",scope:"sandbox"},infrasecurity:{page:"investigations",stream:"priorities",scope:"enterprise"},scanner:{page:"assets",assetView:"machines",scope:"range"},labs:{page:"operations",operationView:"history"},labrecovery:{page:"operations",operationView:"recovery"},traffic:{page:"operations",operationView:"traffic"},intelligence:{page:"command"},reminders:{page:"workqueue"},project:{page:"records",recordView:"enterprise"},enterprise:{page:"records",recordView:"enterprise"},securityimprovements:{page:"records",recordView:"security"}};
function applyLocation(){
 const [key,query='']=location.hash.slice(1).split('?'),params=new URLSearchParams(query),route=legacyPages[key]||(Object.hasOwn(pages,key)?{page:key}:null);
 if(!route)return;
 Object.assign(state,{pageIndex:0,search:"",selected:null,contextSystem:params.get("system")||"",coverageSearch:""},route);
 if(key==='system-events'&&['connections','dns','firewall'].includes(params.get('stream')))state.stream=params.get('stream');
 if(state.contextSystem&&state.page==="assets"&&state.assetView!=="security")state.search=state.contextSystem;
}
function group(g){
 const n=String(g.name||"").toUpperCase(),tags=String(g.tags||"").toLowerCase().split(";"),nic=g.interfaces||[];
 if(g.template||n.includes("-TPL-"))return ["templates"];
 const out=[];if(nic.some(x=>x.bridge==="vmbr2"||Number(x.vlan)===160))out.push("sandbox");
 if(nic.some(x=>Number(x.vlan)===60))out.push("range");
 if(nic.some(x=>Number(x.vlan)===70))out.push("dmz");
 if(out.length)return out;
 if(n.startsWith("RANGE-")||g.pool==="RANGE")return ["range"];
 return tags.includes("prod")||["CORE","OPS","SECURITY"].includes(g.pool)?["enterprise"]:["unassigned"];
}
const machines=()=>state.cache.inventory?.guests||[];
const selectedMachines=()=>machines().filter(g=>state.scope==="all"||group(g).includes(state.scope));
const status=(text,kind="")=>'<span class="status '+esc(kind)+'">'+esc(text)+'</span>';
const empty=text=>'<div class="empty">'+esc(text)+'</div>';
const button=(label,page)=>'<button data-page="'+page+'">'+esc(label)+' →</button>';
function title(kicker,name,description){
 const currentRoute=state.page==='assets'?(state.assetView==='security'?'security-coverage':'system-inventory'):state.page;
 const family=navigationGroups.find(g=>g.items.some(([route])=>route===currentRoute));
 const focused=state.contextSystem;
 const breadcrumb='<nav class="workspace-trail" aria-label="Breadcrumb"><a href="#command">Overview</a>'+(state.page!=='command'?'<span aria-hidden="true">/</span><span>'+esc(family?.label||'Workspace')+'</span><span aria-hidden="true">/</span><span aria-current="page">'+esc(name)+'</span>':'')+'</nav>';
 const context=focused?'<div class="context-strip"><span>Focused system <strong>'+esc(focused)+'</strong></span><a href="#system-inventory?system='+encodeURIComponent(focused)+'">Inventory</a><a href="#security-coverage?system='+encodeURIComponent(focused)+'">Security coverage</a><a href="#system-events?system='+encodeURIComponent(focused)+'">Network events</a><a href="#'+(state.page==='investigations'?'system-events':state.assetView==='security'?'security-coverage':'system-inventory')+'" aria-label="Clear system focus">Clear ×</a></div>':'';
 return breadcrumb+'<div class="headline"><div><h1>'+esc(name)+'</h1></div><span class="count">'+esc(environments[state.scope])+'</span></div>'+context+(description?'<details class="view-help"><summary>About this view</summary><p>'+esc(description)+'</p></details>':'');
}
const metricRegistry=new Map();
function stat(label,value,detail){const id=state.page+':'+(state.assetView||'')+':'+label;metricRegistry.set(id,{label,value,detail,page:state.page,assetView:state.assetView});return '<button class="measurement" data-metric="'+esc(id)+'" aria-label="Inspect '+esc(label)+'"><span class="eyebrow">'+esc(label)+'</span><strong class="number">'+esc(value)+'</strong><small>'+esc(detail)+'</small><span class="metric-open">View evidence ↗</span></button>'}

function table(headers,rows){return '<div class="tablewrap"><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.join("")+'</tbody></table></div>'}

Object.assign(state,{mapLayer:"topology",mapOnlyRunning:false,mapLabels:true,mapSearch:"",refreshPaused:false,mapFullscreen:false});
function sampledTelemetry(){
 const a=state.cache.coverage?.coverage?.aggregations||{},groups=[a.cerberus,...Object.values(a.telemetry_samples?.buckets||{})],out=[],seen=new Set();
 for(const group of groups)for(const h of group?.recent?.hits?.hits||[]){const t=h._source?.phoenix_telemetry,id=String(h._index)+":"+String(h._id);if(t&&!seen.has(id)){seen.add(id);out.push({id,t})}}
 return out.sort((a,b)=>Date.parse(b.t.event_time)-Date.parse(a.t.event_time));
}
function machineServices(g){return (state.cache.services?.services||[]).filter(s=>Number(s.vmid)===Number(g.vmid)||String(s.host||"").toUpperCase()===String(g.name).toUpperCase())}
function sampleChart(){
 const bins=Array(12).fill(0),now=Date.now();for(const {t} of sampledTelemetry()){const age=now-Date.parse(t.event_time);if(age>=0&&age<3600000)bins[11-Math.floor(age/300000)]++}
 const max=Math.max(1,...bins);return '<div class="sample-chart" aria-label="Loaded telemetry samples in twelve five-minute buckets">'+bins.map((n,i)=>'<span title="'+n+' sampled events" style="height:'+Math.max(3,n/max*38)+'px"><i>'+n+'</i></span>').join("")+'</div><span class="count">Loaded sample · last 60 minutes · not total traffic</span>';
}
function mapControls(){return '<div class="map-controls"><div class="map-layer-switch" role="group" aria-label="Map evidence layer">'+Object.entries({topology:"Topology",connections:"Connections",detections:"Detections",services:"Services"}).map(([id,label])=>'<button data-map-layer="'+id+'" aria-pressed="'+(state.mapLayer===id)+'">'+label+'</button>').join("")+'</div><div class="map-options"><input id="map-search" type="search" placeholder="Locate an asset…" aria-label="Locate a mapped asset" value="'+esc(state.mapSearch)+'"><button id="map-power" aria-pressed="'+state.mapOnlyRunning+'">'+(state.mapOnlyRunning?'Online only':'All power states')+'</button><button id="map-labels" aria-pressed="'+state.mapLabels+'">Labels</button><button id="map-pause" aria-pressed="'+state.refreshPaused+'">'+(state.refreshPaused?'Resume updates':'Pause updates')+'</button><button id="map-fullscreen">Expand map</button><button id="map-network-definitions">Networks</button></div></div>'}

function atlasNameLines(name,width){
 const canvas=atlasNameLines.canvas||(atlasNameLines.canvas=document.createElement('canvas')),ctx=canvas.getContext('2d');ctx.font='500 14px system-ui';
 const lines=[];let line='';for(const part of String(name).match(/[^- _]+[- _]?/g)||[]){
  if(line&&ctx.measureText(line+part).width>width){lines.push(line);line='';}
  for(const ch of part){if(line&&ctx.measureText(line+ch).width>width){lines.push(line);line='';}line+=ch;}
 }
 if(line)lines.push(line);return lines.length?lines:['Unnamed'];
}
function topology(){
 if(!state.cache.inventory?.available)return empty('Current topology inventory is unavailable.');
 const zones=Object.entries(environments).filter(([k])=>k!=='all'&&(state.scope==='all'||state.scope===k)),samples=sampledTelemetry(),positions=new Map(),ips=new Map(),counts=new Map();
 for(const {t} of samples)if(t.kind==='detections'||t.signature)for(const ip of [t.source_ip,t.destination_ip])if(ip)counts.set(ip,(counts.get(ip)||0)+1);
 const services=state.cache.services?.services||[],physical=services.filter(s=>['forge','arrakis','cerberus','relayx','caladan'].includes(s.id)||(state.cache.inventory?.hosts||[]).some(h=>String(h.node).toLowerCase()===String(s.host).toLowerCase()));
 const rows=zones.map(([key])=>[
  ...physical.filter(s=>key==='enterprise'&&(!state.mapOnlyRunning||serviceState(s)==='reachable')).map(s=>({id:'service:'+s.id,name:s.host,service:s,addresses:[s.address].filter(Boolean)})),
  ...machines().filter(g=>!g.template&&group(g).includes(key)&&(!state.mapOnlyRunning||g.status==='running')).map(g=>({id:String(g.vmid),name:g.name,g,addresses:[...new Set([...(g.addresses||[]),...(g.configured_addresses||[])])]}))
 ]);
 const zoneCols=zones.length===1?1:2,w=1200,zoneW=w/zoneCols,nodeCols=zones.length===1?5:3,nodeW=(zoneW-40)/nodeCols;
 const labelLines=Math.max(1,...rows.flat().map(n=>atlasNameLines(n.name,nodeW-38).length)),pitch=Math.max(45,labelLines*17+30);
 const rowHeights=[];for(let row=0;row<Math.ceil(zones.length/zoneCols);row++)rowHeights.push(Math.max(150,78+Math.max(...rows.slice(row*zoneCols,(row+1)*zoneCols).map(r=>Math.ceil(r.length/nodeCols)))*pitch));
 const h=rowHeights.reduce((a,b)=>a+b,0)+12;let panels='';
 zones.forEach(([key,label],i)=>{
  const x=(i%zoneCols)*zoneW+12,y=rowHeights.slice(0,Math.floor(i/zoneCols)).reduce((a,b)=>a+b,0)+6,gs=rows[i];
  panels+='<g class="compact-zone" data-scope="'+key+'" role="button" tabindex="0" aria-label="Focus '+label+'"><text x="'+(x+8)+'" y="'+(y+23)+'">'+label+'</text><text class="compact-zone-count" x="'+(x+8)+'" y="'+(y+44)+'">'+gs.length+' systems · select to focus</text></g><path class="compact-divider" d="M'+(x+8)+' '+(y+55)+' H'+(x+zoneW-32)+'"/>';
  gs.forEach((n,j)=>{
   const nx=x+12+(j%nodeCols)*nodeW,ny=y+84+Math.floor(j/nodeCols)*pitch,query=state.mapSearch.toLowerCase(),match=!query||[n.name,...n.addresses].join(' ').toLowerCase().includes(query),hits=n.addresses.reduce((sum,ip)=>sum+(counts.get(ip)||0),0);
   const valid=!state.failures.has('inventory')&&freshness(state.cache.inventory,180).kind==='good';
   const observation=n.g?(valid?n.g.status:'stale inventory'):serviceState(n.service),color=['running','reachable'].includes(observation)?'#72ddbe':['stale','unreachable'].includes(observation)?'#e8bd79':'#728299';
   const badge=state.mapLayer==='services'?(n.g?machineServices(n.g).length:services.filter(s=>s.host===n.service.host).length)+' services':state.mapLayer==='detections'?hits+' sampled alerts':observation;
   const action=n.g?'data-machine="'+n.g.vmid+'"':'data-service="'+n.service.id+'"',point={x:nx+5,y:ny-5,id:n.id};positions.set(n.id,point);n.addresses.forEach(ip=>ips.set(ip,point));
   panels+='<g class="compact-machine '+(!match?'dimmed':'')+'" '+action+' role="button" tabindex="0" aria-label="Inspect '+esc(n.name)+'"><title>'+esc(n.name)+' · '+esc(badge)+' · '+esc(n.addresses.join(', ')||'IP unreported')+'</title><rect class="compact-hit" x="'+(nx-6)+'" y="'+(ny-20)+'" width="'+(nodeW-10)+'" height="'+(pitch-5)+'" rx="6"/><circle cx="'+(nx+5)+'" cy="'+(ny-5)+'" r="4" fill="'+color+'"/>'+(state.mapLabels?atlasNameLines(n.name,nodeW-38).map((line,k)=>'<text class="atlas-name-line" style="font:500 14px system-ui" textLength="'+Math.min(nodeW-38,atlasNameLines.canvas.getContext('2d').measureText(line).width).toFixed(2)+'" lengthAdjust="spacingAndGlyphs" x="'+(nx+17)+'" y="'+(ny+k*17)+'">'+esc(line)+'</text>').join(''):'')+((state.mapLayer==='services'||state.mapLayer==='detections')?'<text class="compact-badge" x="'+(nx+17)+'" y="'+(ny+labelLines*17)+'">'+esc(badge)+'</text>':'')+'</g>';
  });
 });
 const pairs=new Map();let unmapped=0;
 if(state.mapLayer==='connections')for(const {t} of samples){if(t.kind!=='connections')continue;const a=ips.get(t.source_ip),b=ips.get(t.destination_ip);if(!a||!b){unmapped++;continue}if(a.id===b.id)continue;const key=a.id+':'+b.id;if(!pairs.has(key))pairs.set(key,{a,b,n:0});pairs.get(key).n++}
 const links=[...pairs.values()].map(({a,b,n})=>'<path class="observed-wire" d="M'+a.x+' '+a.y+' Q'+((a.x+b.x)/2)+' '+(Math.min(a.y,b.y)-35)+' '+b.x+' '+b.y+'"><title>'+n+' records in loaded sample</title></path>').join('');
 const style=state.graphScale?'width:'+Math.round(w*state.graphScale)+'px;height:'+Math.round(h*state.graphScale)+'px':'width:100%;height:100%';
 const note=state.mapLayer==='connections'?pairs.size+' measured pairs · '+unmapped+' unmapped samples':'Configured membership · select a name for addresses, services and controls';
 return '<div class="graph-tools"><span class="count">'+esc(note)+'</span><div><button data-zoom="out" aria-label="Zoom topology out">−</button> <button data-zoom="fit">Fit all</button> <button data-zoom="in" aria-label="Zoom topology in">+</button></div></div><div class="topology compact-topology" aria-label="Network map fitted to the window"><svg style="'+style+'" preserveAspectRatio="xMidYMid meet" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="All configured machines and core appliances grouped by environment"><rect class="pan-surface" width="'+w+'" height="'+h+'" fill="transparent"/>'+links+panels+'</svg></div><div class="map-legend"><span>● VM power / appliance reachability · amber means stale or not reached</span><span>Fit all is automatic · zoom for detail · templates remain in Systems</span></div>';
}

function findings(limit=5){
 if(!["all","enterprise"].includes(state.scope))return empty("This workspace has not loaded the separate "+environments[state.scope]+" detection feed. Enterprise detections are shown only in Enterprise or All environments.");
 const rows=state.cache.security?.operator_focus||[];
 return rows.slice(0,limit).map((x,i)=>'<article class="rowitem"><div><button class="linkbutton" data-finding="'+esc(x.pattern_id||x.title)+'">'+esc(x.title||"Detection under review")+'</button><p>'+esc(x.summary||x.interpretation||"Open for available context")+'</p><p>'+count(x.detection_count)+' detections · '+esc(x.confidence_level||"Unverified")+' confidence</p></div>'+status(x.attention||"Review","warn")+'</article>').join("")||empty("No findings supplied by this source. This does not establish the absence of threats.");
}
function operationTargets(j){const ids=j.vmids?.length?j.vmids:j.vmid?[j.vmid]:[];return ids.map(id=>j.expected_names?.[String(id)]||machines().find(g=>Number(g.vmid)===Number(id))?.name||"Unresolved asset").join(", ")||"Phoenix control plane"}
function activity(limit=5){return scopedJobs().slice(0,limit).map(j=>'<div class="rowitem"><div><button class="linkbutton" data-job="'+esc(j.id)+'">'+esc(String(j.action||"Operation").replaceAll("_"," "))+'</button><p>'+esc(operationTargets(j))+' · '+clock(j.finished_at||j.created_at)+'</p></div>'+status(j.status||"Unknown",j.status==="succeeded"?"good":j.status==="failed"?"bad":"warn")+'</div>').join("")||empty("No operation records match this environment. Untargeted control-plane jobs appear in All environments.")}

Object.assign(state,{lens:"all",windowMinutes:60,windowOffset:0,traceId:null});
function investigationSlice(){
 const all=sampledTelemetry(),end=Date.now()-state.windowOffset*60000,start=end-state.windowMinutes*60000;
 return all.filter(({t})=>{const time=Date.parse(t.event_time);return time>=start&&time<=end&&(state.lens==="all"||t.kind===state.lens)&&(state.scope==="all"||[t.source_ip,t.destination_ip].some(ip=>endpointZone(ip)===state.scope))});
}
function traceModel(){
 const samples=investigationSlice(),gs=selectedMachines().filter(g=>!g.template),nodes=new Map(),edges=new Map(),byIP=new Map();
 for(const g of gs){const id="vm:"+g.vmid;nodes.set(id,{id,name:g.name,g,hits:0,zone:group(g)[0]});for(const ip of [...(g.addresses||[]),...(g.configured_addresses||[])])byIP.set(ip,id)}
 for(const {id,t} of samples){
  const ends=[t.source_ip,t.destination_ip].map(ip=>{if(!ip)return null;let key=byIP.get(ip);if(!key){key="ip:"+ip;if(!nodes.has(key))nodes.set(key,{id:key,name:ip,zone:endpointZone(ip)||"external",hits:0});}nodes.get(key).hits++;return key});
  if(ends.every(Boolean)&&ends[0]!==ends[1]){const key=ends.join("|");if(!edges.has(key))edges.set(key,{a:ends[0],b:ends[1],events:[]});edges.get(key).events.push({id,t})}
 }
 const focus=state.traceId;const related=new Set(focus?[focus]:[]);if(focus)for(const edge of edges.values())if(edge.a===focus||edge.b===focus){related.add(edge.a);related.add(edge.b)}
 const list=[...nodes.values()].sort((a,b)=>b.hits-a.hits||a.name.localeCompare(b.name));
 const visible=focus?list.filter(n=>related.has(n.id)):list.slice(0,45);
 const ids=new Set(visible.map(n=>n.id));return {samples,nodes:visible,allNodes:nodes,edges:[...edges.values()].filter(e=>ids.has(e.a)&&ids.has(e.b)),focus};
}
function evidenceScene(model){
 const zones=[...new Set(model.nodes.map(n=>n.zone||"external"))].sort((a,b)=>["enterprise","range","sandbox","dmz","unassigned","unknown","external"].indexOf(a)-["enterprise","range","sandbox","dmz","unassigned","unknown","external"].indexOf(b));
 const width=Math.max(1000,zones.length*235),positions=new Map(),maxRows=Math.max(1,...zones.map(z=>model.nodes.filter(n=>(n.zone||"external")===z).length)),height=Math.max(360,80+maxRows*64);
 const columns=zones.map((z,i)=>{const x=i*width/zones.length+20,w=width/zones.length-40;let content='<rect class="atlas-lane" x="'+x+'" y="5" width="'+w+'" height="'+(height-15)+'" rx="12"/><text class="atlas-zone" x="'+(x+16)+'" y="33">'+esc(environments[z]||(z==="unassigned"?"Unassigned systems":"Unmapped addresses"))+'</text>';
 model.nodes.filter(n=>(n.zone||"external")===z).forEach((n,j)=>{const y=68+j*64;positions.set(n.id,{x:x+w/2,y:y+18});content+='<g role="button" tabindex="0" data-trace="'+esc(n.id)+'" class="trace-node '+(n.id===model.focus?'traced':'')+'" aria-label="Trace '+esc(n.name)+'"><title>'+esc(n.name)+' · '+n.hits+' sampled endpoint appearances</title><rect x="'+(x+10)+'" y="'+y+'" width="'+(w-20)+'" height="49" rx="7"/><circle cx="'+(x+24)+'" cy="'+(y+18)+'" r="3" fill="'+(n.g?.status==='running'?'#65ddb0':'#8090a8')+'"/><text x="'+(x+35)+'" y="'+(y+21)+'">'+esc(n.name.length>21?n.name.slice(0,19)+'…':n.name)+'</text><text class="trace-count" x="'+(x+24)+'" y="'+(y+37)+'">'+(n.g?n.g.status:'Unverified identity')+' · '+n.hits+' observations</text></g>'});return content}).join('');
 const edges=model.edges.map(e=>{const a=positions.get(e.a),b=positions.get(e.b);return '<path class="trace-edge" d="M'+a.x+' '+a.y+' C'+a.x+' '+(a.y-40)+' '+b.x+' '+(b.y-40)+' '+b.x+' '+b.y+'"><title>'+e.events.length+' sampled observations</title></path>'}).join('');
 return '<svg viewBox="0 0 '+width+' '+height+'" role="img" aria-label="Observed endpoint relationships grouped by environment">'+edges+columns+'</svg>';
}
function serviceTiles(items,limit=100){items=[...items].sort((a,b)=>Number(!!b.openable)-Number(!!a.openable)||String(a.name).localeCompare(String(b.name)));return '<div class="service-grid">'+items.slice(0,limit).map(x=>{const url=safeURL(x.url);return '<article class="service-tile"><div class="service-top"><span class="service-monogram">'+esc(String(x.name||'?').slice(0,2).toUpperCase())+'</span>'+status(x.status_label||x.status||'Unverified',x.reachable===true?'good':x.reachable===false?'warn':'')+'</div><button class="service-name" data-service="'+esc(x.id)+'">'+esc(x.name)+'</button><span class="service-host">'+esc(x.host)+' · '+esc(x.environment)+'</span><p>'+esc(x.purpose)+'</p><div class="service-actions"><button data-service="'+esc(x.id)+'">Details</button>'+'<a href="/tools/?service='+encodeURIComponent(x.id)+'">Diagnose ↗</a>'+(x.id==='plex'?'<a href="#plex">Plex dashboard ↗</a>':'')+(url&&x.openable?'<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Launch ↗</a>':'<span>'+esc(x.reason||'No browser access')+'</span>')+'</div></article>'}).join('')+'</div>'}
function workspaceSummary(items){const key=['services','availability'].includes(state.page)?'services':'inventory';return '<div class="workspace-summary">'+items.map(([label,value,detail])=>'<button class="indicator-button" data-source="'+key+'" data-focus="'+esc(label)+'" aria-label="Inspect '+esc(label)+'"><span>'+esc(label)+'</span><strong>'+esc(value)+'</strong><small>'+esc(detail)+'</small><small>View details ↗</small></button>').join('')+'</div>'}
function servicesView(){
 const all=state.cache.services?.services||[],services=all.filter(x=>(state.scope==='all'||String(x.environment).toLowerCase()===state.scope)&&[x.name,x.host,x.category,x.purpose].join(' ').toLowerCase().includes(state.serviceSearch||''));
 const order=['Infrastructure','Network','Storage','Security','Monitoring','Identity','Media','Access','Exercises'];
 const groups=[...new Set(services.map(s=>s.category||'Other'))].sort((a,b)=>(order.indexOf(a)<0?99:order.indexOf(a))-(order.indexOf(b)<0?99:order.indexOf(b)));
 const fresh=freshness(state.cache.services),browser=services.filter(s=>s.openable&&safeURL(s.url)).length;
 const row=s=>{const current=serviceState(s),url=safeURL(s.url);return '<article class="service-entry"><div class="service-entry-main"><button class="linkbutton" data-service="'+esc(s.id)+'">'+esc(s.name)+'</button><span>'+esc(s.host||'Host not reported')+' · '+esc(environments[String(s.environment).toLowerCase()]||s.environment||'Unassigned')+'</span></div><div class="service-entry-controls">'+status(availabilityStates[current],current==='reachable'?'good':['unreachable','stale','held'].includes(current)?'warn':'')+(url&&s.openable?'<a class="service-open" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer" aria-label="Open '+esc(s.name)+'">Open ↗</a>':'<button data-service="'+esc(s.id)+'">Access details</button>')+'</div></article>'};
 return title('APPLICATIONS','Services','')+'<div class="workspace-layout">'+workspaceSummary([['Services',services.length,'In the selected environment'],['Reachable',services.filter(s=>serviceState(s)==='reachable').length,'Current service checks'],['Browser access',browser,'Web interfaces'],['Updated',clock(state.cache.services?.observed_at),state.failures.has('services')?'Collection failed':fresh.label]])+'<div class="toolbar service-filter"><input id="service-search" type="search" aria-label="Search services" placeholder="Search by service, host or purpose" value="'+esc(state.serviceSearch||'')+'"><span class="count">Select a service name for its purpose, address and access details.</span></div><div class="service-sections">'+groups.map(g=>'<section class="workspace-section service-group"><div class="workspace-heading"><h2>'+esc(g)+'</h2><span class="count">'+services.filter(s=>(s.category||'Other')===g).length+'</span></div>'+services.filter(s=>(s.category||'Other')===g).sort((a,b)=>String(a.name).localeCompare(String(b.name))).map(row).join('')+'</section>').join('')+'</div>'+(services.length?'':empty('No services match your search.'))+'</div>';
}

function bandwidthView(){
 const b=state.cache.bandwidth||{},fresh=!state.failures.has('bandwidth')&&b.available&&freshness(b,180).kind==='good',last=fresh?b.latest:null;
 const rate=n=>Number.isFinite(n)?(n>=1e9?(n/1e9).toFixed(2)+' Gbps':n>=1e6?(n/1e6).toFixed(2)+' Mbps':(n/1e3).toFixed(1)+' Kbps'):'—';
 const volume=n=>Number.isFinite(n)?(n>=2**40?(n/2**40).toFixed(2)+' TiB':n>=2**30?(n/2**30).toFixed(2)+' GiB':(n/2**20).toFixed(1)+' MiB'):'—';
 const coverage=t=>t?.covered_seconds?Math.round(t.covered_seconds/60)+' min observed of '+(t.window_seconds/3600)+'h':'Collecting the first interval';
 const hour=b.totals?.['3600'],day=b.totals?.['86400'],series=(b.series||[]).filter(x=>Number.isFinite(x.download_bps)&&Number.isFinite(x.upload_bps));
 const end=Number(b.observed_at)||Date.now()/1000,start=end-3600,peak=Math.max(1,...series.flatMap(x=>[x.download_bps,x.upload_bps]));
 const x=t=>Math.max(0,Math.min(1000,(t-start)/3600*1000)),y=v=>135-v/peak*120;
 const paths=key=>series.map(p=>'M'+x(p.start).toFixed(1)+','+y(p[key]).toFixed(1)+' H'+x(p.at).toFixed(1)).join(' ');
 const measured=t=>t?.covered_seconds?volume(t.download_bytes+t.upload_bytes):'—';
 return '<section class="bandwidth-panel"><div class="sectionhead"><div><span class="eyebrow">INTERNET EDGE · ALL ENVIRONMENTS</span><h2>Bandwidth consumption</h2></div><button data-source="bandwidth">'+status(!fresh?'Unavailable / stale':last?'Measuring':'Warming up',fresh&&last?'good':'warn')+' Inspect source ↗</button></div><div class="measurements">'+stat('WAN download',rate(last?.download_bps),last?'Average over '+Math.round(last.seconds)+' seconds':'Waiting for two current observations')+stat('WAN upload',rate(last?.upload_bps),'Traffic leaving Cerberus for the Internet')+stat('Usage · last hour',measured(hour),coverage(hour))+stat('Usage · last 24 hours',measured(day),coverage(day))+'</div><div class="bandwidth-legend"><span class="bw-download">● Download</span><span class="bw-upload">● Upload</span><span>Peak scale '+rate(peak)+' · last hour'+(!fresh?' · last-known history':'')+'</span></div>'+(series.length?'<svg class="bandwidth-chart" viewBox="0 0 1000 150" preserveAspectRatio="none" role="img" aria-label="Last hour of observed WAN download and upload rates; gaps mean no measurement"><path class="bw-grid" d="M0 15H1000 M0 75H1000 M0 135H1000"/><path class="bw-download-line" d="'+paths('download_bps')+'"/><path class="bw-upload-line" d="'+paths('upload_bps')+'"/></svg>':empty('Building traffic history. Usage before collection began is not included.'))+'<div class="bandwidth-axis"><span>1 hour ago</span><span>'+clock(b.observed_at)+'</span></div><details class="prose"><summary>Download / upload totals and measurement coverage</summary>'+table(['Window','Downloaded','Uploaded','Coverage'],[[hour,'Last hour'],[day,'Last 24 hours']].map(([t,label])=>'<tr><td>'+label+'</td><td>'+(t?.covered_seconds?volume(t.download_bytes):'—')+'</td><td>'+(t?.covered_seconds?volume(t.upload_bytes):'—')+'</td><td>'+coverage(t)+'</td></tr>'))+'<p>Cerberus WAN '+esc(b.interface||'pending')+' · '+esc(b.reason||'Waiting for WAN counter collection.')+'</p><p>Collection began '+clock(b.recording_since)+'. Totals combine upload and download. Internal LAN transfers are excluded. This network-wide panel is independent of the environment filter.</p></details></section>';
}

function vpnEgressView(){
 const v=state.cache.protonEgress||{},age=Date.now()/1000-Number(v.observed_at||0);
 const fresh=age>=0&&age<45&&!v.stale&&!state.failures.has('protonEgress'),online=fresh&&v.proton_reachable===true&&v.interface_up!==false&&v.tunnel_probe_passed!==false;
 const fallback=fresh&&v.status==='fallback',isp=fresh&&v.wan_fallback_available===true;
 const delay=parseFloat(v.gateway_delay),loss=parseFloat(v.gateway_loss),degraded=online&&((Number.isFinite(delay)&&delay>150)||(Number.isFinite(loss)&&loss>0));
 const tunnelFailed=fresh&&(v.proton_reachable===false||v.interface_up===false||v.tunnel_probe_passed===false||fallback);
 const gatewayTone=!fresh?'warn':v.interface_up===false?'bad':'good';
 const protonTone=!fresh?'warn':tunnelFailed?'bad':online?'good':'warn';
 const internetTone=!fresh?'warn':protonTone==='good'?'good':online?'warn':isp?'warn':tunnelFailed?'bad':'warn';
 const tone=protonTone==='bad'?'failed':protonTone==='warn'?'degraded':'connected';
 const title=tunnelFailed?'Proton connection lost':online?'Proton connected':'Connection status unverified';
 const summary=tunnelFailed?(isp?'Proton is unavailable. General Internet access can use ISP fallback; media downloads must remain blocked.':'Proton is unavailable and no ISP fallback is verified.'):online?'Internet access is configured through Proton, with automatic ISP fallback.':fallback?'Proton is unavailable. General Internet traffic is configured to fall back to your ISP.':'Current connection evidence is unavailable. The last observation cannot confirm the active route.';
 const exit=v.exit_identity||{},exitAge=Date.now()/1000-Number(exit.observed_at||0),exitVerified=online&&exit.status==='verified'&&exitAge>=0&&exitAge<=90&&typeof exit.address==='string'&&/^\d{1,3}(\.\d{1,3}){3}$/.test(exit.address);
 const metric=(label,value,note)=>'<button class="egress-fact indicator-button'+(label==='PROTON LATENCY'&&degraded?' egress-performance-warning':'')+'" data-source="protonEgress" data-focus="'+esc(label)+'"><span>'+label+'</span><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small></button>';
 return `<section class="egress-hero egress-${tone}" aria-labelledby="egress-title">
  <div class="egress-topline"><span class="eyebrow">INTERNET CONNECTION</span><div class="egress-actions" role="group" aria-label="Connection actions"><button class="egress-inspect" data-source="protonEgress">Connection details ↗</button><a class="egress-inspect" href="/proton-profiles/">Proton locations ↗</a></div></div>
  <div class="egress-heading"><div class="egress-emblem" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M24 5 39 11v12c0 10-8 16-15 20C17 39 9 33 9 23V11Z"/><path d="m17 24 5 5 10-11"/></svg></div><div><div class="egress-state" role="status"><i aria-hidden="true"></i>${tunnelFailed?(isp?'ISP FALLBACK AVAILABLE':'TUNNEL DOWN'):online?'TUNNEL ONLINE':'AWAITING VERIFICATION'}</div><h1 id="egress-title">${title}</h1><p>${summary}</p></div></div>
  <div class="egress-route" aria-label="Configured Internet route with current gateway status">
   <div class="egress-hop route-${fresh?'good':'warn'}" data-route-state="${fresh?'good':'warn'}"><span>01 / SOURCE</span><strong>Your network</strong><small>${fresh?'Route configured':'Status unverified'}</small></div>
   <span class="egress-wire route-${gatewayTone}" data-route-state="${gatewayTone}" aria-hidden="true">→</span>
   <div class="egress-hop route-${gatewayTone}" data-route-state="${gatewayTone}"><span>02 / GATEWAY</span><strong>Cerberus · tunnel origin</strong><small>${!fresh?'Status unverified':v.interface_up===false?'VPN interface down':'Gateway reporting'}</small></div>
   <span class="egress-wire route-${protonTone}" data-route-state="${protonTone}" aria-hidden="true">→</span>
   <div class="egress-hop egress-hop-proton route-${protonTone}" data-route-state="${protonTone}"><span>03 / PRIMARY</span><strong>Proton VPN</strong><small class="proton-public-exit" data-proton-exit><span>External IP</span> <b>${exitVerified?esc(exit.address):'Awaiting verification'}</b></small><small data-proton-exit-age>${exitVerified?'Verified '+esc(clock(exit.observed_at)):esc(exit.message||'Public exit measurement not available')}</small><small data-proton-location>${esc(fresh&&v.location?.label?v.location.label:'Location not verified')}${fresh&&v.location?.server?' · '+esc(v.location.server):''}</small><small>${!fresh?'Status unverified':tunnelFailed?'Tunnel unavailable':degraded?'Connected · performance warning':online?'Tunnel reachable':'Not verified'}</small></div>
   <span class="egress-wire route-${internetTone}" data-route-state="${internetTone}" aria-hidden="true">→</span>
   <div class="egress-hop route-${internetTone}" data-route-state="${internetTone}"><span>04 / DESTINATION</span><strong>Internet</strong><small>${!fresh?'Route unverified':protonTone==='good'?'Via Proton':online&&!tunnelFailed?'Proton degraded':isp?'ISP fallback available':tunnelFailed?'No verified route':'Route unverified'}</small></div>
  </div>
  <div class="egress-facts">${metric('ISP FALLBACK',isp?'Ready':fresh?'Unavailable':'Unverified','General Internet access on tunnel failure')}${metric('MEDIA ACQUISITION',online&&!tunnelFailed?'Permitted':'Pause required',online&&!tunnelFailed?'Requests and downloads remain gated':'Services stop when Proton cannot be verified')}${metric('PROTON LATENCY',fresh&&Number.isFinite(delay)?Math.round(delay)+' ms':'—',degraded?'Performance needs attention':'Gateway monitor measurement')}${metric('PACKET LOSS',fresh&&Number.isFinite(loss)?loss+'%':'—','Loss measured by Cerberus')}</div>
  <div class="egress-bottomline"><span>WG1 management · independent route</span><span>${fresh?'Updated':'Last observation'} ${clock(v.observed_at)}</span></div>
 </section>`;
}


function setEnvironment(scope){
 if(!Object.hasOwn(environments,scope))return;
 state.scope=scope;state.pageIndex=0;state.traceId=null;state.selected=null;
 try{sessionStorage.setItem('phoenix-environment',scope)}catch{}
 render();
}
function scopedJobs(){return (state.cache.operations?.jobs||[]).filter(j=>{
 if(state.scope==='all')return true;
 const ids=j.vmids?.length?j.vmids:j.vmid?[j.vmid]:[];
 if(ids.length)return ids.some(id=>machines().some(g=>Number(g.vmid)===Number(id)&&group(g).includes(state.scope)));
 return String(j.environment||'').toLowerCase()===state.scope;
})}
function overviewDependencies(){
 if(state.scope==='all'||state.scope==='enterprise')return '';
 const model=state.cache.environment;if(!model?.nodes)return empty('Shared dependency evidence is not available yet.');
 const nodes=new Map(model.nodes.map(n=>[n.id,n])),selected=new Set(selectedMachines().filter(g=>!g.template).map(g=>'vm:'+g.vmid));
 for(const n of model.nodes)if(n.environment===state.scope)selected.add(n.id);
 const included=new Set(selected),edges=[];
 for(let depth=0;depth<4;depth++){let changed=false;for(const e of model.edges||[]){if(included.has(e.to)&&!included.has(e.from)&&['compute','storage','network','service','dependency'].includes(e.kind)){included.add(e.from);edges.push(e);changed=true}}if(!changed)break}
 const providers=[...included].filter(id=>!selected.has(id)).map(id=>nodes.get(id)).filter(n=>n?.environment==='enterprise');
 return '<section class="scope-dependencies"><div class="sectionhead"><h2>Shared Enterprise dependencies</h2><button data-page="operate">Inspect dependency model ↗</button></div><p>Supporting infrastructure remains Enterprise. These relationships do not add it to '+esc(environments[state.scope])+'. Model '+esc(freshness(model,180).label.toLowerCase())+'.</p>'+(providers.length?providers.map(n=>'<details><summary>'+esc(n.name)+' · Enterprise dependency</summary><p>'+esc(n.detail||n.status)+'</p><p>'+esc(edges.filter(e=>e.from===n.id).map(e=>e.kind+' · '+e.evidence).join('; '))+'</p></details>').join(''):empty('No shared Enterprise dependency was established by the loaded graph.'))+'</section>';
}
function overviewScope(){
 const descriptions={all:'Availability, activity and evidence across the environment.',enterprise:'Essential services and infrastructure. Inspect failed checks and coverage before acting.',range:'Exercise targets and readiness. Running machines alone do not prove a working exercise.',sandbox:'Experimental workloads and recovery access. Stopped systems are not automatically failures.',dmz:'Service exposure and boundary traffic. Reachability does not prove that a service is securely configured.'};
 return '<section class="scope-context" data-overview-scope="'+state.scope+'"><div class="sectionhead"><div><span class="eyebrow">SELECTED ENVIRONMENT</span><h2>'+esc(environments[state.scope])+'</h2></div><button data-page="assets">Inspect systems ↗</button></div><p>'+descriptions[state.scope]+'</p><div class="toolbar">'+(['range','sandbox'].includes(state.scope)?'<a href="/range-exercises/">OWASP exercises ↗</a><button data-overview-recovery>Baselines & recovery ↗</button>':'')+'<button data-page="services">Browse scoped services ↗</button><button data-page="investigations">Inspect telemetry ↗</button></div><p class="count">Selection filters this overview and persists through navigation. Internet-edge measurements remain network-wide. Cross-boundary traffic keeps both endpoints visible.</p></section>';
}
function environmentStrip(){return '<div class="environment-strip" aria-label="Overview environment selection">'+Object.entries(environments).map(([k,label])=>{
 const gs=machines().filter(g=>!g.template&&(k==='all'||group(g).includes(k))),services=availabilityServices(k),review=services.filter(x=>['unreachable','held','stale'].includes(serviceState(x))).length,known=freshness(state.cache.inventory).kind==='good'&&!state.failures.has('inventory');
 return '<button class="environment-link zone-'+k+'" data-environment="'+k+'" aria-pressed="'+(state.scope===k)+'"><span><strong>'+label+'</strong><small>'+(known?gs.filter(g=>g.status==='running').length+' running / '+gs.length+' systems':'Power observation unavailable')+'</small><small>'+review+' service checks need review</small></span></button>'
}).join('')+'</div>'}

function commandWithoutUpdateSummary(){
 const gs=selectedMachines().filter(g=>!g.template),running=gs.filter(g=>g.status==='running'),services=(state.cache.services?.services||[]).filter(x=>state.scope==='all'||String(x.environment).toLowerCase()===state.scope),model=traceModel(),focus=model.allNodes.get(state.traceId),f=freshness(state.cache.inventory),coverage=freshness(state.cache.coverage?.coverage),signals=new Map();
 for(const e of model.samples){if(focus&&![e.t.source_ip,e.t.destination_ip].some(ip=>focus.id==='ip:'+ip||[...(focus.g?.addresses||[]),...(focus.g?.configured_addresses||[])].includes(ip)))continue;const key=eventTitle(e.t);if(!signals.has(key))signals.set(key,{event:e,n:0});signals.get(key).n++}
 const zones=Object.entries(environments).filter(([k])=>k!=='all');
 return '<section class="mission" data-environment-scope="'+state.scope+'">'+migrationFailureBanner()+vpnEgressView()+clarityOverview()+environmentStrip()+overviewScope()+overviewDependencies()+bandwidthView()+bandwidthActivityView()+availabilityBoard()+'<div class="mission-grid"><section class="mission-main"><div class="sectionhead"><div><span class="eyebrow">LIVE CONTEXT</span><h2>Network activity</h2></div><button data-page="topology">Open atlas ↗</button></div><div class="activity-controls"><div class="lens-switch">'+Object.entries({all:'All signals',detections:'Detections',dns:'DNS',connections:'Connections',firewall:'Firewall'}).map(([k,v])=>'<button data-lens="'+k+'" aria-pressed="'+(state.lens===k)+'">'+v+'</button>').join('')+'<div class="time-presets">'+[15,60,360,1440].map(n=>'<button data-time-window="'+n+'" aria-pressed="'+(state.windowMinutes===n)+'">'+(n<60?n+'m':n/60+'h')+'</button>').join('')+'<button id="map-pause">'+(state.refreshPaused?'Resume updates':'Pause updates')+'</button></div></div><div class="relationship-canvas">'+evidenceScene(model)+'</div><div class="map-caption"><span>'+model.nodes.length+' endpoints · '+model.edges.length+' observed pairs. Bounded sample; missing traffic is unknown.</span><button id="trace-reset" '+(!focus?'disabled':'')+'>Clear focus</button></div>'+(focus?'<div class="focus-banner"><div><strong>'+esc(focus.name)+'</strong><span>'+focus.hits+' sampled endpoint appearances</span></div>'+(focus.g?'<button data-machine="'+focus.g.vmid+'">Inspect system ↗</button>':'<span>Unverified address</span>')+'</div>':'')+'<div class="sectionhead"><div><span class="eyebrow">QUICK ACCESS</span><h2>Applications</h2></div><button data-page="services">All services ↗</button></div>'+(services.length?serviceTiles(services,8):empty('No application services are catalogued for this environment.'))+'</section><aside class="mission-rail"><section><div class="sectionhead"><h2>Needs review</h2><button data-page="investigations" aria-label="Open security investigations">↗</button></div>'+findings(3)+'</section><section><div class="sectionhead"><h2>Signal stream</h2><span class="count">Grouped sample</span></div><div class="compact-signals">'+([...signals.values()].slice(0,6).map(({event,n})=>'<button data-scene-event="'+esc(event.id)+'"><span class="signal-dot"></span><span><strong>'+esc(eventTitle(event.t))+'</strong><small>'+esc(event.t.source_ip||'Unknown')+' → '+esc(event.t.destination_ip||'Unknown')+'</small><time>'+clock(event.t.event_time)+'</time></span><b>×'+n+'</b></button>').join('')||empty('No observations in this sample.'))+'</div></section><section><div class="sectionhead"><h2>Recent operations</h2><button data-page="operations" aria-label="Open operations">↗</button></div>'+activity(3)+'</section></aside></div></section>';
}

function assets(){
 const assetTabs='<div class="toolbar">'+Object.entries({machines:"Machines",security:"Security coverage",storage:"Storage",certificates:"Certificates",media:"Plex & media"}).map(([id,label])=>'<button data-asset-view="'+id+'" aria-pressed="'+((state.assetView||"machines")===id)+'">'+label+'</button>').join("")+'</div>';
 if(state.assetView==="security")return title("SYSTEMS","Security coverage","")+assetTabs+securityCoverageView();
 if(state.assetView==="media")return title("MEDIA","Plex","")+assetTabs+mediaView();
 if(state.assetView==="storage")return title("SYSTEMS","Storage","Pool health, capacity and backup status.")+assetTabs+storageView();
 if(state.assetView==="certificates")return title("SYSTEMS","Certificates","Validity and renewal status for the reported certificate.")+assetTabs+certificateView();
 const gs=selectedMachines().filter(g=>String(g.name).toLowerCase().includes(state.search.toLowerCase()));
 const services=(state.cache.services?.services||[]).filter(s=>(state.scope==="all"||String(s.environment).toLowerCase()===state.scope)&&[s.name,s.host,s.purpose].join(" ").toLowerCase().includes(state.search.toLowerCase()));
 const rows=gs.slice(state.pageIndex*100,(state.pageIndex+1)*100);
 return title("INVENTORY","Systems","")+assetTabs+workspaceSummary([['Machines',gs.filter(g=>!g.template).length,'In the selected environment'],['Running',freshness(state.cache.inventory).kind==='good'&&!state.failures.has('inventory')?gs.filter(g=>!g.template&&g.status==='running').length:'Unknown','Current power state'],['Templates',gs.filter(g=>g.template).length,'Reusable machine images'],['Updated',clock(state.cache.inventory?.observed_at),state.failures.has('inventory')?'Collection failed':freshness(state.cache.inventory).label]])+
 '<div class="toolbar"><input id="asset-search" aria-label="Filter machines and services" placeholder="Filter machines, services, or purpose" value="'+esc(state.search)+'"><span class="count">'+gs.length+' inventory entries · '+services.length+' services</span></div>'+
 table(["Machine","Environment","Power","Addresses","Memory allocated","Inspect"],rows.map(g=>'<tr><td><strong>'+esc(g.name)+'</strong></td><td>'+esc(group(g).map(k=>environments[k]||k).join(" / "))+'</td><td>'+status(g.status,g.status==="running"?"good":"")+'</td><td>'+esc((g.addresses||[]).join(', ')||(g.configured_addresses||[]).join(', ')||[...new Set(machineServices(g).map(s=>s.address).filter(Boolean))].join(', ')||'Not reported')+'</td><td>'+(Number(g.maxmem||0)/1073741824).toFixed(1)+' GiB</td><td><button data-machine="'+g.vmid+'">Inspect ↗</button></td></tr>'))+
 '<div class="pager"><span>Up to 100 machines per page</span><div><button data-pager="-1" '+(state.pageIndex===0?"disabled":"")+'>Previous</button> <button data-pager="1" '+((state.pageIndex+1)*100>=gs.length?"disabled":"")+'>Next</button></div></div>'+
 '<div class="sectionhead"><h2>Service directory</h2><span class="count">Reachability is distinct from application health</span></div>'+
 table(["Service","Host","Purpose","Observed state","Access"],services.map(s=>{const url=safeURL(s.url);return '<tr><td><button class="linkbutton" data-service="'+esc(s.id)+'">'+esc(s.name)+'</button></td><td>'+esc(s.host)+'</td><td>'+esc(s.purpose)+'</td><td>'+status(s.status_label||s.status||"Unverified",s.reachable?"good":"warn")+'</td><td>'+(url&&s.openable?'<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Open service ↗</a>':esc(s.reason||"Access unavailable"))+'</td></tr>'}));
}


const bytes=v=>v==null||!Number.isFinite(Number(v))?"Not observed":(Number(v)/1099511627776>=1?(Number(v)/1099511627776).toFixed(2)+" TiB":(Number(v)/1073741824).toFixed(1)+" GiB");
function caladanStorageFabric(){
 if(!['all','enterprise'].includes(state.scope))return '';
 const net=state.cache.caladanNetwork||{},current=!state.failures.has('caladanNetwork')&&net.available&&freshness(net,180).kind==='good';
 const lacp=net.mode==='802.3ad',active=current?net.active:'unverified',ports={eno3:'ether39',eno4:'ether35',eno1:'ether36',eno2:'ether40'};
 const members=Array.isArray(net.members)?net.members:[];
 const rows=members.length?members:[{name:'eno3'},{name:'eno4'},{name:'eno1'},{name:'eno2'}];
 const participating=current?rows.filter(m=>lacp?m.distributing:m.name===active&&m.link==='up').length:0;
 const capacity=current?rows.filter(m=>lacp?m.distributing:m.name===active&&m.link==='up').reduce((n,m)=>n+(parseInt(m.speed)||0),0):null;
 const height=Math.max(300,rows.length*58+48),bottom=height+65;
 const paths=rows.map((m,i)=>{const y=64+i*58,up=current&&m.link==='up',live=up&&(lacp?m.distributing:m.name===active),kind=!current?'unverified':live?'active':up?'standby':m.link==='down'?'down':'unverified';const label=!current?'UNVERIFIED':live?(lacp?'LACP ACTIVE':'ACTIVE'):up?(lacp?'NEGOTIATING':'STANDBY'):m.link==='down'?'DOWN':'UNKNOWN';return '<g class="caladan-member" data-interface="'+esc(m.name)+'"><path class="caladan-path path-'+kind+'" d="M260 '+y+' H720"/><text x="490" y="'+(y-12)+'" text-anchor="middle">'+esc((ports[m.name]||'Port not mapped')+' → '+m.name+' · '+(current?(m.speed||'Speed unknown'):'Speed unverified')+' · '+label)+'</text></g>'}).join('');
 return '<section class="storage-fabric caladan-fabric"><div class="sectionhead"><div><span class="eyebrow">ENTERPRISE / STORAGE CONNECTIONS</span><h2>Caladan connection paths</h2></div><button data-source="caladanNetwork">Inspect link evidence ↗</button></div><p class="count">'+esc(current?'Observed '+clock(net.observed_at):'Link state unavailable or stale')+' · '+(lacp?'802.3ad LACP · VLAN80 · traffic distributed across negotiated members.':'active-backup · VLAN80 · one active member carries traffic.')+'</p><div class="fabric-scroll"><svg viewBox="0 0 1080 '+(bottom+65)+'" role="img" aria-label="RelayX to Caladan: four onboard network members in bond0, then tagged VLAN80. '+esc(lacp?'LACP distributing members: '+participating:'Active member: '+active)+'.">'+paths+'<g><rect x="20" y="20" width="240" height="'+height+'" rx="14"/><text class="fabric-name" x="40" y="53">RelayX</text><text x="40" y="85">Management switching</text><text x="40" y="115">Tagged VLAN80</text><text x="40" y="145">Four recorded port mappings</text></g><g><rect x="720" y="20" width="340" height="'+height+'" rx="14"/><text class="fabric-name" x="740" y="53">Caladan</text><text x="740" y="85">bond0 → vlan80</text><text x="740" y="115">192.168.80.13 · Enterprise</text><text x="740" y="145">'+esc(lacp?'LACP members: '+(current?participating+' / '+rows.length:'unverified'):'Active: '+active)+'</text><text x="740" y="175">'+esc(capacity===null?'Capacity unverified':(capacity/1000)+' Gb '+(lacp?'aggregate link capacity':'active capacity'))+'</text><text x="740" y="205">'+esc(lacp?'Single connection: up to 1 Gb':'Standby links provide redundancy')+'</text></g><path class="fabric-storage" d="M260 '+bottom+' H720"/><rect x="20" y="'+(bottom-22)+'" width="240" height="50" rx="12"/><text class="fabric-name" x="40" y="'+(bottom+10)+'">Forge-01</text><text x="490" y="'+(bottom-12)+'" text-anchor="middle">Logical storage path via RelayX</text><text x="740" y="'+(bottom+10)+'">Caladan storage services</text></svg></div><p class="count">Solid green: '+(lacp?'LACP collecting / distributing':'active')+' · dashed teal: '+(lacp?'link up / negotiating':'link up / standby')+' · red: down · gray: unverified. Dotted blue: logical storage access, not a live link-health indicator. Link speed is negotiated capacity, not measured throughput.</p><details class="prose"><summary>Interface and switch-port evidence</summary>'+table(['RelayX port','Caladan NIC','Link','Speed','Role'],rows.map(m=>'<tr><td>'+esc(ports[m.name]||'Not mapped')+'</td><td>'+esc(m.name)+'</td><td>'+esc(current?(m.link||'Unknown'):'Unverified')+'</td><td>'+esc(current?(m.speed||'Unknown'):'Unverified')+'</td><td>'+esc(current?((lacp?m.distributing:m.name===active)?(lacp?'LACP active':'Active'):m.link==='up'?(lacp?'Negotiating':'Standby'):'Unavailable'):'Unverified')+'</td></tr>'))+'<p>Port mappings were established on 14 October and checked against RelayX configuration on 15 October 2026. Live member status comes from Caladan every minute and becomes unverified after three minutes. LACP role requires both actor and partner collecting/distributing flags. Link-up alone does not establish membership. No cable-failure test was forced. The removed 10 Gb NIC is not part of this connection path.</p></details><div class="fabric-services"><button data-service="caladan">Caladan services ↗</button><button data-service="arrakis">Arrakis services ↗</button><button data-service="plex">Plex services ↗</button></div></section>';
}

function caladanStorageView(){
 const c=(state.cache.services?.services||[]).find(s=>s.id==='caladan'),b=c?.storage_baseline;
 if(!b)return '';
 return '<div class="sectionhead"><h2>Caladan · Enterprise storage</h2><button data-service="caladan">Inspect service ↗</button></div><p class="count">Provisioning baseline verified '+clock(b.verified_at)+' · current disk alerts are available in Security Onion and Wazuh.</p>'+table(['Layout','Encryption','Initial usable capacity','Enterprise capacity limit'],['<tr><td>'+esc(b.layout)+'</td><td>'+esc(b.encryption)+'</td><td>'+bytes(b.initial_usable_bytes)+'</td><td>'+bytes(b.enterprise_quota_bytes)+'</td></tr>'])+'<details class="prose"><summary>Datasets, recovery and maintenance</summary><p>'+esc(b.verification)+'</p><p>'+esc(b.sharing)+'</p><p>Snapshots: '+esc(b.snapshot_retention)+'</p><p>'+esc(b.maintenance)+'</p>'+table(['Private encrypted dataset'],(b.datasets||[]).map(d=>'<tr><td>'+esc(d)+'</td></tr>'))+'</details>';
}
function storageRetentionView(a){
 const r=a?.retention,live=!!(a?.available&&r?.available&&freshness(a,180).kind==='good'&&freshness(r,180).kind==='good');
 const value=k=>live?bytes(r[k]):'Not observed';
 const policies=live?(r.snapshot_policies||[]).filter(x=>x.enabled).map(x=>x.lifetime_value+' '+String(x.lifetime_unit).toLowerCase()).join(' · '):'Not observed';
 return '<section class="prose"><div class="sectionhead"><h2>Storage retention & recovery</h2>'+status(live?'Current evidence':'Unavailable or stale',live?'good':'warn')+'</div><div class="measurements">'+stat('Live backup files',value('backup_live_bytes'),'Current archives in the encrypted backup dataset')+stat('Snapshot-held backup space',value('backup_snapshot_bytes'),'Deleted or changed blocks retained for recovery')+stat('Encrypted quota headroom',value('quota_available_bytes'),'Space available within the production dataset quota')+stat('Production encryption',live?(r.production_encrypted&&r.key_available?'Encrypted · unlocked':'Needs attention'):'Not observed','Encrypted production datasets; not a claim about every boot/system dataset')+'</div><p>Pool free space above measures the entire pool. Quota headroom measures the encrypted production allocation. These are different limits and must not be added together.</p><p>Source snapshot retention: <strong>'+esc(policies)+'</strong>. Original filesystem retirement: <strong>'+esc(live?(r.retirement_state==='ORIGINALS_RETIRED'?'Complete · originals removed':r.retirement_state):'Not observed')+'</strong>.</p><p>Snapshot-held space is recovery data, not a safe-to-delete estimate. Backup copies, NAS snapshots and independent replicas have separate retention policies. Protected baselines can exceed ordinary backup limits.</p><p class="count">Observed '+clock(r?.observed_at)+' · Existing background collection; no cleanup runs when this page opens.</p></section>';
}

function storageView(){
 if(!["all","enterprise"].includes(state.scope))return empty("Storage infrastructure is shown in Enterprise. No dedicated storage observation is loaded for this environment.");
 const a=state.cache.arrakis,inv=state.cache.inventory;
 const pools=a?.pools||[],stores=(inv?.storage||[]).filter(p=>p.enabled!==0);
 return '<div class="sectionhead"><h2>Arrakis · NAS pools</h2>'+status(freshness(a).label,freshness(a).kind)+'</div><p class="count">Observed '+clock(a?.observed_at)+' · '+esc(a?.os||"Version unavailable")+'</p>'+table(["Pool","Reported health","Used","Free","Capacity"],pools.map(p=>'<tr><td>'+esc(p.name)+'</td><td>'+status(p.health,p.health==="ONLINE"?"good":"warn")+'</td><td>'+bytes(p.used_bytes)+'</td><td>'+bytes(p.free_bytes)+'</td><td>'+bytes(p.size_bytes)+'</td></tr>'))+
 (a?.errors?.length?'<div class="empty">Collection limitations: '+a.errors.map(esc).join(" · ")+'</div>':"")+
 enterpriseStorageFabric()+caladanStorageView()+
 storageRetentionView(a)+
 '<div class="sectionhead"><h2>Forge · storage availability</h2>'+status(freshness(inv).label,freshness(inv).kind)+'</div>'+table(["Storage","Provider","Type","Availability","Used","Free","Total"],stores.map(p=>'<tr><td>'+esc(p.storage)+'</td><td>'+esc(String(p.storage).endsWith("-caladan")?"Caladan":["BACKUP","ISO","VM"].includes(p.storage)?"Arrakis":["local","local-lvm","daemon-seed"].includes(p.storage)?"Forge-01":"Not recorded")+'</td><td>'+esc(p.type)+'</td><td>'+status(p.active?"Active":"Inactive",p.active?"good":"warn")+'</td><td>'+bytes(p.used)+'</td><td>'+bytes(p.avail)+'</td><td>'+bytes(p.total)+'</td></tr>'))+
 '<div class="sectionhead"><h2>Dataset allocation</h2></div>'+table(["Dataset","Used","Available"],(a?.datasets||[]).map(d=>'<tr><td>'+esc(d.name)+'</td><td>'+bytes(d.used_bytes)+'</td><td>'+bytes(d.available_bytes)+'</td></tr>'));
}
function certificateView(){
 if(!["all","enterprise"].includes(state.scope))return empty("This certificate observation covers Enterprise services only.");
 const p=state.cache.pki,s=p?.state;
 if(!s)return empty("No certificate observation is available.");
 return '<div class="measurements">'+stat("Observed host",s.host||"Unknown",s.component||"Certificate")+stat("Validity",s.valid===true?"Valid":s.valid===false?"Invalid":"Unknown",s.state||"Unverified")+stat("Remaining",s.days_remaining==null?"—":Math.floor(s.days_remaining)+" days","Source certificate lifetime")+stat("Collection",freshness(p).label,clock(s.timestamp||p.timestamp))+'</div><div class="prose"><h2>Current assessment</h2><p>'+esc(s.reason||"No assessment supplied")+'</p><h3>Renewal decision</h3><p>'+esc(p.decision?.reason||"No decision available")+'</p><p>This observation covers the named component only. It is not a complete enterprise certificate inventory.</p></div>';
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-asset-view]");if(b){const view=b.dataset.assetView,route={machines:"system-inventory",security:"security-coverage",storage:"storage",certificates:"certificates",media:"plex"}[view];if(route)location.hash=route+(state.contextSystem&&["machines","security"].includes(view)?"?system="+encodeURIComponent(state.contextSystem):"");}});

function mediaPipelineView(){
 const h=state.failures.has('mediaPipeline')?null:state.cache.mediaPipeline;
 if(!h)return '<section class="plex-readiness"><h2>Download → Plex</h2>'+empty('Media health collection is unavailable. No healthy status is assumed.')+'</section>';
 const f=freshness(h,300),d=h.downloader||{},q=d.queue||{},s=d.storage||{},v=d.vpn||{},delivery=h.delivery||{};
 const live=f.kind==='good'&&!h.stale;
 const label=!live?'Observation stale':h.status==='maintenance'?'Storage maintenance':h.status==='healthy'?'Operating normally':h.status==='error'?'Action needed':'Needs attention';
 const checks=(h.checks||[]).map(c=>'<tr><td>'+esc(c.name)+'</td><td>'+status(live?c.status:'stale',live&&c.status==='healthy'?'good':'warn')+'</td><td>'+esc(c.detail)+'</td></tr>');
 return '<section class="plex-readiness"><div class="sectionhead"><div><span class="eyebrow">AUTOMATED DELIVERY / EVERY TWO MINUTES</span><h2>Download → Import → Plex</h2></div>'+status(label,label==='Operating normally'?'good':'warn')+'</div>'+(h.maintenance?'<p class="lead">'+esc(h.maintenance.reason)+'</p>':'')+'<div class="measurements">'+stat('Downloader',!live?'Stale':!d.api_ok?'Unavailable':q.paused?'Paused':q.status||'Ready',d.api_ok?count(q.noofslots||0)+' queued · '+(q.speed||'0')+' KB/s':'Queue and speed unavailable')+stat('VPN protection',!live?'Stale':v.permitted&&!v.stale?'Verified':'Downloads blocked',v.reason||'Verification unavailable')+stat('Staging free',s.free_bytes==null?'Unknown':(s.free_bytes/1073741824).toFixed(0)+' GiB',(s.free_percent??'—')+'% free · filename checks '+(s.special_filename_check||'pending'))+stat('Indexed in Plex',delivery.verification_available===false?'Check unavailable':count(delivery.import_to_plex_matches||0)+' indexed imports',count(delivery.download_import_plex_matches||0)+' matched across all three stages')+'</div><div class="toolbar"><a class="console-launch" href="https://media-ops-01.daemon.home.arpa/requests/" target="_blank" rel="noopener noreferrer">Request content ↗</a><a class="console-launch" href="https://media-download-01.daemon.home.arpa:8443/" target="_blank" rel="noopener noreferrer">Open downloader ↗</a><button data-page="livetv">Public live TV →</button></div><details class="prose"><summary>Delivery checks and reasons · '+clock(h.observed_at)+'</summary>'+table(['Stage','State','Evidence'],checks)+'<p>'+esc(delivery.method||'')+'</p><p>Latest verified import: '+clock(delivery.latest_verified_import)+'. Historical failures and current service health are tracked separately. A paused queue may be intentional.</p></details></section>';
}
function liveTVDirectory(){
 const providers=[{"name": "Plex Free Live TV", "url": "https://watch.plex.tv/live-tv", "access": "Free streaming in Plex; regional lineup. Separate from your server tuner.", "channels": ["BBC Earth", "Top Gear", "Reuters", "France 24", "Euronews", "Bloomberg TV+"]}, {"name": "BBC Studios channels", "url": "https://advertising.bbcstudios.com/pdf/2025_NAM_BBC_Commercial_Media_Kit.pdf", "access": "Official channel directory; availability varies across Plex, Pluto and other partners.", "channels": ["BBC Earth", "BBC Travel", "BBC Comedy", "BBC Food", "Top Gear", "BBC Kids", "BBC Game Shows", "BBC Home & Garden", "BBC Sci-Fi", "Antiques Roadshow", "Impossible", "Doctor Who Classic"]}, {"name": "Samsung TV Plus — entertainment", "url": "https://www.samsung.com/uk/tvs/smart-tv/samsung-tv-plus/tv-channels/", "access": "Official UK channel directory; use a supported TV Plus device/app. Not imported into the Plex tuner.", "channels": ["Sky Arts", "Artist of the Year", "Challenge", "Pointless UK", "Tipping Point", "Wipeout Xtra", "Robot Wars by Mech+", "The Cube", "The Graham Norton Show", "8 Out Of 10 Cats", "Sony One Comedy TV", "Mr Bean Live Action", "Mr Bean Animated"]}, {"name": "Samsung TV Plus — documentaries and nature", "url": "https://www.samsung.com/uk/tvs/smart-tv/samsung-tv-plus/tv-channels/", "access": "Free channel service; region/device availability applies.", "channels": ["U&Transport", "U&The Past", "World War TV", "Wild Planet", "Adventure Earth", "NatureTime", "Real Wild", "River Monsters", "Terra Mater WILD", "Earth Touch", "WaterBear", "Love the Planet"]}, {"name": "Samsung TV Plus — film, food and travel", "url": "https://www.samsung.com/uk/tvs/smart-tv/samsung-tv-plus/tv-channels/", "access": "Free channel service; region/device availability applies.", "channels": ["British Screen Classics", "Great! Movies", "Moviesphere by Lionsgate", "Icon Film Channel", "Sony One Comedy HITS", "Sony One Action HITS", "Sci-Fi - Rakuten TV", "Thrillers - Rakuten TV", "The Jamie Oliver Channel", "Masterchef UK", "Great British Menu", "Hell’s Kitchen", "Journy TV", "Autentic Travel"]}, {"name": "Samsung TV Plus — sports and music", "url": "https://www.samsung.com/uk/tvs/smart-tv/samsung-tv-plus/tv-channels/", "access": "Official directory; event rights and region apply.", "channels": ["talkSPORT", "DP World Tour", "PGA Tour", "Tennis Channel", "RugbyPass TV", "DAZN Ringside", "Eurovision Sport", "Red Bull TV", "FIFA+", "Sky Sports Stories", "Sky Sports Classics", "Trace UK", "Trace Urban"]}, {"name": "Pluto TV", "url": "https://pluto.tv/", "access": "Free ad-supported web/app service; local lineup varies.", "channels": ["Movies", "Classic TV", "Crime", "Reality", "Nature", "Food", "Sports", "Kids"]}, {"name": "Rakuten TV", "url": "https://www.rakuten.tv/uk", "access": "Free ad-supported Live TV where available; rentals and purchases are separate.", "channels": ["British Screen Classics", "Movies", "News", "Music", "Sports", "Kids", "Lifestyle"]}, {"name": "Channelbox", "url": "https://www.channelbox.tv/", "access": "Free channel platform via its supported mobile app/Freeview/Freely routes.", "channels": ["TVP World", "France 24 English", "Euronews", "Bloomberg Television", "Music & Memories", "FUEL TV", "Extreme", "Action Hollywood Movies", "SCREAM TV", "FashionTV"]}, {"name": "Red Bull TV", "url": "https://www.redbull.tv/en", "access": "Official live channels and event replays; tuner results appear above.", "channels": ["World of Red Bull", "Padel", "Bike", "Adventure", "Motorsports", "Surfing", "Skateboarding", "Winter", "Action Reel"]}, {"name": "Eurovision Sport", "url": "https://eurovisionsport.com/en", "access": "Free account required; event and regional availability apply. Official site/app access.", "channels": ["Live competitions", "Event replays", "Highlights"]}, {"name": "Freely — UK television", "url": "https://www.freely.co.uk/channels", "access": "UK service with supported equipment and broadcaster requirements. Not configured as a Plex feed.", "channels": ["BBC", "ITV", "Channel 4", "5", "U network"]}, {"name": "GB News", "url": "https://www.gbnews.com/watch/live", "access": "Official web player; direct tuner integration not verified.", "channels": ["UK news and opinion"]}, {"name": "Al Jazeera English", "url": "https://www.aljazeera.com/video/live", "access": "Official web player; international English news. Direct tuner integration not verified.", "channels": ["International news", "Current affairs"]}, {"name": "Bloomberg Europe", "url": "https://www.bloomberg.com/live/europe", "access": "Official player may impose access requirements; direct tuner integration not verified.", "channels": ["Business and markets"]}, {"name": "Euronews English", "url": "https://www.euronews.com/live", "access": "Official web player. Previous direct stream returned an access error; not marked tuner-ready.", "channels": ["European and international news"]}];
 return '<section class="plex-readiness"><div class="sectionhead"><div><span class="eyebrow">OFFICIAL SERVICES</span><h2>More channels to explore</h2></div></div><p class="lead">Open a service below for its channels. These links do not mean the channels are installed on your Plex server. Availability depends on your location, account and device.</p>'+providers.map(p=>'<details class="prose"><summary>'+esc(p.name)+' · '+p.channels.length+' selections</summary><p>'+esc(p.access)+'</p><p>'+p.channels.map(esc).join(' · ')+'</p><a class="console-launch" href="'+esc(safeURL(p.url))+'" target="_blank" rel="noopener noreferrer">Open official service ↗</a></details>').join('')+'</section>';
}

function liveTVView(){
 if(!['all','enterprise'].includes(state.scope))return title('PLEX / PUBLIC BROADCASTS','Live TV','Enterprise media services.')+empty('Select Enterprise or All environments to view public live TV.');
 const h=state.cache.mediaPipeline||{},p=h.plex||{},tv=p.iptv||{},f=freshness(h,300);
 const url=safeURL(state.cache.plexHealth?.web_url);
 return title('PLEX / PUBLIC BROADCASTS','Live TV','Free broadcaster-published channels, integrated into your Plex server.')+'<div class="measurements">'+stat('Channels responding',count(tv.available||0)+' / '+count(tv.total||0),'Last stream-source check '+clock(tv.observed_at))+stat('Local tuner',tv.service||'Unknown','Bound to Plex localhost only')+stat('Plex registration',p.dvr_count?'Configured':'Not observed','Open Plex → Live TV / your server')+stat('Automatic updates',({up_to_date:'Current',updated:'Updated',deferred_busy:'Waiting for idle',failed:'Needs attention',rolled_back:'Rolled back'}[h.iptv_updates?.state]||'Not observed'),'Guarded stable releases · '+clock(h.iptv_updates?.observed_at))+'</div>'+(url?'<p><a class="console-launch" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Open Plex ↗</a></p>':'')+table(['Channel','Number','Availability','Source'],(tv.channels||[]).map(c=>'<tr><td>'+esc(c.name)+'</td><td>'+esc(c.number)+'</td><td>'+status(f.kind!=='good'?'Stale':c.status==='available'&&c.tuner_status==='verified'?'Tuner verified':c.tuner_status==='failed'?'Tuner failed':'Not verified',f.kind==='good'&&c.status==='available'&&c.tuner_status==='verified'?'good':'warn')+'</td><td>'+(safeURL(c.source)?'<a href="'+esc(safeURL(c.source))+'" target="_blank" rel="noopener noreferrer">Official broadcaster ↗</a>':'Unavailable')+'</td></tr>'))+'<details class="prose"><summary>Guide, playback and refresh</summary><p>The guide contains clearly labelled live-programming blocks, not a verified programme schedule. Playlist and guide refresh automatically every six hours. Source availability can change.</p><p>In Plex, choose Live TV from this server. There are no new public-facing ports, subscriptions or external tuner hardware. This lineup does not include paid cable channels.</p></details>'+liveTVDirectory();
}

function plexReadinessView(){
 const h=state.failures.has('plexHealth')?null:state.cache.plexHealth, f=freshness(h),idx=h?.automatic_indexing,b=h?.backup;
 const readiness=!h?'Unavailable':f.kind!=='good'?f.label:h.healthy?'Ready':'Needs attention';
 const check=v=>v===true?'Verified':v===false?'Not verified':'Not observed';
 const link=safeURL(h?.web_url);
 const jobs=[['Plex','PLEX-01'],['Requests & imports','MEDIA-OPS-01'],['Downloader','MEDIA-DOWNLOAD-01']];
 return '<section class="plex-readiness"><div class="sectionhead"><div><span class="eyebrow">PLEX / SERVICE READINESS</span><h2>Playback readiness</h2></div>'+status(readiness,readiness==='Ready'?'good':'warn')+'</div><p class="count">Health observed '+clock(h?.observed_at)+' · '+esc(f.label)+'. Playback on the owner’s client confirmed 9 October; concurrent 4K capacity has not been tested.</p><div class="measurements">'+stat('Server readiness',readiness,'Storage, secure access and service health')+stat('Automatic indexing',idx?.state==='healthy'?'Checking every minute':idx?.state||'Not observed',idx?'Last check '+clock(idx.checked_at)+' · '+count(idx.pending_libraries)+' pending libraries':'Health collection unavailable')+stat('Metadata backup',b?.success&&b?.restore_verified?'Restore verified':'Not verified','Last backup '+clock(b?.created_at))+stat('Media quota',h?.media_quota_tib?count(h.media_quota_tib)+' TiB':'Not observed','Arrakis · operating cap '+(h?.live_media_cap_tib?count(h.live_media_cap_tib)+' TiB':'not observed'))+'</div>'+(h?.issues?.length?'<div class="empty">'+h.issues.map(esc).join(' · ')+'</div>':'')+'<div class="toolbar">'+(link?'<a class="console-launch" href="'+esc(link)+'" target="_blank" rel="noopener noreferrer">Open Plex ↗</a>':'')+'<button data-service="plex">Plex access details ↗</button><button data-service="arrakis">Media storage ↗</button></div>'+table(['Library','Items','Type'],(h?.libraries||[]).map(l=>'<tr><td>'+esc(l.name)+'</td><td>'+count(l.items)+'</td><td>'+esc(l.type)+'</td></tr>'))+'<details class="prose"><summary>Add media · automatic scanning and artwork</summary><p>Connect through your existing WG1 management tunnel. In Finder, use Connect to Server: <code>smb://192.168.80.11/PLEX_UPLOAD</code>. Username: <strong>plex_upload</strong>. Retrieve its existing password from PLEX-01’s access notes in Forge.</p><p>Movies: <code>Movies/Title (Year)/Title (Year).mp4</code>. TV: <code>TV/Show/Season 01/Show - S01E01.mkv</code>. Indexing checks every minute and scans once files settle, typically within 1–2 minutes. Movie posters come from the matched provider, rather than bundled local images.</p><p>Movies already play on the owner’s client. Direct Play compatibility remains important: video transcoding '+(h?.video_transcoding_disabled===true?'is disabled':h?.video_transcoding_disabled===false?'is enabled':'has not been observed')+'. Viewers use their own invited Plex accounts.</p></details><details class="prose"><summary>Security, backup and storage checks</summary>'+table(['Check','Observation'],[['Trusted HTTPS',check(h?.trusted_tls)],['Remote access registration',check(h?.remote_access_verified)],['Read-only media mount',check(h?.media_mount_verified)],['Metadata space free',h?.metadata_free_percent==null?'Not observed':h.metadata_free_percent+'%'],['Latest index scan',clock(idx?.last_scan_at)],['Encryption at rest','Arrakis media dataset is unencrypted; SMB transport is encrypted'],['Backup scope','Plex metadata only; this is not a backup of your movie files']].map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>'))+'</details><div class="sectionhead"><h2>Media workloads</h2></div>'+table(['Function','Machine','Power'],jobs.map(([role,name])=>{const g=machines().find(m=>m.name===name);return '<tr><td>'+esc(role)+'</td><td>'+esc(name)+'</td><td>'+esc(g?.status||'Not observed')+'</td></tr>'}))+'<p class="count">Requests flow through Seerr, Radarr/Sonarr and SABnzbd. Current download privacy, storage and import checks appear above.</p></section>';
}

function plexDeliveryDetails(kind){
 const h=state.cache.mediaPipeline||{},fresh=!state.failures.has('mediaPipeline')&&freshness(h,300).kind==='good',d=h.downloader||{},q=d.queue||{},v=h.delivery||{};
 const size=mb=>mb!=null&&Number.isFinite(Number(mb))?(Number(mb)>=1024?(Number(mb)/1024).toFixed(2)+' GiB':Number(mb).toFixed(0)+' MiB'):'Not reported';
 const date=t=>t&&Number.isFinite(Number(t))?clock(Number(t)):clock(t);
 const updated='<div class="plex-detail-toolbar"><span class="count">Checked '+clock(h.observed_at)+' · collector runs every '+esc(h.interval_seconds||120)+' seconds</span><button data-plex-detail-refresh="'+kind+'">Refresh details</button></div>';
 const stale=!fresh?'<p class="notice">These observations are stale or unavailable. They do not confirm the current queue or library state.</p>':'';
 if(kind==='queue'){
  const items=q.items||[],total=q.total_jobs??q.noofslots;
  if(!d.api_ok)return updated+stale+empty('The downloader queue is unavailable.');
  const rows=items.map(x=>{const progress=x.progress_percent==null?null:Number(x.progress_percent),pct=Number.isFinite(progress)?Math.max(0,Math.min(100,progress)):null;return '<tr><td><strong>'+esc(x.title)+'</strong><p class="count">'+esc(x.category||'Uncategorized')+'</p></td><td>'+esc(x.status)+(q.paused?'<p class="count">Queue paused</p>':'')+'</td><td>'+(pct==null?'Not reported':pct.toFixed(1)+'%<div class="plex-track"><i style="width:'+pct+'%"></i></div>')+'</td><td>'+size(x.remaining_mb)+' / '+size(x.size_mb)+'</td><td>'+esc(x.time_left||'Not reported')+'</td></tr>'});
  return updated+stale+'<p class="count">'+items.length+' of '+count(total)+' queued items'+(q.paused?' · Queue paused':'')+'</p>'+(rows.length?table(['Title','Status','Progress','Remaining / total','Time left'],rows):empty(total>0?'Queue totals are available, but item details have not been collected yet.':'The download queue is empty.'));
 }
 const items=v.items||v.verified_items||[];
 const indexLabels={superseded:'Replaced by a newer file indexed in Plex',replacement_imported:'Replacement imported; awaiting indexing',recovery_in_progress:'Replacement in progress',excluded:'Samples excluded by Plex',removed_by_policy:'Removed by safety policy',missing_media:'Media file missing',historical_only:'Historical import; no current application record',indexed:'Indexed',partially_indexed:'Partially indexed',previously_indexed:'Previously indexed; absent from current listing',awaiting_indexing:'Awaiting indexing',not_observed:'Not found in partial listing',unavailable:'Check unavailable'};
 return updated+stale+'<p>'+esc(v.method||'Delivery verification is waiting for its first observation.')+'</p><p class="count">'+count(v.checked_recent_plex_items||0)+' Plex items checked · '+count(v.total_jobs??items.length)+' retained jobs · showing '+items.length+' entries, unresolved items first. '+esc(v.reason||'')+'</p><p class="count">'+count(v.sample_files_excluded||0)+' samples excluded · '+count(v.policy_removed_files||0)+' files removed by safety policy · '+count(v.historical_only_jobs||0)+' historical-only records</p>'+(v.verification_available===false?empty('Current verification is unavailable. Retained observations below are historical evidence.'):'')+((v.holds||[]).length?'<details class="plex-disclosure"><summary>Media manifest checks requiring review</summary>'+table(['Job reference','Reason'],v.holds.map(x=>'<tr><td>'+esc(x.job_key)+'</td><td>'+esc(x.reason)+'</td></tr>'))+'</details>':'')+(items.length?table(['Title / source','Imported','Plex indexing','Staging cleanup','Download evidence'],items.map(x=>'<tr><td><strong>'+esc(x.title)+'</strong><p class="count">'+esc(x.application)+'</p><details><summary>File name</summary><span class="plex-import-filename">'+esc(x.filename)+'</span></details></td><td>'+date(x.imported_at)+'</td><td>'+esc(indexLabels[x.index_state]||'Historical match')+'<p class="count">'+count(x.files_indexed||0)+' / '+count(x.files_total||1)+' main files currently indexed</p>'+(x.recovery_status?'<p class="count">Replacement: '+esc(x.recovery_status)+'</p>':'')+((x.files_excluded||x.files_removed_by_policy)?'<p class="count">'+count(x.files_excluded||0)+' samples excluded · '+count(x.files_removed_by_policy||0)+' policy removals</p>':'')+((x.evidence_reasons||[]).length?'<p class="count">'+x.evidence_reasons.map(esc).join(' · ')+'</p>':'')+(x.last_indexed_at?'<p class="count">Last observed '+date(x.last_indexed_at)+'</p>':'')+'</td><td>'+esc(x.cleanup_state==='removed'?'Removed — verified receipt':x.cleanup_state==='pending'?'Awaiting verified cleanup':'Not tracked by source cleanup')+(x.cleanup_at?'<p class="count">'+date(x.cleanup_at)+'</p>':'')+'</td><td>'+esc(x.download_completed_verified?'Completed job evidenced':'Not in retained download history')+'</td></tr>')):empty('No imports are recorded in the retention window. This does not mean your Plex library is empty.'));

}
async function openPlexDelivery(kind,refresh=false){
 if(!['queue','imports'].includes(kind)||!state.signedIn)return;
 const panel=document.querySelector('[data-plex-panel="'+kind+'"]');if(!panel)return;
 panel.open=true;
 if(!refresh)panel.scrollIntoView({behavior:'smooth',block:'nearest'});
 const epoch=state.authEpoch,button=panel.querySelector('[data-plex-detail-refresh]');if(button)button.disabled=true;
 try{const data=await request('media/pipeline');if(!state.signedIn||state.authEpoch!==epoch)return;state.cache.mediaPipeline=data;state.failures.delete('mediaPipeline')}
 catch(error){if(!state.signedIn||state.authEpoch!==epoch)return;if(error instanceof SessionExpired){state.signedIn=false;state.authEpoch++;state.cache={};render();showLogin();return}state.failures.add('mediaPipeline')}
 const content=panel.querySelector('[data-plex-content]');if(content&&panel.isConnected)content.innerHTML=plexDeliveryDetails(kind);
}
let stagingActionPending=false,stagingJobPage=0;
function stagingHealth(pipeline){
 const plain=v=>String(v??'Unknown').replace(/[_-]+/g,' ').replace(/^./,c=>c.toUpperCase());
 const sup=pipeline.automation?.staging_supervisor||{}, inv=sup.inventory||{}, store=sup.storage||{}, d=pipeline.downloader||{}, q=d.queue||{}, a=pipeline.automation||{}, imp=a['media-import']||{}, rec=a['media-reclaim']||{}, safety=a['plex-library-safety']||{};
 const now=Date.now()/1000, fresh=now-(sup.observed_at||0)<300&&now>=(sup.observed_at||0), pipeFresh=now-(pipeline.observed_at||0)<300, invFresh=fresh&&inv.state==='healthy'&&now-(inv.observed_at||0)<900;
 const privacyOK=pipeFresh&&d.vpn?.permitted&&!d.vpn?.stale, scanOK=!(pipeline.checks||[]).some(c=>c.name==='Library safety scanning'&&c.status!=='healthy'), appsOK=['radarr','sonarr'].every(n=>a.apps?.[n]?.available&&!a.apps?.[n]?.blocked);
 const label=fresh?(sup.state==='healthy'?'Automation active':'Needs attention'):'Health unavailable';
 const workers=sup.workers||{}, held=Object.entries(workers).flatMap(([worker,w])=>(w.held||[]).map(h=>({...h,worker})));
 const n=(value)=>value==null?'Unknown':count(value), stages=[
 ['download','Downloading',pipeFresh&&d.api_ok?(!privacyOK?'Privacy hold':q.paused?'Paused':plain(q.status||'Idle')):'Unknown',n(q.total_jobs)+' queued',pipeFresh&&d.api_ok&&!q.paused&&privacyOK],
 ['unpack','Unpacking',pipeFresh&&d.api_ok?(q.postprocessing_paused===true?'Paused':n(q.postprocessing_total)+' jobs'):'Unknown',n(q.postprocessing_total)+' waiting or active jobs',pipeFresh&&d.api_ok&&q.postprocessing_paused!==true],
 ['checks','Security checks',fresh?(scanOK?plain(workers.import?.state||'Unknown'):'Needs review'):'Unknown',invFresh?n(inv.job_count-inv.imported_pending_jobs)+' Media jobs awaiting inspection / import':'Inventory unavailable',fresh&&scanOK&&!['blocked','limited','attention'].includes(workers.import?.state)],
 ['import','Library import',pipeFresh?count(imp.copied||0)+' Media imports':'Unknown','Completed in the latest importer batch',pipeFresh&&appsOK&&imp.state!=='failed'],
 ['cleanup','Staging cleanup',fresh?plain(workers.cleanup?.state||'Unknown'):'Unknown',invFresh?n(inv.imported_pending_jobs)+' imported jobs awaiting safe staging cleanup':'Inventory unavailable',fresh&&!['blocked','limited','attention'].includes(workers.cleanup?.state)]
 ];
 const workerFacts=(key)=>{const w=workers[key]||{};return '<p>'+esc(w.reason||'No current worker observation.')+'</p>'+factsHTML([['Worker',plain(w.worker_state||'Unknown')],['Last observation',clock(w.last_observation)],['Schedule',w.timer_active?'Active':'Disabled or unavailable'],['Automatic attempts this hour',n(w.attempts_last_hour)+' / 3']])};
 const blocks=held.length?table(['Worker','Job','Why it is held'],held.map(h=>{const job=(inv.jobs||[]).find(j=>j.job_key===h.job_key);return '<tr><td>'+esc(plain(h.worker))+'</td><td>'+esc(job?.name||h.job_key||'Worker')+'</td><td>'+esc(h.reason)+'</td></tr>'})):empty(invFresh?'No held jobs were reported in the latest worker batches. This does not certify the entire backlog.':'Current blocking-job inventory is unavailable.');
 const allJobs=inv.jobs||[],pages=Math.max(1,Math.ceil(allJobs.length/100));stagingJobPage=Math.min(stagingJobPage,pages-1);const jobs=allJobs.slice(stagingJobPage*100,(stagingJobPage+1)*100), jobRows=table(['Job','Next step'],jobs.map(j=>'<tr><td>'+esc(j.name)+'</td><td>'+esc(j.status)+'</td></tr>'));
 const action=pipeline.staging_action, events=[...(sup.events||[])];if(action)events.unshift({at:action.requested_at,worker:'Operator',event:'request',detail:plain(action.action)+' request '+plain(action.state)+'; see worker results for completion.'});
 const eventRows=table(['Time','Worker','Activity'],events.sort((a,b)=>(b.at||0)-(a.at||0)).slice(0,100).map(e=>'<tr><td>'+clock(e.at)+'</td><td>'+esc(e.worker==='media-import'?'Import':e.worker==='media-reclaim'?'Cleanup':plain(e.worker))+'</td><td>'+esc(e.event==='batch'?((e.copied?count(e.copied)+' imported · ':'')+(e.removed_bytes?bytes(e.removed_bytes)+' removed · ':'')+(e.held?count(e.held)+' held · ':'')+(e.checkpointed?'Progress saved for the next batch':plain(e.state))):e.detail||plain(e.event))+'</td></tr>'));
 const total=store.total_bytes,free=store.free_bytes,used=store.used_bytes,pct=total?Math.min(100,Math.max(0,100*(total-free)/total)):0;
 const volumes=pipeline.plex?.storage_volumes||[];
 const storage='<div class="staging-storage"><div><div class="plex-heading"><h3>Forge download staging</h3><strong>'+(fresh?bytes(free):'Unknown')+' free</strong></div><div class="plex-track"><i style="width:'+pct+'%"></i></div>'+table(['Staging usage','Space'],[['Capacity',fresh?bytes(total):'Unknown'],['Filesystem reserve',fresh?bytes(store.reserved_bytes):'Unknown'],['Incomplete downloads',invFresh?bytes(inv.incomplete_bytes):'Unknown'],['Completed download folder',invFresh?bytes(inv.complete_bytes):'Unknown'],['Other allocated staging data',invFresh&&used!=null?bytes(Math.max(0,used-inv.complete_bytes-inv.incomplete_bytes)):'Unknown']].map(r=>'<tr><td>'+esc(r[0])+'</td><td>'+esc(r[1])+'</td></tr>'))+'<p class="count">Directory totals are allocated space, sampled every five minutes. Active unpacking can change them. Pause below 150 GiB; resume guard-owned pauses above 250 GiB.</p></div><div><h3>Plex library storage</h3>'+(volumes.length?table(['Library volume','Free','Capacity'],volumes.map(v=>'<tr><td>'+esc(v.name||v.mountpoint||v.id||'Library')+'</td><td>'+ (pipeFresh?bytes(v.free_bytes):'Unknown')+'</td><td>'+(pipeFresh?bytes(v.total_bytes):'Unknown')+'</td></tr>')):empty('Library capacity is unavailable.'))+'<p>Library capacity is separate from Forge staging.</p><p class="count">'+(invFresh?bytes(inv.imported_pending_bytes_estimate)+' of imported Media file data is awaiting cleanup verification. This is an estimate, not guaranteed reclaimable space.':'Waiting for the import inventory.')+'</p></div></div>';
 const panels={
 download:'<p>'+esc(d.vpn?.reason||'Privacy verification unavailable.')+'</p><p>'+(q.paused?'Downloads are paused. Manual pauses and privacy/capacity protections are preserved.':'Downloader scheduling continues independently of this page.')+'</p><button data-plex-detail="queue">Open download queue ↗</button>',
 unpack:'<p>'+esc(q.postprocessing_paused===true?'Post-processing is paused. Manual pauses are preserved. ':q.postprocessing_paused===false?'Post-processing is enabled. ':'Pause state is unverified. ')+n(q.postprocessing_total)+' jobs in SAB post-processing, including queued work. '+esc(d.capacity_guard?.reason||'Capacity guard observation unavailable.')+'</p>'+table(['Job','Processing state'],(q.processing_items||[]).map(j=>'<tr><td>'+esc(j.title)+'</td><td>'+esc(j.status)+'</td></tr>'))+'<p class="count">Shows up to 100 recent history entries. A queued item is not proof of a stalled worker.</p>',
 checks:workerFacts('import')+'<p>Imports require security checks. Large-file library checks and current issues remain visible below.</p>'+factsHTML([['Library scanner',plain(safety.state||'Unknown')],['Files scanned in latest batch',n(safety.scanned_files)],['Large files pending in latest batch',n(safety.pending_large_files)]])+blocks,
 import:'<p>Radarr and Sonarr import catalogued content. The Media importer handles non-catalogued jobs separately. Plex indexing is verified by the existing delivery checks.</p>'+table(['Application','Queue','Blocked'],Object.entries(a.apps||{}).filter(([k])=>k!=='prowlarr').map(([k,v])=>'<tr><td>'+esc(plain(k))+'</td><td>'+n(v.queued)+'</td><td>'+n(v.blocked)+'</td></tr>'))+'<button data-plex-detail="imports">Open verified Plex imports ↗</button>',
 cleanup:workerFacts('cleanup')+'<p>Only matching, security-checked library copies qualify for source removal. Active jobs and changed files are retained.</p>'+factsHTML([['Latest confirmed removal',rec.mode==='apply'?bytes(rec.bytes||0):'No current apply receipt'],['Cumulative removal recorded',bytes(rec.total_reclaimed_bytes)],['Library copies', 'Retained during verified source cleanup']])+blocks
 };
 return '<section class="plex-block staging-health" id="staging-health"><div class="plex-heading"><div><h2>Staging &amp; import health</h2><span class="count">Checked '+clock(sup.observed_at)+' · Works independently of Phoenix</span></div>'+status(label,fresh&&sup.state==='healthy'?'good':'warn')+'</div><div class="staging-flow">'+stages.map(([key,name,value,note,ok],i)=>'<button data-staging-open="'+key+'" class="staging-step"><span class="plex-label">'+(i+1)+' · '+name+'</span><strong>'+esc(value)+'</strong><span>'+esc(note)+'</span><i class="plex-state-dot '+(ok?'ok':'attention')+'"></i></button>').join('')+'</div>'+storage+'<p class="count">'+esc(sup.progress?.detail||'Progress observation unavailable.')+' Last observed progress: '+clock(sup.progress?.last_progress_at)+'.</p><div class="staging-toolbar"><button data-staging-action="verify">Recheck delivery now</button><button data-staging-action="cleanup">Run safe cleanup</button><button data-staging-action="recover">Retry failed worker</button><button data-staging-open="jobs">View blocking jobs &amp; backlog</button><button data-staging-refresh>Refresh health</button></div><p class="count" data-staging-feedback role="status">Recovery is limited to three attempts per worker per hour, with ten minutes between attempts. Active workers and disabled schedules are preserved.</p>'+Object.entries(panels).map(([key,body])=>'<details class="plex-disclosure" data-staging-panel="'+key+'"><summary>'+stages.find(s=>s[0]===key)[1]+' details</summary><div class="staging-detail">'+body+'</div></details>').join('')+'<details class="plex-disclosure" data-staging-panel="jobs"><summary>Blocking jobs &amp; backlog</summary>'+blocks+'<h3>Completed Media jobs still in staging</h3><p class="count">Showing '+jobs.length+' of '+n(inv.job_count)+' jobs · Page '+(stagingJobPage+1)+' of '+pages+'. Inventory checked '+clock(inv.observed_at)+'.</p><div class="staging-toolbar"><button data-staging-page="'+Math.max(0,stagingJobPage-1)+'" '+(stagingJobPage===0?'disabled':'')+'>Previous 100</button><button data-staging-page="'+(stagingJobPage+1)+'" '+(stagingJobPage>=pages-1?'disabled':'')+'>Next 100</button></div><div class="staging-detail">'+(jobs.length?jobRows:empty('No jobs in the current inventory.'))+'</div></details><details class="plex-disclosure" data-staging-panel="activity"><summary>Recovery &amp; cleanup activity</summary><p class="count">Latest 100 observations and batch results. Removed bytes include policy-based archive/failed-file cleanup for importer rows and verified source copies for cleanup rows.</p><div class="staging-detail">'+eventRows+'</div></details></section>';
}
async function stagingAction(button){
 if(!state.signedIn||stagingActionPending)return;
 stagingActionPending=true;button.disabled=true;const feedback=document.querySelector('[data-staging-feedback]');
 try{const result=await request('media/staging-action',{method:'POST',headers:{'Content-Type':'application/json','X-Phoenix-Operation':'1'},body:JSON.stringify({action:button.dataset.stagingAction})});if(feedback)feedback.textContent=result.message}
 catch(e){if(e instanceof SessionExpired){state.signedIn=false;state.authEpoch++;state.cache={};render();showLogin();return}if(feedback)feedback.textContent=e.message||'Action failed; review worker health.'}
 finally{stagingActionPending=false;if(button.isConnected)button.disabled=false}
}
function paintStaging(data){
 const root=document.querySelector('#staging-health');if(!root||!state.signedIn)return;
 const open=[...root.querySelectorAll('details[open]')].map(d=>d.dataset.stagingPanel);
 root.outerHTML=stagingHealth(data);for(const key of open){const p=document.querySelector('[data-staging-panel="'+key+'"]');if(p)p.open=true}
}
async function refreshStaging(){
 const root=document.querySelector('#staging-health');if(!root)return;
 const open=[...root.querySelectorAll('details[open]')].map(d=>d.dataset.stagingPanel),epoch=state.authEpoch;
 try{const data=await request('media/pipeline');if(!state.signedIn||epoch!==state.authEpoch)return;state.cache.mediaPipeline=data;paintStaging(data)}
 catch(e){const f=root.querySelector('[data-staging-feedback]');if(f)f.textContent=e.message||'Health refresh unavailable.'}
}

let encryptedCleanupPending=false;
async function startEncryptedCleanup(button){
 if(!state.signedIn||encryptedCleanupPending)return;
 const feedback=document.querySelector('[data-plex-cleanup-feedback]');
 encryptedCleanupPending=true;button.disabled=true;button.textContent='Starting…';
 if(feedback)feedback.textContent='Requesting cleanup on MEDIA-DOWNLOAD-01…';
 try{
  const result=await request('media/encrypted-cleanup',{method:'POST',headers:{'Content-Type':'application/json','X-Phoenix-Operation':'1'},body:'{}'});
  if(feedback)feedback.textContent=result.message||'Cleanup started. Awaiting the next health check.';
 }catch(error){
  if(error instanceof SessionExpired){state.signedIn=false;state.authEpoch++;state.cache={};render();showLogin();return}
  if(feedback)feedback.textContent=error?.message||'Could not start cleanup. Check the downloader service, then retry.';
 }finally{encryptedCleanupPending=false;if(button.isConnected){button.disabled=false;button.textContent='Run cleanup now'}}
}
document.addEventListener('click',e=>{
 const page=e.target.closest('[data-staging-page]');if(page){stagingJobPage=Math.max(0,Number(page.dataset.stagingPage)||0);paintStaging(state.cache.mediaPipeline||{});return}
 const action=e.target.closest('[data-staging-action]');if(action){stagingAction(action);return}
 if(e.target.closest('[data-staging-refresh]')){refreshStaging();return}
 const open=e.target.closest('[data-staging-open]');if(open){const panel=document.querySelector('[data-staging-panel="'+open.dataset.stagingOpen+'"]');if(panel){panel.open=true;panel.scrollIntoView({behavior:'smooth',block:'nearest'})}}
});

document.addEventListener('click',e=>{const button=e.target.closest('[data-plex-cleanup]');if(button)startEncryptedCleanup(button)});
document.addEventListener('click',e=>{const open=e.target.closest('[data-plex-detail]'),refresh=e.target.closest('[data-plex-detail-refresh]');if(open)openPlexDelivery(open.dataset.plexDetail);if(refresh)openPlexDelivery(refresh.dataset.plexDetailRefresh,true)});

function mediaView(){
 if(!['all','enterprise'].includes(state.scope))return empty('Select Enterprise or All environments to view Plex.');
 const p=state.cache.plex||{},pipeline=state.cache.mediaPipeline||{},health=state.cache.plexHealth||{};
 const live=!state.failures.has('plex')&&freshness(p,120).kind==='good',watching=live&&p.sessions_available;
 const deliveryLive=!state.failures.has('mediaPipeline')&&freshness(pipeline,300).kind==='good';
 const healthLive=!state.failures.has('plexHealth')&&freshness(health).kind==='good';
 const sessions=p.sessions||[],hosts=p.hosts||[],d=pipeline.downloader||{},q=d.queue||{},vpn=d.vpn||{},storage=d.storage||{};
 const rate=v=>v==null||!Number.isFinite(Number(v))?'—':Number(v)>=1e9?(v/1e9).toFixed(2)+' Gbps':(v/1e6).toFixed(2)+' Mbps';
 const plain=v=>String(v||'Unknown').replace(/_/g,' ').replace(/^./,c=>c.toUpperCase());
 const mode=v=>({directplay:'Direct play',remux:'Direct stream',transcode:'Transcode'}[v]||'Not reported');
 const metric=(name,value,detail)=>'<button class="plex-summary-item indicator-button" '+(name==='Download queue'?'data-plex-detail="queue"':'data-source="'+(name==='Download storage'?'mediaPipeline':'plex')+'" data-focus="'+esc(name)+'"')+'><span>'+esc(name)+'</span><strong>'+esc(value)+'</strong><small>'+esc(detail)+'</small></button>';
 const link=(url,label)=>safeURL(url)?'<a class="console-launch" href="'+esc(safeURL(url))+'" target="_blank" rel="noopener noreferrer">'+esc(label)+' ↗</a>':'';
 const actions='<div class="plex-actions">'+link(health.web_url,'Open Plex')+link('https://media-ops-01.daemon.home.arpa/requests/','Seerr')+link('https://media-ops-01.daemon.home.arpa/prowlarr/','Prowlarr')+link('https://media-download-01.daemon.home.arpa:8443/','Downloader')+link(p.grafana_url,'Grafana')+'<button data-page="livetv">Live TV →</button></div>';
 const summary='<section class="plex-summary" aria-label="Plex status">'+metric('Active sessions',watching?(p.sessions_total_reported??sessions.length):'Unknown',watching?'Updated '+clock(p.observed_at):'Playback data unavailable')+metric('Stream bandwidth',watching?rate(p.estimated_playback_bandwidth_bps):'Unknown','Plex estimate')+metric('Download queue',deliveryLive&&d.api_ok?count(q.total_jobs??q.noofslots??0):'Unknown',deliveryLive&&d.api_ok?(q.paused?'Paused':plain(q.status)):'Queue data unavailable')+metric('Download storage',deliveryLive&&storage.free_bytes!=null?bytes(storage.free_bytes)+' free':'Unknown','Staging space')+'</section>';
 const rows=sessions.map(s=>{const progress=s.duration_ms>0?Math.max(0,Math.min(100,s.view_offset_ms/s.duration_ms*100)):null;const minutes=v=>Math.floor((v||0)/60000);return '<article class="plex-session"><div class="plex-session-head"><div><span class="plex-label">'+esc(s.user||'Unknown viewer')+'</span><h3>'+esc(s.title||'Untitled media')+'</h3></div>'+status(plain(s.state),s.state==='playing'?'good':'')+'</div><p class="plex-player">'+esc([...new Set([s.player,s.platform].filter(Boolean))].join(' · ')||'Player not reported')+'</p><div class="plex-session-progress"><div class="plex-track"><i style="width:'+(progress??0)+'%"></i></div><span>'+(progress==null?'Live or duration unavailable':minutes(s.view_offset_ms)+' / '+minutes(s.duration_ms)+' min')+'</span></div><dl class="plex-session-facts"><div><dt>Client IP</dt><dd>'+esc(s.ip||'Not reported')+'</dd></div><div><dt>Plex connection</dt><dd>'+esc(plain(s.scope))+(s.relayed?' · Relay':'')+'</dd></div><div><dt>Playback</dt><dd>'+esc(mode(s.decision))+'</dd></div><div><dt>Bandwidth</dt><dd>'+rate(s.bandwidth_bps)+'</dd></div><div><dt>Encryption</dt><dd>'+esc(s.encrypted===true?'Encrypted':s.encrypted===false?'Not encrypted':'Not reported')+'</dd></div></dl></article>'}).join('');
 const playback='<section class="plex-block"><div class="plex-heading"><h2>Now playing</h2>'+status(watching?'Connected':'Unavailable',watching?'good':'warn')+'</div>'+(watching?(rows?'<div class="plex-session-grid">'+rows+'</div>':empty('No active playback.')):empty('Plex session data is unavailable.'))+'<details class="plex-explainer"><summary>About playback data</summary><p>Refreshed every '+esc(p.poll_interval_seconds||30)+' seconds. Bandwidth is Plex’s stream estimate. VPNs and relays can hide the original client IP.</p></details></section>';
 const stages=[['Downloader',deliveryLive&&d.api_ok?(q.paused?'Paused':plain(q.status)): 'Unavailable',deliveryLive&&d.api_ok?count(q.total_jobs??q.noofslots??0)+' queued · '+esc(q.speed||'0')+' KB/s':'Queue not available',deliveryLive&&d.api_ok],['Download VPN',deliveryLive?(vpn.permitted&&!vpn.stale?'Protected':'Blocked'):'Unknown',deliveryLive?(vpn.permitted&&!vpn.stale?'Proton verified':'Download access restricted'):'No current check',deliveryLive&&vpn.permitted&&!vpn.stale],['Indexed in Plex',deliveryLive&&pipeline.delivery?.verification_available?count(pipeline.delivery?.import_to_plex_matches||0)+' indexed':'Unknown','Click for import, indexing and cleanup evidence',deliveryLive&&pipeline.delivery?.state==='healthy'],['Library scan',healthLive?plain(health.automatic_indexing?.state):'Unknown',healthLive?'Checked '+clock(health.automatic_indexing?.checked_at):'No current check',healthLive&&health.automatic_indexing?.state==='healthy']];
 const cleanupCheck=(pipeline.checks||[]).find(c=>c.name==='Encrypted archive cleanup');
 const cleanupStatus=deliveryLive&&cleanupCheck?.status==='healthy'?'Ready':deliveryLive&&cleanupCheck?plain(cleanupCheck.status):'Unverified';
 const orphanCleanup=pipeline.orphan_cleanup?.plex||{};
 const orphanFresh=deliveryLive&&Date.now()/1000-Number(pipeline.orphan_cleanup?.finished_at||0)<3900;
 const orphanDetail=orphanFresh?(String(orphanCleanup.removed_files||0)+' files removed · '+String(orphanCleanup.candidates||0)+' candidates · '+(Number(orphanCleanup.removed_bytes||0)/1073741824).toFixed(2)+' GiB unlinked · '+(Number(orphanCleanup.freed_bytes||0)/1073741824).toFixed(2)+' GiB free-space gain · '+String(orphanCleanup.reason||pipeline.orphan_cleanup?.reason||'')):'Plex cleanup evidence unavailable or stale';
 const cleanupControls='<div class="plex-cleanup"><div><strong>Archive &amp; Plex orphan cleanup</strong><span class="count">'+esc(cleanupStatus)+' · '+esc(cleanupCheck?.detail||'Waiting for a current cleanup check.')+'</span><span class="count">'+esc(orphanDetail)+'</span><span class="count">48-hour file age · 24-hour confirmation · completed scan required</span><span class="count" data-plex-cleanup-feedback role="status"></span></div><button type="button" data-plex-cleanup>Run cleanup now</button></div>';
 const downloads='<section class="plex-block"><div class="plex-heading"><h2>Downloads &amp; library</h2><span class="count">Checked '+clock(pipeline.observed_at)+'</span></div><div class="plex-stages">'+stages.map(([name,value,note,ok],i)=>{const kind=i===0?'queue':i===2?'imports':null;return '<'+(kind?'button type="button" data-plex-detail="'+kind+'"':'button type="button" data-source="'+(i===1?'mediaPipeline':'plexHealth')+'" data-focus="'+esc(name)+'"')+' class="plex-stage-item"><span class="plex-label">'+name+'</span><strong>'+esc(value)+(kind?' <span aria-hidden="true">↗</span>':'')+'</strong><span class="plex-stage-note">'+note+'</span><i class="plex-state-dot '+(ok?'ok':'attention')+'" aria-label="'+(ok?'Reporting':'Needs review')+'"></i></'+'button'+'>'}).join('')+'</div>'+cleanupControls+((pipeline.checks||[]).some(c=>c.status!=='healthy')?'<div class="plex-attention">'+(pipeline.checks||[]).filter(c=>c.status!=='healthy').map(c=>'<p><button class="linkbutton" data-source="mediaPipeline" data-focus="'+esc(c.name)+'">'+esc(c.name)+' ↗</button> · '+esc(c.detail)+'</p>').join('')+'</div>':'')+['queue','imports'].map(kind=>'<details class="plex-disclosure plex-delivery-panel" data-plex-panel="'+kind+'"><summary>'+(kind==='queue'?'Download queue':'Import, indexing &amp; cleanup evidence')+'</summary><div data-plex-content="'+kind+'">'+plexDeliveryDetails(kind)+'</div></details>').join('')+'<details class="plex-disclosure"><summary>Automation checks</summary>'+table(['Check','Status','Details'],(pipeline.checks||[]).map(c=>'<tr><td><button class="linkbutton" data-source="mediaPipeline" data-focus="'+esc(c.name)+'">'+esc(c.name)+'</button></td><td>'+status(deliveryLive?plain(c.status):'Stale',deliveryLive&&c.status==='healthy'?'good':'warn')+'</td><td>'+esc(c.detail)+'</td></tr>'))+'<p class="count">Delivery evidence covers retained imports and bounded library checks; it does not confirm playback.</p></details></section>';
 const machinesView=hosts.map(h=>{const ok=live&&h.available;const memory=ok&&h.memory_total_bytes?100*(1-h.memory_available_bytes/h.memory_total_bytes):null;const cpu=ok?h.cpu_busy_percent:null;return '<article class="plex-machine"><div class="plex-heading"><div><h3>'+esc(h.host)+'</h3><span class="count">'+esc(h.address)+'</span></div>'+status(ok?'Online':'Unverified',ok?'good':'warn')+'</div><div class="plex-resources">'+[['CPU',cpu],['Memory',memory]].map(([n,v])=>'<div><span>'+n+' <strong>'+(v==null?'—':v.toFixed(1)+'%')+'</strong></span><div class="plex-track"><i style="width:'+(v==null?0:Math.max(0,Math.min(100,v)))+'%"></i></div></div>').join('')+'</div>'+table(['Interface','Receive','Send'],(h.network||[]).map(n=>'<tr><td>'+esc(n.interface)+'</td><td>'+rate(ok?n.rx_bps:null)+'</td><td>'+rate(ok?n.tx_bps:null)+'</td></tr>'))+'<details class="plex-disclosure"><summary>Storage &amp; services</summary>'+table(['Storage','Free','Total'],(h.filesystems||[]).map(f=>'<tr><td>'+esc(f.mountpoint)+'</td><td>'+bytes(f.free_bytes)+'</td><td>'+bytes(f.total_bytes)+'</td></tr>'))+table(['Service','Status'],Object.entries(h.services||{}).map(([n,v])=>'<tr><td>'+esc(n)+'</td><td>'+esc(plain(v))+'</td></tr>'))+'</details></article>'}).join('');
 const systems='<section class="plex-block"><div class="plex-heading"><h2>Servers &amp; network</h2><span class="count">Updated '+clock(p.observed_at)+'</span></div><div class="plex-machines">'+(machinesView||empty('Server data unavailable.'))+'</div><details class="plex-explainer"><summary>About network measurements</summary><p>Receive and send rates cover all traffic on each VM interface. A VPN interface may count the same traffic as its physical interface. These are not ISP speed measurements.</p></details></section>';
 const libraries='<details class="plex-block plex-bottom"><summary>Libraries &amp; recovery</summary>'+table(['Library','Type','Items'],(health.libraries||[]).map(l=>'<tr><td>'+esc(l.name)+'</td><td>'+esc(plain(l.type))+'</td><td>'+count(l.items)+'</td></tr>'))+table(['Check','Result'],[['HTTPS',healthLive?(health.trusted_tls?'Verified':'Not verified'):'Unknown'],['Metadata backup',health.backup?.success&&health.backup?.restore_verified?'Restore verified':'Not verified'],['Backup date',clock(health.backup?.created_at)],['Last library scan',clock(health.automatic_indexing?.last_scan_at)]].map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>'))+'<p class="count">Metadata backups do not include movie files. Library data updated '+clock(health.observed_at)+'.</p></details>';
 const history='<details class="plex-block plex-bottom"><summary>Recent viewing</summary><p class="count">Last 24 hours · sampled playback changes</p>'+table(['Time','Viewer','Title','Client IP','Event'],(p.recent_viewing||[]).slice(0,100).map(s=>'<tr><td>'+clock(s.observed_at)+'</td><td>'+esc(s.user)+'</td><td>'+esc(s.title)+'</td><td>'+esc(s.ip||'Not reported')+'</td><td>'+esc(plain(s.event))+'</td></tr>'))+'</details>';
 return '<div class="plex-workspace">'+actions+summary+playback+stagingHealth(pipeline)+downloads+systems+'<div class="plex-bottom-grid">'+libraries+history+'</div></div>';
}

function operationsViewWithoutUpdates(){
 const tabs={history:"Action history",recovery:"Baseline recovery",traffic:"Range traffic"};
 let content=activity(100);
 if(state.operationView==="recovery"){
  const r=state.cache.recovery,groups=(r?.groups||[]).filter(g=>state.scope==="all"||String(g.environment).toLowerCase()===state.scope);
  content='<p class="lead">Return a reviewed group to its sealed baseline. Changes made since that baseline are discarded; preserved systems are listed in the review.</p>'+table(["Environment","Baseline","Readiness","Targets","After reset","Review"],groups.map(g=>'<tr><td>'+esc(g.name)+'</td><td>'+esc(g.baseline||"Not recorded")+'</td><td>'+status(g.ready?"Ready":"Not ready",g.ready?"good":"warn")+'</td><td>'+count(g.targets?.length)+'</td><td>'+esc(g.default_after_reset)+'</td><td><button data-reset-review="'+esc(g.id)+'" '+(resetAllowed(g)?'':'disabled')+'>Review reset…</button></td></tr>'))+'<p class="count">Observed '+clock(r?.observed_at)+' · '+esc(freshness(r).label)+'. Enterprise targets allowed: '+(r?.safety?.enterprise_targets_allowed===false?"No":"Unverified")+'.</p>';
 }
 if(state.operationView==="traffic"){
  const t=state.cache.traffic;
  content=!["all","range"].includes(state.scope)?empty("The traffic simulator belongs to the Range environment."):'<div class="measurements">'+stat("Simulator",t?.available?(t.active?"Running":"Stopped"):"Unavailable",t?.hostname||"No host observation")+stat("Profile",t?.profile||"Unknown","Reported traffic profile")+stat("Requests/minute",t?.available?t.requests_last_minute??"—":"—","Observed request count")+stat("Collection",freshness(t).label,clock(t?.observed_at))+'</div><h2>Traffic capabilities</h2><p>'+esc((t?.traffic_types||[]).join(" · "))+'</p><h2>Recent protocol results</h2>'+table(["Time","Activity","Machine","Destination","Result"],(t?.protocol_events||[]).slice(-100).reverse().map(x=>'<tr><td>'+clock(x.timestamp)+'</td><td>'+esc(x.activity)+'</td><td>'+esc(x.machine)+'</td><td>'+esc(x.address)+':'+esc(x.port)+'</td><td>'+esc(x.result)+'</td></tr>'));
 }
 return title("CONTROL & ACCOUNTABILITY","Operations workspace","Actions, recovery readiness and controlled traffic retain their observed state.")+'<div class="toolbar">'+Object.entries(tabs).map(([id,label])=>'<button data-operation-view="'+id+'" aria-pressed="'+((state.operationView||"history")===id)+'">'+label+'</button>').join("")+'</div>'+content;
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-operation-view]");if(b){state.operationView=b.dataset.operationView;render();}});

const streams={cases:"Investigations",shodan:"Shodan",priorities:"Priorities",dns:"DNS",connections:"Connections",firewall:"Firewall",detections:"Detections",monit:"Cerberus · Monit"};
function cerberusMonit(){
 const host=state.cache.cerberus||{},m=host.monit||{},lines=String(m.summary||"").split(/\r?\n/),checks=[];
 for(const line of lines.slice(2)){const match=line.trim().match(/^(\S+)\s+(\S+)\s{2,}(.+)$/);if(match)checks.push({name:match[1],status:match[2],type:match[3].trim()})}
 const rank={FORGE_01:0,ARRAKIS:1,CALADAN:2,PHOENIX:3};
 const labels={FORGE_01:"Forge-01",ARRAKIS:"Arrakis",CALADAN:"Caladan",PHOENIX:"Phoenix",ARGUS_01:"ARGUS-01",LOG_01:"LOG-01",MON_01:"MON-01",ISSUING_CA:"Issuing CA",CERBERUS_MEMORY:"Cerberus · Memory",CERBERUS_SSH:"Cerberus · SSH",CERBERUS_WAZUH_AGENT:"Cerberus · Wazuh agent",CERBERUS_LOG_STORAGE:"Cerberus · Log storage"};
 const ordered=checks.filter(x=>x.name.toUpperCase()!=="WAN_PHYSICAL_LINK").sort((a,b)=>{const an=a.name.toUpperCase(),bn=b.name.toUpperCase(),ar=rank[an]??4,br=rank[bn]??4;return ar-br||(an<bn?-1:an>bn?1:0)});
 const category=n=>["FORGE_01","ARRAKIS","CALADAN"].includes(n)?"Core servers":n==="PHOENIX"?"Phoenix":"Enterprise systems";
 return '<p class="count">Cerberus · '+(host.available&&!host.stale&&m.available?"Current":"Unavailable or stale")+' · observed '+clock(host.observed_at)+' · '+esc(m.policy||"Alert-only policy; no automatic restarts")+'</p>'+(host.available&&!host.stale&&m.available?"":'<div class="empty">Monit data is unavailable or stale; this is not an all-clear.</div>')+'<section class="panel"><div class="sectionhead"><h2>Monit status</h2><span class="count">'+ordered.length+' checks · Core servers → Phoenix → Enterprise systems</span></div>'+table(["Group","System or check","Status","Check type"],ordered.map(x=>'<tr><td>'+esc(category(x.name.toUpperCase()))+'</td><td><strong>'+esc(labels[x.name.toUpperCase()]||x.name.replaceAll('_',' '))+'</strong></td><td>'+status(x.status,x.status==="OK"?"good":"warn")+'</td><td>'+esc(x.type)+'</td></tr>'))+'</section>';
}
Object.assign(state,{stream:"priorities",eventSearch:"",eventPage:0,eventGrouped:true});
function endpointZone(ip){if(!ip)return "unknown";for(const [prefix,zone] of [["192.168.80.","enterprise"],["192.168.60.","range"],["192.168.160.","sandbox"],["192.168.70.","dmz"]])if(String(ip).startsWith(prefix))return zone;return "unknown"}
function focusedSystemAddresses(){
 const norm=x=>String(x||'').toLowerCase().split('.')[0].replace(/^daemon-/,'').replace(/[^a-z0-9]/g,'');
 const key=norm(state.contextSystem),addresses=new Set();
 for(const g of machines())if(norm(g.name)===key)for(const ip of [...(g.addresses||[]),...(g.configured_addresses||[])])addresses.add(ip);
 for(const row of [...(state.cache.wazuh?.endpoint_coverage?.agents||[]),...(state.cache.wazuh?.network_coverage?.sources||[])])if(norm(row.name)===key&&row.address)addresses.add(row.address);
 return addresses;
}
function eventRecords(){
 const focusIPs=state.contextSystem?focusedSystemAddresses():null;
 const agg=state.cache.coverage?.coverage?.aggregations||{};
 const groups=state.stream==="firewall"?[agg.cerberus]:state.stream==="dns"?[agg.telemetry_samples?.buckets?.dns,agg.telemetry_samples?.buckets?.dns_responses]:[agg.telemetry_samples?.buckets?.[state.stream]];
 const seen=new Set(),rows=[];
 for(const group of groups)for(const hit of group?.recent?.hits?.hits||[]){
  const t=hit._source?.phoenix_telemetry;if(!t)continue;
  const id=String(hit._index||"")+":"+String(hit._id||t.event_time);if(seen.has(id))continue;seen.add(id);
  const matchesScope=state.scope==="all"||[endpointZone(t.source_ip),endpointZone(t.destination_ip)].includes(state.scope);
  const text=[t.summary,t.source_ip,t.destination_ip,t.dns_name,t.dns_answers,t.rule_name,t.action,t.outcome].join(" ").toLowerCase();
  if(matchesScope&&(!focusIPs||focusIPs.has(t.source_ip)||focusIPs.has(t.destination_ip))&&text.includes(state.eventSearch.toLowerCase()))rows.push({id,t});
 }
 return rows.sort((a,b)=>Date.parse(b.t.event_time)-Date.parse(a.t.event_time));
}
function eventTitle(t){return t.kind==="dns"?(t.dns_name||"DNS transaction"):t.rule_name||t.signature||[t.source_ip||"Unknown source",t.destination_ip||"Unknown destination"].join(" → ")}
function eventKey(t){return JSON.stringify([t.kind,t.source_ip,t.destination_ip,t.destination_port,t.dns_name,t.dns_answers,t.rule_name,t.signature,t.action,t.outcome])}
function shodanView(){
 const s=state.cache.shodan||{},r=state.shodanResult;
 const summary=r?.available?(r.found?'Shodan has observations for this address.':'No Shodan record was found. This does not establish that the address is unexposed.'):r?.error||'';
 return '<section class="shodan-view"><div class="sectionhead"><div><span class="eyebrow">PUBLIC EXPOSURE INTELLIGENCE</span><h2>My WAN on Shodan</h2></div>'+status(state.failures.has('shodan')?'Status unavailable':s.configured?'Key configured':'Setup required',s.configured?'good':'warn')+'</div><p class="lead">Check Shodan’s existing observations for your Cerberus WAN address. The address remains editable for an occasional public-IP check.</p><form id="shodan-form" class="toolbar"><input id="shodan-ip" aria-label="Public IP address" placeholder="Waiting for Cerberus WAN address" value="'+esc(state.shodanIP||'')+'" required maxlength="64"><button type="button" id="shodan-own-ip" '+(!s.public_ip?'disabled':'')+'>Use my WAN</button><button type="submit" '+(!s.configured||state.shodanBusy||!state.shodanIP?'disabled':'')+'>'+(state.shodanBusy?'Checking…':'Check Shodan')+'</button></form><p class="count">'+(s.public_ip?'WAN observed by Cerberus · '+esc(s.public_ip)+' · '+clock(s.public_ip_observed_at):'Current WAN address unavailable from Cerberus')+'</p>'+(!s.configured?'<p class="prose">Run <code>python3 /home/operator/daemon-ops/activate_shodan_from_daemon_ops.py</code> from your daemon-ops terminal. Enter the API key at its hidden prompt; do not put it in chat or VM notes.</p>':'')+'<p class="count">Existing Shodan observations · 24-hour result cache · maximum five new provider requests per minute · no active scan is launched</p>'+(r?'<section aria-live="polite"><h3>'+esc(r.ip||'Lookup result')+'</h3><p>'+esc(summary)+'</p>'+(r.available&&r.found?factsHTML([['Organization',r.organization],['ISP / ASN',[r.isp,r.asn].filter(Boolean).join(' / ')],['Hostnames',(r.hostnames||[]).join(', ')||'Not reported'],['Shodan last observation',r.last_update||'Not reported'],['Retrieved',clock(r.fetched_at)],['Result',r.cached?'Cached; next provider lookup after 24 hours':'Retrieved from Shodan']])+table(['Port / transport','Reported service','Observed','Reported CVEs'],(r.services||[]).map(x=>'<tr><td>'+esc(x.port)+' / '+esc(x.transport)+'</td><td>'+esc([x.product,x.version].filter(Boolean).join(' ')||'Unidentified service')+'<p class="count">'+esc(x.http_title)+'</p></td><td>'+esc(x.observed_at||'Not reported')+'</td><td>'+esc((x.vulnerabilities||[]).join(', ')||'None reported; not a vulnerability clearance')+'</td></tr>'))+'<details class="prose"><summary>All reported ports and host-level vulnerability identifiers</summary><p>Ports: '+esc((r.ports||[]).join(', ')||'None reported')+'</p><p>'+esc((r.vulnerabilities||[]).join(', ')||'No host-level CVEs reported')+'</p></details>':'')+'</section>':'')+'</section>';
}
document.addEventListener('input',e=>{if(e.target.id==='shodan-ip')state.shodanIP=e.target.value});
document.addEventListener('click',e=>{if(e.target.id==='shodan-own-ip'){state.shodanIP=state.cache.shodan?.public_ip||'';render()}});
document.addEventListener('submit',async e=>{if(e.target.id!=='shodan-form')return;e.preventDefault();if(state.shodanBusy)return;state.shodanBusy=true;state.shodanResult=null;render();try{state.shodanResult=await request('shodan/lookup',{method:'POST',headers:{'Content-Type':'application/json','X-Phoenix-Operation':'1'},body:JSON.stringify({ip:state.shodanIP||''})})}catch{state.shodanResult={available:false,error:'Lookup could not complete. Check the session, address and provider status.'}}finally{state.shodanBusy=false;render()}});

let caseModule=null,caseModuleLoading=false,caseModuleFailed=false;
function caseWorkspace(){
 if(!caseModule){
  if(!caseModuleLoading&&!caseModuleFailed){caseModuleLoading=true;import('./investigation.js?v=assurance-R69.10').then(m=>{caseModule=m;caseModuleLoading=false;if(state.page==='investigations'&&state.stream==='cases')render()}).catch(()=>{caseModuleLoading=false;caseModuleFailed=true;if(state.page==='investigations'&&state.stream==='cases')render()})}
  return empty(caseModuleFailed?'Unable to load investigations. Reload to retry.':'Loading investigation workspace…');
 }
 return caseModule.render(state.cache.cases,state.scope,()=>{const y=scrollY;render();scrollTo(0,y)});
}

function investigations(){
 const nav='<div class="streambar" role="group" aria-label="Investigation sources">'+Object.entries(streams).filter(([id])=>!state.contextSystem||["connections","dns","firewall"].includes(id)).map(([id,name])=>'<button data-stream="'+id+'" class="'+(state.stream===id?"active":"")+'" aria-pressed="'+(state.stream===id)+'">'+name+'</button>').join("")+'</div>';
 if(state.stream==='cases')return title('SECURITY','Investigations','')+nav+caseWorkspace();
 if(state.stream==='shodan')return title('SECURITY','External exposure','Shodan observations for the selected public address.')+nav+shodanView();
 if(state.stream==='monit')return title('HEALTH','Cerberus · Monit','')+nav+cerberusMonit();
 if(state.stream==="priorities")return title("SECURITY","Detections","Alerts requiring review; a signature match alone does not confirm compromise.")+nav+'<div class="rows">'+findings(100)+'</div>';
 const all=eventRecords(),pages=Math.max(1,Math.ceil(all.length/100));state.eventPage=Math.min(state.eventPage,pages-1);const page=all.slice(state.eventPage*100,(state.eventPage+1)*100),groups=new Map();
 for(const record of page){const key=state.eventGrouped?eventKey(record.t):record.id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(record)}
 const rows=[...groups.values()].map(group=>{const x=group[0];return '<tr><td><button class="linkbutton" data-event="'+esc(x.id)+'">'+esc(eventTitle(x.t))+'</button><p class="event-summary">'+esc(x.t.summary||"No interpretation supplied")+'</p></td><td>'+esc(x.t.source_ip||"Not recorded")+'</td><td>'+esc(x.t.destination_ip||"Not recorded")+'</td><td>'+group.length+'</td><td>'+clock(x.t.event_time)+'</td></tr>'});
 return title("TELEMETRY",streams[state.stream],"Sampled events for the selected environment.")+nav+
 '<div class="toolbar"><input id="event-search" type="search" aria-label="Search telemetry" placeholder="Search names, answers, addresses or decisions" value="'+esc(state.eventSearch)+'"><button id="group-events" aria-pressed="'+state.eventGrouped+'">'+(state.eventGrouped?"Grouped events":"Individual events")+'</button></div>'+
 '<p class="count">'+all.length+' matching sampled events · '+page.length+' events on this page · '+groups.size+' displayed groups · Source '+clock(state.cache.coverage?.coverage?.observed_at)+'</p>'+
 (rows.length?table(["Observation","Source","Destination","Events","Latest"],rows):empty("No matching events are available in the loaded sample. A focused system requires a recorded address; an empty result is not proof of inactivity."))+
 '<div class="pager"><span>Page '+(state.eventPage+1)+' of '+pages+' · 100 events per page</span><div><button data-event-page="-1" '+(state.eventPage===0?"disabled":"")+'>Previous</button> <button data-event-page="1" '+(state.eventPage>=pages-1?"disabled":"")+'>Next</button></div></div>';
}
function inspectEvent(id){
 const record=eventRecords().find(x=>x.id===id);if(!record){$("#inspector").innerHTML=empty("The selected record is no longer available in the current bounded sample. Select a current record to inspect.");return;}
 const t=record.t,pairs=[["Observed",clock(t.event_time)],["Sensor",t.sensor],["Reporting host",t.reporting_host],["Source",t.source_ip],["Destination",t.destination_ip],["Destination port",t.destination_port],["DNS question",t.dns_name],["Resolved addresses",t.resolved_addresses],["Outcome",t.outcome||t.action],["Protocol",t.protocol||t.transport],["Connection identifier",t.connection_id],["Community identifier",t.community_id],["Dataset",t.dataset]];
 if(t.kind==="connections")pairs.push(["Connection state",t.connection_state],["Meaning",t.state_meaning],["Duration (seconds)",t.duration_seconds],["Source bytes",t.source_bytes],["Destination bytes",t.destination_bytes],["Source packets",t.source_packets],["Destination packets",t.destination_packets],["Missed bytes",t.missed_bytes]);
 if(t.kind==="firewall")pairs.push(["Rule label (current configuration)",t.rule_name],["Rule identifier",t.rule_id],["Direction",t.direction],["Interface",t.interface_name||t.interface],["Reason",t.reason],["TCP flags",t.tcp_flags],["Packet bytes",t.packet_bytes]);
 if(t.kind==="dns")pairs.push(["Question type",t.dns_type],["Response",t.dns_response],["Observation",t.dns_result],["Rejected",t.dns_rejected]);
 $("#inspector").innerHTML='<section class="inspector-section"><span class="eyebrow">EVENT CONTEXT</span><h2 style="margin-top:12px">'+esc(eventTitle(t))+'</h2><p>'+esc(t.summary||"No summary supplied")+'</p>'+pairs.map(([label,v])=>'<div class="event-fact"><span class="eyebrow">'+esc(label)+'</span><p>'+esc(Array.isArray(v)?v.join(", "):v??"Not recorded")+'</p></div>').join("")+'</section>';
 if(t.kind==="dns")$("#inspector").insertAdjacentHTML("beforeend",'<section><h3>Observed answer records</h3>'+((t.dns_answers||[]).length?table(["Answer","Type","TTL"],t.dns_answers.map(a=>'<tr><td>'+esc(a.answer)+'</td><td>'+esc(a.type??"Not recorded")+'</td><td>'+esc(a.ttl??"Not recorded")+'</td></tr>')):empty("No answer record was captured."))+'</section>');
}
document.addEventListener("click",e=>{
 const stream=e.target.closest("[data-stream]");if(stream){if(state.contextSystem){location.hash='system-events?system='+encodeURIComponent(state.contextSystem)+'&stream='+encodeURIComponent(stream.dataset.stream);return;}state.stream=stream.dataset.stream;state.eventPage=0;state.eventSearch="";state.selected=null;render()}
 const page=e.target.closest("[data-event-page]");if(page){state.eventPage=Math.max(0,state.eventPage+Number(page.dataset.eventPage));render();scrollTo(0,0)}
 const event=e.target.closest("[data-event]");if(event){state.selected={kind:"event",id:event.dataset.event};inspectEvent(event.dataset.event)}
 if(e.target.closest("#group-events")){state.eventGrouped=!state.eventGrouped;render()}
});
document.addEventListener("input",e=>{if(e.target.id==="event-search"){state.eventSearch=e.target.value;state.eventPage=0;const pos=e.target.selectionStart;render();$("#event-search").focus();$("#event-search").setSelectionRange(pos,pos)}});


Object.assign(state,{recordPage:0,recordSearch:"",openRecords:new Set()});
function prose(text){
 const inline=t=>esc(t).replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>").replace(/`([^`]+)`/g,"<code>$1</code>");
 return String(text).split(/\n\s*\n/).filter(Boolean).map(block=>{
  if(/^#{1,6}\s/.test(block))return "<h3>"+inline(block.replace(/^#{1,6}\s/,""))+"</h3>";
  const lines=block.split("\n");
  if(lines.every(l=>/^\s*[-*]\s/.test(l)))return "<ul>"+lines.map(l=>"<li>"+inline(l.replace(/^\s*[-*]\s/,""))+"</li>").join("")+"</ul>";
  if(lines.every(l=>/^\s*\d+[.]\s/.test(l)))return "<ol>"+lines.map(l=>"<li>"+inline(l.replace(/^\s*\d+[.]\s/,""))+"</li>").join("")+"</ol>";
  return "<p>"+lines.map(inline).join("<br>")+"</p>";
 }).join("");
}

function gitRecords(tabs){
 const r=state.cache.improvements?.git_publication;
 if(!r)return title('PROJECT DAEMON','Git','Repository and publication evidence.')+tabs+empty('No verified publication receipt is available.');
 const repo=safeURL(r.repository),pr=safeURL(r.pull_request),commit=safeURL(r.commit_url);
 const link=(url,label)=>url?'<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+label+' ↗</a>':'';
 return title('PROJECT DAEMON','Git','Source, documentation and verified publication history.')+tabs+'<section class="git-record"><div class="sectionhead"><h2>Project DAEMON repository</h2>'+status(r.private?'Private at verification':'Visibility not verified',r.private?'good':'warn')+'</div><p class="count">Publication receipt · '+clock(r.verified_at)+'. This is the last verified release, not a live GitHub status check.</p><div class="toolbar">'+link(repo,'Open repository')+link('https://github.com/users/daemon-architect/projects/1','Project board')+link(pr,'Review merged pull request')+link(commit,'Inspect commit')+'</div><div class="measurements">'+stat('Commit',String(r.commit||'').slice(0,7),'Published to main')+stat('Tests passed',r.tests,'Offline regression methods')+stat('Published files',r.files,'Explicit reviewed allowlist')+stat('Worktree',r.clean?'Clean at verification':'Not verified','Git workstation')+'</div><h3>Published work</h3><ul>'+(r.highlights||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><h3>Awaiting publication</h3><ul>'+(r.pending||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p>Publication requires review of text, code, screenshots and metadata. VPN profiles, addresses, credentials and API keys are excluded. This view does not push changes or store GitHub credentials.</p></section>';
}

function orderedWorkRecords(document){
 const number=part=>Number(part.match(/^#{2,3} E(\d+)\b/)?.[1]??-1);
 return String(document).split(/\n(?=###? )/).filter(part=>/^#{2,3} E\d+\b/.test(part)).sort((a,b)=>number(b)-number(a));
}
function latestWorkSummary(document){
 const records=orderedWorkRecords(document);
 return records.length?records.slice(0,2).join('\n\n'):String(document).split(/\n(?=## )/).slice(0,3).join('\n');
}

function recordsWithoutUpdates(){
 const recordTabs='<div class="toolbar"><a href="https://github.com/users/daemon-architect/projects/1" target="_blank" rel="noopener noreferrer">Project board ↗</a><a href="#workqueue">Work queue ↗</a>'+Object.entries({enterprise:'Enterprise work',security:'Security Improvements',git:'Git'}).map(([id,label])=>'<button data-record-view="'+id+'" aria-pressed="'+((state.recordView||'enterprise')===id)+'">'+label+'</button>').join('')+'</div>';
 if(state.recordView==='git')return gitRecords(recordTabs);
 if(state.recordView==="security")return title("SECURITY ENGINEERING","Security Improvements","Verified changes, retained evidence and remaining limits.")+recordTabs+(state.cache.improvements?.document?'<article class="prose">'+prose(latestWorkSummary(state.cache.improvements.document))+'</article><p class="count">Latest summary shown. Completed changes are indexed in Enterprise work.</p>':empty("The security improvement record is unavailable."));
 const doc=state.cache.enterprise?.documents?.enterprise_record||state.cache.improvements?.document;
 if(!doc)return title("INSTITUTIONAL MEMORY","Work & security record","Verified changes and the evidence behind them.")+empty("Documentation is unavailable from the current source.");
 const parts=String(doc).split(/\n(?=###? )/),all=orderedWorkRecords(doc).filter(p=>p.toLowerCase().includes(state.recordSearch.toLowerCase()));
 const total=Math.max(1,Math.ceil(all.length/10));state.recordPage=Math.min(state.recordPage,total-1);
 const pending=parts.find(p=>/^## Current pending queue/.test(p));
 return title("INSTITUTIONAL MEMORY","Work & security record","The latest verified changes first. Open a record for implementation, evidence, and limitations.")+recordTabs+
 '<div class="toolbar"><input id="record-search" type="search" aria-label="Search work records" placeholder="Search a system, change, or record number" value="'+esc(state.recordSearch)+'">'+(pending?'<button id="pending-record">Pending work →</button>':"")+'</div><p class="count">'+all.length+' matching records · 10 per page</p>'+
 '<div class="record-list">'+all.slice(state.recordPage*10,(state.recordPage+1)*10).map(part=>{const heading=part.split("\n")[0].replace(/^#+\s*/,"");return '<details data-record="'+esc(heading)+'" '+(state.openRecords.has(heading)?"open":"")+'><summary>'+esc(heading)+'</summary><article class="prose">'+prose(part.split("\n").slice(1).join("\n"))+'</article></details>'}).join("")+'</div>'+
 '<div class="pager"><span>Page '+(state.recordPage+1)+' of '+total+'</span><div><button data-record-page="-1" '+(state.recordPage===0?"disabled":"")+'>Previous</button> <button data-record-page="1" '+(state.recordPage>=total-1?"disabled":"")+'>Next</button></div></div>';
}
document.addEventListener("toggle",e=>{if(e.target.matches("details[data-record]")){const key=e.target.dataset.record;if(e.target.open)state.openRecords.add(key);else state.openRecords.delete(key)}},true);
document.addEventListener("input",e=>{if(e.target.id==="record-search"){state.recordSearch=e.target.value;state.recordPage=0;const pos=e.target.selectionStart;render();$("#record-search").focus();$("#record-search").setSelectionRange(pos,pos)}});
document.addEventListener("click",e=>{const p=e.target.closest("[data-record-page]");if(p){state.recordPage=Math.max(0,state.recordPage+Number(p.dataset.recordPage));render();scrollTo(0,0)}if(e.target.closest("#pending-record")){state.selected={kind:"pending"};inspect();}});

const operationNames={start_guest:"Start",shutdown_guest:"Graceful shutdown",reboot_guest:"Reboot",inspect_guest:"Inspect machine",backup_guest:"Back up machine",snapshot_guest:"Create snapshot",inspect_windows_license:"Check Windows license",rearm_windows:"Rearm Windows evaluation"};
const operationDescriptions={start_guest:"Start this machine using its existing configuration.",shutdown_guest:"Request a graceful shutdown. Services on this machine will stop.",reboot_guest:"Request a graceful reboot. Services will be interrupted until startup completes.",inspect_guest:"Collect the machine's current configuration and status through the existing controller.",backup_guest:"Request a machine backup to the configured BACKUP storage. Completion remains pending until the platform verifies its task.",snapshot_guest:"Create a recovery snapshot where the machine's storage supports it. A snapshot shares the original storage and is not an independent backup.",inspect_windows_license:"Read the running guest's Windows license status and remaining evaluation rearm allowance.",rearm_windows:"Use one available Windows evaluation rearm allowance. This does not provide a permanent license and may require a guest restart."};
function licenseEvidence(g){return state.cache.operations?.jobs?.find(j=>Number(j.vmid)===Number(g.vmid)&&j.action==="inspect_windows_license"&&j.status==="succeeded"&&Date.now()/1000-Number(j.finished_at||0)<900)?.result}

function allowedMachineActions(g){
 if(!["running","stopped"].includes(g.status))return [];
 const ops=state.cache.operations,known=new Set((ops?.lifecycle_targets||[]).map(Number));
 if(!ops?.execution_enabled||!known.has(Number(g.vmid))||[500,523,540].includes(Number(g.vmid)))return [];
 if(freshness(state.cache.inventory,180).kind!=="good"||freshness(ops,180).kind!=="good")return [];
 return Object.keys(operationNames).filter(id=>{
  if(!ops.actions?.some(a=>a.id===id&&a.available))return false;
  if(id==="start_guest")return g.status==="stopped";
  if(["shutdown_guest","reboot_guest"].includes(id))return g.status==="running";
  if(id==="backup_guest")return state.cache.inventory?.storage?.some(s=>s.storage==="BACKUP"&&s.active);
  if(["inspect_windows_license","rearm_windows"].includes(id))return g.status==="running"&&String(g.config?.ostype||"").startsWith("win")&&(id!=="rearm_windows"||Number(licenseEvidence(g)?.remaining_rearms)>0);
  return true;
 });
}
function actionControls(g){
 const actions=allowedMachineActions(g);
 return actions.length?'<div class="machine-actions">'+actions.map(id=>'<button data-review-action="'+id+'" data-review-machine="'+g.vmid+'">'+operationNames[id]+'…</button>').join("")+'</div><p>Actions require review and are enforced by the existing operation policy.</p>':'<p>Power controls are unavailable for this machine under the current policy or source freshness.</p>';
}
function modelContext(g){
 const m=state.cache.environment,n=m?.nodes?.find(n=>n.id==='vm:'+g.vmid),source=m?.sources?.find(x=>x.id==='inventory');
 const fresh=m?.available&&!m.stale&&Date.now()/1000-m.observed_at<=180&&source?.status==='current'&&Date.now()/1000-source.observed_at<=source.max_age_seconds;
 const dependents=fresh&&n?(n.dependents||[]).map(id=>m.nodes.find(x=>x.id===id)).filter(Boolean):[];
 return '<section class="inspector-section"><h3>Dependency impact</h3><p>'+(fresh&&n?(dependents.length?esc(dependents.length+' mapped downstream objects: '+dependents.slice(0,8).map(x=>x.name).join(', '))+(dependents.length>8?'…':''):'No downstream dependency is recorded. This does not establish that interruption is harmless.'):'Current dependency evidence is unavailable.')+'</p><p>Configured relationships indicate potential impact, not confirmed failures.</p><button type="button" data-open-model="vm:'+Number(g.vmid)+'">Explore dependencies &amp; recovery ↗</button></section>';
}
const operationDialog=document.createElement("dialog");operationDialog.id="operation-review";document.body.append(operationDialog);
let pendingOperation=null,operationBusy=false;
function reviewAction(id,vmid){
 const g=machines().find(x=>Number(x.vmid)===Number(vmid));if(!g||!allowedMachineActions(g).includes(id))return;
 pendingOperation={action:id,vmid:Number(vmid),name:g.name};
 operationDialog.innerHTML='<form id="operation-form"><span class="eyebrow">REVIEW OPERATION</span><h2>'+esc(operationNames[id])+' '+esc(g.name)+'</h2><p>'+esc(operationDescriptions[id])+'</p><p>Current power state: '+esc(g.status)+'. Completion will be tracked in the operation timeline.</p>'+modelContext(g)+'<label>Type the machine name to confirm<input id="operation-name" autocomplete="off" spellcheck="false" required></label><p id="operation-error" role="alert"></p><div class="toolbar"><button type="button" id="operation-cancel">Cancel</button><button type="submit" id="operation-submit" class="primary" disabled>Submit operation</button></div></form>';
 operationDialog.showModal();$("#operation-name").focus();
 $("#operation-name").oninput=()=>$("#operation-submit").disabled=$("#operation-name").value!==g.name||operationBusy;
 $("#operation-cancel").onclick=()=>{if(!operationBusy)operationDialog.close()};
 $("#operation-form").onsubmit=async e=>{
  e.preventDefault();if(operationBusy||$("#operation-name").value!==pendingOperation?.name)return;
  operationBusy=true;$("#operation-submit").disabled=true;$("#operation-cancel").disabled=true;
  try{
   const [current,currentOperations]=await Promise.all([request("inventory"),request("operations")]);if(!currentOperations.execution_enabled||!currentOperations.actions?.some(a=>a.id===pendingOperation.action&&a.available))throw Error("The operation is no longer permitted by the controller.");const target=current.guests?.find(x=>Number(x.vmid)===pendingOperation.vmid);
   if(!current.available||freshness(current,180).kind!=="good")throw Error("Current machine inventory could not be verified.");
   if(!target||target.name!==pendingOperation.name)throw Error("Machine identity changed. Close this review and refresh inventory.");
   if(target.status!==g.status)throw Error("Power state changed. Close this review and refresh inventory.");
   if(pendingOperation.action==="rearm_windows"&&!currentOperations.jobs?.some(j=>Number(j.vmid)===pendingOperation.vmid&&j.action==="inspect_windows_license"&&j.status==="succeeded"&&Date.now()/1000-Number(j.finished_at||0)<900&&Number(j.result?.remaining_rearms)>0))throw Error("A fresh license check with an available rearm allowance is required.");
   const job=await request("operations",{method:"POST",headers:{"Content-Type":"application/json","X-Phoenix-Operation":"1"},body:JSON.stringify({action:pendingOperation.action,vmid:pendingOperation.vmid})});
   operationBusy=false;operationDialog.close();navigate("operations");await load();
   $("#connection").textContent="Operation "+(job.status||"submitted")+" · verify completion in timeline";
  }catch(error){$("#operation-error").textContent=error.message}
  finally{operationBusy=false;if($("#operation-submit"))$("#operation-submit").disabled=false;if($("#operation-cancel"))$("#operation-cancel").disabled=false}
 };
}
operationDialog.addEventListener("cancel",e=>{if(operationBusy)e.preventDefault()});
document.addEventListener("click",e=>{const b=e.target.closest("[data-review-action]");if(b)reviewAction(b.dataset.reviewAction,b.dataset.reviewMachine)});

function inspect(){
 document.body.dataset.inspected="false";queueMicrotask(syncInspectorOverlay);
 if(!state.signedIn){$("#inspector").innerHTML=empty("Sign in to view protected context.");return;}
 if(inspectPlan())return;
 if(state.selected?.kind==="availability"){const zone=state.selected.zone,filter=state.selected.filter,items=availabilityServices(zone).filter(s=>filter==='all'||serviceState(s)===filter);$("#inspector").innerHTML='<span class="eyebrow">AVAILABILITY EVIDENCE</span><h2>'+esc(environments[zone]||'All environments')+'</h2><p>'+items.length+' services · '+esc(availabilityStates[filter]||'All states')+'</p><p class="count">Probe origin: Phoenix / CTRL-01. Select a service for protocol, TLS and access details.</p>'+serviceEvidenceList(items);return;}
 if(state.selected?.kind==="metric"){$("#inspector").innerHTML=metricEvidence(state.selected.id);return;}
 if(state.selected?.kind==="source"){$("#inspector").innerHTML=sourceEvidence(state.selected.id,state.selected.focus);return;}
 if(state.selected?.kind==="sources"){$("#inspector").innerHTML='<span class="eyebrow">COLLECTION HEALTH</span><h2>Data sources</h2><p>Open a source for observation time, availability and its underlying records.</p>'+sourceRowsHTML();return;}
 if(state.selected?.kind==="pending"){const doc=state.cache.enterprise?.documents?.enterprise_record||"",section=doc.split(/\n(?=## )/).find(p=>/^## Current pending queue/.test(p));$("#inspector").innerHTML='<span class="eyebrow">PENDING WORK</span><div class="prose">'+prose(section||"No current queue supplied")+'</div>';return;}

 if(state.selected?.kind==="zone"){
 const inventory=state.cache.inventory||{},current=!state.failures.has('inventory')&&inventory.status==='current'&&freshness(inventory,180).kind==='good';
 $("#inspector").innerHTML=networkContextHTML(inventory.network_topology,state.selected.id,machines(),{current,observed:clock(inventory.observed_at)});return;
 }
 if(state.selected?.kind==="job"){
 const j=state.cache.operations?.jobs?.find(x=>String(x.id)===state.selected.id);if(!j){$("#inspector").innerHTML=empty("This operation is no longer in the loaded history.");return;}
 const r=j.result||{},outcome=r.verified?"The controller verified the resulting state: "+String(r.status||"see current inventory")+".":j.status==="succeeded"?"The worker completed this operation. No separate final-state verification is present in this result.":j.status==="submitted"?"The platform accepted the request; completion is not yet confirmed.":j.status==="failed"?"This operation failed. Inspect the current machine state before retrying.":"Completion has not been confirmed.";
 $("#inspector").innerHTML='<span class="eyebrow">OPERATION RECORD</span><h2>'+esc(String(j.action).replaceAll("_"," "))+'</h2>'+status(j.status,j.status==="failed"?"bad":j.status==="succeeded"?"good":"warn")+'<p>'+esc(operationTargets(j))+'</p><p>'+esc(outcome)+'</p>'+operationAttribution(j)+[["Requested",j.created_at],["Started",j.started_at],["Finished",j.finished_at]].map(([label,t])=>'<div class="event-fact"><span class="eyebrow">'+label+'</span><p>'+clock(t)+'</p></div>').join("");return;
 }
 if(state.selected?.kind==="service"){
  const s=state.cache.services?.services?.find(x=>String(x.id)===state.selected.id);
  if(!s){$("#inspector").innerHTML=empty("This service is absent from the current directory.");return;}
  const url=safeURL(s.url),guide=safeURL(s.guide_url);
  const facts=[["Host",s.host],["Environment",s.environment],["Address",s.address],["Port",s.port],["Protocol",s.protocol],["Transport probe",s.reachable===true?"Reachable":s.reachable===false?"Not reachable":"Unverified"],["TLS verification",s.tls_verified===true?"Verified":s.tls_verified===false?"Not verified":"Not reported"],["Observed",clock(s.observed_at)],["Access method",s.access],["Observation",s.reason],["Review details",s.details]];
  $("#inspector").innerHTML='<span class="eyebrow">SERVICE CONTEXT</span><h2>'+esc(s.name)+'</h2><p>'+esc(s.purpose)+'</p>'+facts.map(([k,v])=>'<div class="event-fact"><span class="eyebrow">'+esc(k)+'</span><p>'+esc(v??"Not reported")+'</p></div>').join("")+(s.scanner_review?'<h3>Scanner image review</h3>'+factsHTML([['Reviewed',clock(s.scanner_review.reviewed_at)],['Images reviewed',s.scanner_review.images_reviewed],['Critical package matches',s.scanner_review.critical],['High package matches',s.scanner_review.high],['Unique vulnerability IDs',s.scanner_review.unique_ids],['Antivirus matches',(s.scanner_review.antivirus_matches||[]).join('; ')||'None recorded'],['Interpretation','Historical scanner-image findings; package matches and tool signatures do not establish an active compromise. Scanning remains disabled pending assessment.']]):'')+(url&&s.openable?'<p><a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Open service ↗</a></p>':"")+(guide?'<p><a href="'+esc(guide)+'" target="_blank" rel="noopener noreferrer">Access guide ↗</a></p>':"");return;
 }
 if(state.selected?.kind==="event"){inspectEvent(state.selected.id);return;}
 const sourceRows=sourceRowsHTML();
 let context='<span class="eyebrow">WORKSPACE CONTEXT</span><h2 style="margin-top:10px">'+esc(environments[state.scope])+'</h2><p>Select a machine or finding to keep its context here while you explore.</p>';
 if(state.selected?.kind==="machine"){const g=machines().find(g=>String(g.vmid)===state.selected.id);if(g)context='<p><a class="console-launch" href="#security-coverage?system='+encodeURIComponent(g.name)+'">Security coverage &amp; indexed alerts →</a></p>'+machineContext(g)+modelContext(g);}

 if(state.selected?.kind==="finding"){inspectFinding(state.selected.id);return;}
 $("#inspector").innerHTML='<section class="inspector-section">'+context+'</section><section class="inspector-section"><span class="eyebrow">COLLECTION HEALTH</span><div style="margin-top:12px">'+sourceRows+'<div class="source"><span>Deep evidence lookup</span>'+status(state.cache.coverage?.available?'Available':'Unavailable',state.cache.coverage?.available?'good':'warn')+'</div></div></section>';
}
const availabilityStates={reachable:'Reached',unreachable:'Not reached',stopped:'Host stopped',held:'Security hold',isolated:'Isolated / local',stale:'Stale / unknown'};
const sourceNames={cases:"Correlated investigation samples",environment:"Environment model",protonEgress:'Proton connection & failback',shodan:'Shodan integration',caladanNetwork:'Caladan link observation',bandwidth:'WAN bandwidth',inventory:'System inventory',services:'Service probes',coverage:'Network telemetry',cerberus:'Cerberus Monit',security:'Security analysis',operations:'Operations history',health:'Controller health',arrakis:'Arrakis storage',pki:'Certificate monitor',recovery:'Baseline recovery',traffic:'Range simulator',plex:'Plex usage',plexHealth:'Plex health and indexing',mediaPipeline:'Download-to-Plex verification',enterprise:'Enterprise records',improvements:'Security Improvements'};
function sourceValue(key){return key==='coverage'?state.cache.coverage?.coverage:state.cache[key]}
function serviceState(s){
 if(state.failures.has('services')||freshness(state.cache.services).kind!=='good'||freshness(s).kind!=='good')return 'stale';
 if(s.status==='held')return 'held';
 if(s.status==='stopped')return 'stopped';
 if(['isolated','internal'].includes(s.status))return 'isolated';
 if(s.reachable===true)return 'reachable';
 if(s.reachable===false)return 'unreachable';
 return 'stale';
}
function availabilityServices(zone=state.scope){return (state.cache.services?.services||[]).filter(s=>zone==='all'||String(s.environment).toLowerCase()===zone)}
function availabilityBoard(){
 const zones=Object.entries(environments).filter(([k])=>k!=='all'&&(state.scope==='all'||state.scope===k));
 return '<section class="availability-board"><div class="sectionhead"><div><span class="eyebrow">REACHABILITY & COVERAGE</span><h2>Network availability</h2></div><button data-page="availability">Full availability view ↗</button></div><p class="count">Configured service checks from Phoenix. A listening port does not prove full application health or end-to-end network availability.</p>'+((state.failures.has('services')||freshness(state.cache.services).kind!=='good')?'<button class="source-link" data-source="services">Service observation '+esc(state.failures.has('services')?'request failed':freshness(state.cache.services).label.toLowerCase())+' — inspect coverage before relying on counts ↗</button>':'')+'<div class="availability-rows">'+zones.map(([zone,label])=>{const items=availabilityServices(zone),gs=machines().filter(g=>!g.template&&group(g).includes(zone)),f=freshness(state.cache.inventory);return '<article class="availability-row"><button class="availability-zone" data-availability-zone="'+zone+'" data-availability-state="all"><strong>'+label+'</strong><small>'+items.length+' configured services · '+(f.kind==='good'&&!state.failures.has('inventory')?gs.filter(g=>g.status==='running').length+' / '+gs.length+' VMs running':'VM power observation '+f.label.toLowerCase())+'</small></button><div class="availability-cells">'+Object.entries(availabilityStates).map(([key,name])=>{const n=items.filter(s=>serviceState(s)===key).length;return '<button class="availability-cell '+key+'" data-availability-zone="'+zone+'" data-availability-state="'+key+'" aria-label="'+label+': '+n+' '+name+' services"><b>'+n+'</b><span>'+name+'</span></button>'}).join('')+'</div></article>'}).join('')+'</div></section>';
}
function serviceEvidenceList(items){return items.length?'<div class="evidence-list">'+items.map(s=>'<article><button class="linkbutton" data-service="'+esc(s.id)+'">'+esc(s.name)+'</button><p>'+esc(s.host)+' · '+esc(s.address)+':'+esc(s.port)+'</p>'+status(availabilityStates[serviceState(s)],serviceState(s)==='reachable'?'good':['unreachable','stale'].includes(serviceState(s))?'warn':'')+'<p>'+esc(s.reason||'No probe explanation supplied.')+'</p><time>'+clock(s.observed_at)+'</time></article>').join('')+'</div>':empty('No services match this selection in the current catalog.')}
function availabilityView(){
 const services=availabilityServices(),checks=freshness(state.cache.services),exceptions=services.filter(s=>['unreachable','held','stale'].includes(serviceState(s)));
 const zones=Object.entries(environments).filter(([k])=>k!=='all'&&(state.scope==='all'||state.scope===k));
 const issueTable=exceptions.length?table(['Service','Host','Status','Last check','Details'],exceptions.map(s=>'<tr><td><button class="linkbutton" data-service="'+esc(s.id)+'">'+esc(s.name)+'</button></td><td>'+esc(s.host)+'</td><td>'+status(availabilityStates[serviceState(s)],'warn')+'</td><td>'+clock(s.observed_at)+'</td><td>'+esc(s.reason||'Open the service for probe details.')+'</td></tr>')):empty(services.length?'No failed, held or stale service checks in this view.':'No service checks are configured for this view.');
 return title('NETWORK','Availability','')+'<div class="workspace-layout">'+workspaceSummary([['Reachable',services.filter(s=>serviceState(s)==='reachable').length,'Current service checks'],['Needs review',exceptions.length,'Failed, held or stale'],['Stopped',services.filter(s=>serviceState(s)==='stopped').length,'Reported stopped'],['Updated',clock(state.cache.services?.observed_at),state.failures.has('services')?'Collection failed':checks.label]])+'<section class="workspace-section"><div class="workspace-heading"><h2>Needs review</h2><button data-source="services">Check source ↗</button></div>'+issueTable+'</section><section class="workspace-section"><div class="workspace-heading"><h2>By environment</h2><span class="count">Select a count to see its services</span></div><div class="availability-rows">'+zones.map(([zone,label])=>{const items=availabilityServices(zone);return '<article class="availability-row"><button class="availability-zone" data-availability-zone="'+zone+'" data-availability-state="all"><strong>'+label+'</strong><small>'+items.length+' services</small></button><div class="availability-cells">'+Object.entries(availabilityStates).map(([key,name])=>{const n=items.filter(s=>serviceState(s)===key).length;return '<button class="availability-cell '+key+'" data-availability-zone="'+zone+'" data-availability-state="'+key+'" aria-label="'+label+': '+n+' '+name+' services"><b>'+n+'</b><span>'+name+'</span></button>'}).join('')+'</div></article>'}).join('')+'</div></section><details class="workspace-disclosure"><summary>Check coverage &amp; limitations</summary><p>Checks originate from Phoenix. A reachable port does not confirm application health. Firewall policy may make your VPN access differ from Phoenix’s access.</p><p>Stopped and isolated services are listed separately. Expired observations never count as reachable. This view does not calculate historical uptime.</p><button class="source-link" data-source="services">Service checks · '+esc(checks.label)+' · '+clock(state.cache.services?.observed_at)+' ↗</button><button class="source-link" data-source="inventory">Machine inventory · '+esc(freshness(state.cache.inventory).label)+' · '+clock(state.cache.inventory?.observed_at)+' ↗</button></details></div>';
}

function sourceEvidence(key,focus=""){
 const v=sourceValue(key),ttl=key==='protonEgress'?45:key==='mediaPipeline'?300:['bandwidth','caladanNetwork','environment'].includes(key)?180:600;
 const f=freshness(v,ttl),failed=state.failures.has(key),future=f.time>Date.now()/1000+5,name=sourceNames[key]||key;
 const targets={protonEgress:'command',environment:'operate',cases:'investigations',cerberus:'investigations',shodan:'investigations',caladanNetwork:'topology',bandwidth:'command',inventory:'assets',services:'services',coverage:'investigations',security:'investigations',operations:'operations',health:'availability',arrakis:'assets',pki:'assets',recovery:'operations',traffic:'operations',plex:'plex',plexHealth:'plex',mediaPipeline:'plex',enterprise:'records',improvements:'records'};
 const stale=failed||future||f.kind!=='good';
 let records='';
 if(key==='services')records=serviceEvidenceList(availabilityServices().filter(x=>focus==='Needs review'?['unreachable','held','stale'].includes(serviceState(x)):focus==='Reachable'?serviceState(x)==='reachable':focus==='Stopped'?serviceState(x)==='stopped':focus==='Browser access'?x.openable&&safeURL(x.url):true));
 if(key==='inventory')records=selectedMachines().filter(g=>focus==='Templates'?g.template:focus==='Running'?g.status==='running':!g.template).slice(0,100).map(g=>'<p><button class="linkbutton" data-machine="'+g.vmid+'">'+esc(g.name)+'</button> · '+esc(g.status)+'</p>').join('');
 return '<span class="eyebrow">INDICATOR DETAILS</span><h2>'+esc(focus||name)+'</h2><p class="count">'+esc(name)+' · '+clock(f.time)+'</p>'+(stale?'<p class="empty">'+esc(failed?'The latest source request failed.':future?'The observation timestamp is ahead of the clock.':'Current evidence is unavailable.')+' These are last-known observations; the current cause is unverified.</p>':'')+(records||diagnosticHTML(key,v||{},focus))+'<details class="prose"><summary>Source &amp; freshness</summary><p>'+esc(failed?'Request failed':future?'Clock mismatch':f.label)+' · freshness limit '+ttl+' seconds.</p><p>Freshness describes the observation, not whether the monitored system is healthy.</p></details><button data-source-workspace="'+esc(key)+'" data-destination="'+(targets[key]||'operate')+'">Open underlying records ↗</button>';
}

function metricEvidence(id){
 const m=metricRegistry.get(id);if(!m)return empty('This metric is no longer in the current view.');
 let content='<span class="eyebrow">METRIC EVIDENCE</span><h2>'+esc(m.label)+'</h2><strong class="number">'+esc(m.value)+'</strong><p>'+esc(m.detail)+'</p>';
 if(m.page==='command'&&['WAN download','WAN upload','Usage · last hour','Usage · last 24 hours'].includes(m.label))return content+bandwidthView();
 if(m.page==='command'){
  if(m.label==='SYSTEMS RUNNING'){const gs=selectedMachines().filter(g=>!g.template);return content+'<p>Running / all non-template machines in the selected environment. Power state does not establish service health.</p><button class="source-link" data-source="inventory">Inventory source · '+esc(freshness(state.cache.inventory).label)+' ↗</button>'+gs.map(g=>'<div class="source"><button class="linkbutton" data-machine="'+g.vmid+'">'+esc(g.name)+'</button>'+status(g.status,g.status==='running'?'good':'')+'</div>').join('')}
  if(m.label==='SERVICES REACHABLE')return content+'<p>Current reached listeners / all catalogued services. Stale observations are excluded from the reached count. Each record below explains its classification.</p>'+serviceEvidenceList(availabilityServices());
  if(m.label==='LOADED OBSERVATIONS'){const events=investigationSlice();return content+'<p>Bounded loaded sample in the selected environment and time window. This is not the total number of ingested events.</p><button class="source-link" data-source="coverage">Inspect telemetry source ↗</button>'+events.slice(0,100).map(({id,t})=>'<article class="event-fact"><button class="linkbutton" data-scene-event="'+esc(id)+'">'+esc(eventTitle(t))+'</button><p>'+esc(t.source_ip||'Unknown')+' → '+esc(t.destination_ip||'Unknown')+'</p><time>'+clock(t.event_time)+'</time></article>').join('')+(events.length>100?'<p>First 100 of '+events.length+' loaded observations. Open Security & telemetry for paginated records.</p>':'')}
  return content+'<p>Only failed HTTP requests are counted here. Use source details to also identify stale, unavailable or unverified observations.</p>'+sourceRowsHTML();
 }
 const mediaMetric=m.page==='plex'||m.assetView==='media';
 const key=m.page==='operations'?'traffic':m.assetView==='certificates'?'pki':m.assetView==='storage'?'arrakis':mediaMetric?(['Server readiness','Automatic indexing','Metadata backup','Media quota'].includes(m.label)?'plexHealth':'plex'):'inventory';
 if(key==='pki'){const p=state.cache.pki||{},v=p.state||{};content+=factsHTML([['Host',v.host],['Component',v.component],['Validity',v.valid===true?'Valid':v.valid===false?'Invalid':'Unknown'],['Days remaining',v.days_remaining],['Assessment',v.reason],['Renewal decision',p.decision?.reason]])}
 if(key==='plexHealth'){const p=state.cache.plexHealth||{};content+=factsHTML([['Health observed',clock(p.observed_at)],['Issues',(p.issues||[]).join('; ')||'None reported'],['Indexing state',p.automatic_indexing?.state],['Indexing checked',clock(p.automatic_indexing?.checked_at)],['Last scan',clock(p.automatic_indexing?.last_scan_at)],['Backup created',clock(p.backup?.created_at)],['Backup restore verified',p.backup?.restore_verified],['Read-only mount verified',p.media_mount_verified],['Media provider','Arrakis'],['At-rest encryption','Unencrypted Arrakis datasets; encrypted SMB transport']])}
 if(key==='plex'){const p=state.cache.plex||{};content+='<p>'+esc(p.ip_note||'Playback observations from the Plex collector.')+'</p>'+factsHTML([['Session collection',p.sessions_available===true?'Available':'Unavailable'],['Reported sessions',p.sessions_total_reported],['Estimated bandwidth (bits/s)',p.estimated_playback_bandwidth_bps],['Metrics delivery',p.metrics_delivery_verified===true?'Verified':'Unverified']])+((p.sessions||[]).map(x=>'<article class="event-fact">'+factsHTML([['Viewer',x.user],['Client address',x.ip],['Title',x.title],['Playback state',x.state],['Delivery',x.decision]])+'</article>').join('')||empty('No playback sessions are present in this source. Check collection availability above.'))}
 if(key==='traffic'){const p=state.cache.traffic||{};content+=factsHTML([['Host',p.hostname],['Profile',p.profile],['Active',p.active],['Requests per minute',p.requests_last_minute],['Traffic types',(p.traffic_types||[]).join(', ')]])+(p.protocol_events||[]).slice(-20).reverse().map(x=>'<article class="event-fact"><strong>'+esc(x.activity)+'</strong><p>'+esc(x.machine)+' → '+esc(x.address)+':'+esc(x.port)+' · '+esc(x.result)+'</p><time>'+clock(x.timestamp)+'</time></article>').join('')}
 return content+diagnosticHTML(key,state.cache[key]||{},m.label)+'<button class="source-link" data-source="'+key+'">Inspect '+esc(sourceNames[key])+' source ↗</button>';
}
function factsHTML(facts){return facts.map(([name,value])=>'<div class="event-fact"><span class="eyebrow">'+esc(name)+'</span><p>'+esc(value??'Not reported')+'</p></div>').join('')}
function sourceRowsHTML(){return Object.keys(endpoints).map(key=>{const f=freshness(sourceValue(key));return '<button class="source-link" data-source="'+key+'"><span>'+esc(sourceNames[key]||key)+'</span>'+status(state.failures.has(key)?'Request failed':f.label,state.failures.has(key)?'bad':f.kind)+'</button>'}).join('')}
document.addEventListener('click',e=>{
 const availability=e.target.closest('[data-availability-zone]'),metric=e.target.closest('[data-metric]'),source=e.target.closest('[data-source]'),sources=e.target.closest('[data-sources]'),destination=e.target.closest('[data-source-workspace]');
 if(availability){state.selected={kind:'availability',zone:availability.dataset.availabilityZone,filter:availability.dataset.availabilityState};inspect()}
 if(metric){state.selected={kind:'metric',id:metric.dataset.metric};inspect()}
 if(source){state.selected={kind:'source',id:source.dataset.source,focus:source.dataset.focus||''};inspect()}
 if(sources){state.selected={kind:'sources'};inspect()}
 if(destination){const key=destination.dataset.sourceWorkspace;state.scope='all';if(['pki','arrakis','plex'].includes(key))state.assetView={pki:'certificates',arrakis:'storage',plex:'media'}[key];if(['recovery','traffic'].includes(key))state.operationView=key;if(key==='improvements')state.recordView='security';navigate(destination.dataset.destination)}
});

// Proposed architecture is intentionally separate from observed inventory.
const planZones=[
 {id:'management',name:'Management',subtitle:'Preserve the operator path',x:40,y:200,ids:['cerberus','relayx','forge','arrakis','caladan'],intent:'Administrative interfaces for the firewall, switch, hypervisor and storage. Preserve the existing Mac → Wi-Fi → WG1 → VLAN80 path throughout migration.',boundary:'Operator access through WG1; allow only named administrators and required management ports. Preserve current access until a tested recovery path exists.',security:'Test administrative access from the real authorized path and deny it from Range, Sandbox, Media and DMZ. Validate IPv4 and IPv6 separately.',rollback:'Restore the checkpointed policy and interface configuration through the retained management path. Never remove the working path before a replacement is tested.'},
 {id:'infrastructure',name:'Infrastructure & Security',subtitle:'Identity, visibility and control',x:380,y:200,ids:['phoenix','argus','wazuh','grafana','prometheus','alertmanager','issuing-ca','central-logs'],intent:'Phoenix, internal DNS/time, issuing certificates, monitoring, Enterprise Wazuh, log collectors and Security Onion management.',boundary:'Explicit service flows only. Keep sensor capture interfaces separate from their administration interfaces. Range participants receive no Enterprise collector administration.',security:'Verify endpoint enrollment, authenticated access, log timestamps, encrypted Enterprise delivery, ingestion delay, dropped events and collector capacity.',rollback:'Retain prior collector configuration and ingestion destinations until delivery, parsing and retention are verified.'},
 {id:'storage',name:'Storage',subtitle:'Constrained data access',x:720,y:200,ids:['arrakis','caladan','plex-upload'],intent:'Storage data access for approved hypervisors and media workloads. Storage administration stays in Management. Keep critical management system disks independent of NAS maintenance.',boundary:'Named initiators, explicit storage protocols and dataset-level permissions. Plex reads its library; ingestion writes only to assigned destinations.',security:'Prove read-only media access, unauthorized-client denial, independent backup integrity and restoration of a representative VM and dataset.',rollback:'Keep original disks and mounts through validation. Revert mount/export configuration and restore the last verified workload configuration.'},
 {id:'media',name:'Media',subtitle:'Predictable Plex delivery',x:1060,y:200,ids:['plex','radarr','sonarr','prowlarr','media-requests'],intent:'Plex with reserved resources and separately permissioned request/import services. Benchmark the intended 20+ 4K playback workload before promising capacity.',boundary:'Viewer traffic reaches only the explicitly published Plex service. Media automation administration stays private. Downloads remain gated on vetted source/provider setup.',security:'Test authenticated playback, external port exposure, library permissions, resource contention, transcoding capacity and throughput. Preserve existing security holds.',rollback:'Restore Plex settings and library mounts; withdraw the new port forward if unintended access or functional regressions appear.'},
 {id:'range',name:'Range',subtitle:'Repeatable exercise networks',x:380,y:455,ids:['kali-ssh','range-app','range-db','range-files','range-directory-01','range-directory-02','openbsd-web','freebsd-ssh','scanner'],intent:'Reusable Windows, Linux and BSD exercise packages, each with isolated networks, named machines, objectives, a sealed baseline and a whole-exercise reset.',boundary:'Per-participant split-tunnel access to assigned exercise networks only. No Enterprise management or storage administration. Internet access is explicit and time-bounded.',security:'Test participant isolation, least privilege, whole-exercise reset, negative access cases, log ownership and resource quotas.',rollback:'Stop the affected exercise and revoke its access policy, then restore its verified baseline without changing Enterprise services.'},
 {id:'sandbox',name:'Sandbox',subtitle:'Disposable hostile workloads',x:720,y:455,ids:['juicebox','sandbox-wazuh','metasploitable'],intent:'Disposable vulnerable targets and separately authorized hostile-content exercises. Maintain separate exercise evidence and reusable clean baselines.',boundary:'No default Internet or production access. Selected Range-to-Sandbox exercise access requires a named purpose and scoped policy. Avoid shared credentials and shared writable host paths.',security:'Verify egress denial, management isolation, evidence collection and reset integrity. A VM boundary alone does not establish safe malware containment.',rollback:'Isolate and power down only the affected exercise workloads; retain evidence and rebuild from a known-clean baseline.'},
 {id:'dmz',name:'DMZ',subtitle:'Explicit public exposure',x:1060,y:455,ids:['dmz-web','media-downloader'],intent:'Perimeter exercises and explicitly approved exposed services. A downloader may remain here only with separately validated routing and provider restrictions.',boundary:'Publish named applications only; deny unsolicited DMZ access to management and storage. The firewall enforces policy; a DMZ VM is not the network firewall.',security:'Test from an external vantage point and every relevant internal zone. Validate stateful replies, NAT behavior, egress limits and log attribution.',rollback:'Withdraw newly published rules and restore the last known policy while preserving protected management access.'}
];
const planFlows=[
 {id:'operator',name:'Protected operator path',from:'Mac / Wi-Fi / WG1',to:'Management',path:'M185 116 V200',label:'RETAIN WG1',lx:197,ly:166,rule:'Preserve the existing Mac → Wi-Fi → WG1 → VLAN80 administrative path. Resolve exact current endpoints from the live configuration before any migration.',check:'A fresh operator session remains connected and a second session can be established. Verify rollback access before changing any dependent interface.'},
 {id:'control',name:'Scoped administration',from:'Management',to:'Infrastructure & Security',path:'M320 256 H380',rule:'Named management clients and exact service administration ports only. Do not introduce an any-to-any administration rule.',check:'Allow approved clients and reject participant, Media and DMZ clients. Test both address families and audit authentication.'},
 {id:'media-storage',name:'Media library access',from:'Media',to:'Storage',path:'M1060 285 H1000',rule:'Plex receives read-only library access using the selected storage protocol. Import services use separate credentials with narrowly scoped write rights.',check:'Prove playback succeeds while deletion, writes outside assigned datasets and access to other shares fail.'},
 {id:'playback',name:'Remote Plex playback',from:'Internet / Plex viewers',to:'Media',path:'M1200 116 V200',label:'PLEX ONLY',lx:1212,ly:166,rule:'One explicit public Plex mapping to its internal TCP 32400 service, authenticated Plex accounts, and no additional media administration exposure.',check:'Verify remote playback and scan approved public endpoints to confirm that only intended services are exposed.'},
 {id:'range-logs',name:'Exercise evidence delivery',from:'Range',to:'Infrastructure & Security',path:'M510 455 V334',label:'SCOPED LOG INGEST',lx:524,ly:392,rule:'A dedicated, restricted ingestion path to the appropriate collector. Participant dashboards and Range security data remain separated from Enterprise administration and sensitive records.',check:'Validate event delivery, correct environment attribution and denial of collector administration from the Range.'},
 {id:'exercise',name:'Optional exercise access',from:'Range',to:'Sandbox',path:'M660 519 H720',rule:'Enable only an exercise-specific policy between named participant systems and targets. No standing broad Range-to-Sandbox or reverse trust.',check:'Prove the intended exercise works and unrelated targets and production services remain inaccessible.'},
 {id:'dmz-public',name:'Approved perimeter publishing',from:'Internet',to:'DMZ',path:'M1340 78 H1370 V520 H1340',rule:'Only explicitly approved applications and ports. No automatic publication of new VMs.',check:'Use an external vantage point to verify public reachability and a DMZ vantage point to verify management and storage denial.'}
];
const rolloutStages=[
 {id:'foundation',name:'Recovery & management',zone:'management',sources:['inventory','recovery','arrakis'],deliver:'Inventory dependencies; preserve WG1 access; export protected configurations; establish independent backups and a tested recovery path.',before:'Record working operator sessions and current interface/rule configuration. Identify where each critical VM disk resides.',during:'Check WG1 reachability after every change. Keep the last working path and storage copy intact.',after:'Restore a representative backup and verify a new administrative session from the authorized client.',stop:'Stop immediately on operator access loss, unexpected storage dependencies or an unverified rollback path.'},
 {id:'segmentation',name:'Network boundaries',zone:'management',sources:['inventory','services','coverage'],deliver:'Create named security zones and explicit flow policies in small, reversible batches. Allocate addresses and VLANs only after dependency review.',before:'Approve a source/destination/port matrix, address plan and checkpointed rollback procedure. Capture IPv4 and IPv6 expectations.',during:'Run positive and negative reachability checks for each changed boundary; inspect denial and acceptance logs.',after:'Prove Range, Sandbox, Media and DMZ cannot administer production. Reconfirm WG1 and required service access.',stop:'Revert the batch on unexpected allow, required-service loss, missing audit evidence or management impact.'},
 {id:'visibility',name:'Monitoring coverage',zone:'infrastructure',sources:['coverage','security','services','health'],deliver:'Verify TAP/SPAN and virtual east-west visibility, endpoint enrollment, Enterprise encrypted logs, timestamp consistency and capacity.',before:'Map traffic paths to capture points; identify expected agents and log sources. Define ingestion and packet-loss acceptance thresholds.',during:'Generate explicitly authorized harmless test events and correlate their source, sensor, timestamp and destination.',after:'Demonstrate expected detections and measure capture/ingestion loss under representative peak traffic. Verify retention and disk headroom.',stop:'Do not advance with silent sources, incorrect attribution, unbounded retention or failed peak-load coverage.'},
 {id:'exercises',name:'Range automation',zone:'range',sources:['recovery','traffic','operations','inventory'],deliver:'Package exercise machines, per-user access, baselines, objectives, controlled egress, resource quotas and auto-stop schedules.',before:'Validate licensing, source integrity, known-clean templates and scoped participant permissions.',during:'Run an isolated exercise, exercise negative access cases and validate event ownership in its logging views.',after:'Break a representative lab service, reset the entire exercise and verify functionality plus containment.',stop:'Isolate the exercise on escaped access, shared-state contamination, failed reset or unexpected production impact.'},
 {id:'plex',name:'Plex capacity & exposure',zone:'media',sources:['plex','services','arrakis','pki'],deliver:'Reserve media capacity, validate storage permissions and explicit remote access; benchmark the real 20+ 4K workload.',before:'Establish measured upload capacity, library bitrates, client formats, hardware acceleration and approved public mappings.',during:'Measure Direct Play and transcoding separately; monitor upload, disks, GPU/CPU and Enterprise resource contention.',after:'Verify remote account-based playback, private administration, read-only Plex media access and a tested rollback.',stop:'Withdraw changes on unintended exposure, permission failure, overload or failure to meet the measured service target.'}
];
function rolloutEvidence(stage){
 const report=state.cache.improvements?.architecture_rollout;
 if(stage.id!=='foundation'||!report)return '';
 return '<section class="plan-notice rollout-evidence"><div><strong>Recorded recovery progress · '+esc(clock(report.observed_at))+'</strong><p>'+esc(report.summary)+'</p><ul>'+(Array.isArray(report.verified)?report.verified:[]).map(item=>'<li>'+esc(item)+'</li>').join('')+'</ul><strong>Acceptance still required</strong><ul>'+(Array.isArray(report.remaining)?report.remaining:[]).map(item=>'<li>'+esc(item)+'</li>').join('')+'</ul><p class="count">Recorded evidence, not a live test. '+(state.failures.has('improvements')?'Source refresh failed. ':'')+'No completed stage is inferred from source health.</p><button data-page="records">Read Enterprise record E169 ↗</button></div></section>';
}
function rolloutLabel(stage){return stage.id==='foundation'&&state.cache.improvements?.architecture_rollout?'STARTED · GATE OPEN':'PLANNED'}
function atlasNavigation(){return '<div class="toolbar atlas-tabs" role="group" aria-label="Network atlas views">'+Object.entries({observed:'Observed network',design:'Target architecture',checks:'Security checks',rollout:'Rollout plan'}).map(([id,label])=>'<button data-atlas-view="'+id+'" aria-pressed="'+((state.atlasView||'observed')===id)+'">'+label+'</button>').join('')+'<button id="atlas-expand" aria-pressed="'+(document.body.dataset.atlasExpanded==='true')+'">'+(document.body.dataset.atlasExpanded==='true'?'Exit expanded view':'Expand workspace ⛶')+'</button></div>'}
function atlasView(){
 const tab=state.atlasView||'observed';
 if(tab==='observed')return title('NETWORK INTELLIGENCE','Environment topology','Explore configured segments and machine membership. Traffic analytics will be shown only where measured.')+atlasNavigation()+enterpriseStorageFabric()+mapControls()+topology();
 const header='<div class="headline"><div><span class="eyebrow">NETWORK ARCHITECTURE / DESIGN WORKSPACE</span><h1>'+({design:'Build the next network.',checks:'Prove the boundaries.',rollout:'Change with a way back.'}[tab])+'</h1><p class="lead">Target design · staged rollout authorized · observed configuration remains separate.</p></div><span class="plan-label">PROPOSED / NOT APPLIED</span></div>'+atlasNavigation()+'<div class="plan-notice"><strong>Protected invariant: Mac → Wi-Fi → WG1 → VLAN80</strong><span>Enterprise-wide design. The environment filter applies to the observed view; it does not hide dependencies in this plan. Every rollout stage requires its own recorded security evidence before completion.</span></div>';
 if(tab==='design')return header+planDiagram()+'<div class="plan-bottom"><section><div class="sectionhead"><h2>Seven boundaries, explicit purpose</h2></div>'+planZones.map(z=>'<button class="plan-zone-row" data-plan-zone="'+z.id+'"><strong>'+esc(z.name)+'</strong><span>'+esc(z.subtitle)+'</span><span>Inspect design ↗</span></button>').join('')+'</section><section><div class="sectionhead"><h2>Decisions before implementation</h2></div><div class="prose"><p>Address and VLAN assignments remain unallocated in this proposal. Existing addresses shown in linked service details are observations, not migration destinations.</p><p>Management and storage-data paths are separate responsibilities; an appliance may participate in both. Home, guest and IoT clients stay outside these server-side trust zones.</p><p>Production control, storage, packet capture and Plex capacity need independent failure and resource planning. Use the observed storage-fabric view for installed interfaces, current bond members, switch connections and VLAN evidence. Aggregate throughput depends on verified active members and traffic distribution; one connection is limited by its selected member link.</p></div><button data-atlas-view="checks">Inspect security acceptance checks ↗</button></section></div>';
 if(tab==='checks')return header+'<div class="plan-check-summary"><strong>0 of '+rolloutStages.length+' stage gates accepted in this plan</strong><span>Live observations are supporting context. They do not prove firewall isolation, restore success or external exposure.</span></div>'+rolloutStages.map(stage=>'<section class="plan-check"><div><span class="eyebrow">SECURITY ACCEPTANCE</span><h2>'+esc(stage.name)+'</h2><span class="status warn">'+esc(rolloutLabel(stage)==='PLANNED'?'Evidence required · not assessed':'Partial evidence · gate open')+'</span></div>'+rolloutEvidence(stage)+'<div class="plan-check-columns"><article><h3>Before</h3><p>'+esc(stage.before)+'</p></article><article><h3>During</h3><p>'+esc(stage.during)+'</p></article><article><h3>After</h3><p>'+esc(stage.after)+'</p></article></div><div class="plan-stop"><strong>Stop / rollback trigger</strong><p>'+esc(stage.stop)+'</p></div><div class="toolbar"><button data-plan-stage="'+stage.id+'">Review gate and evidence ↗</button>'+stage.sources.map(key=>'<button data-source="'+key+'">'+esc(sourceNames[key])+' · '+esc(state.failures.has(key)?'Request failed':freshness(sourceValue(key)).label)+'</button>').join('')+'</div></section>').join('');
 return header+'<div class="rollout-track">'+rolloutStages.map((stage,i)=>'<article><div class="rollout-number">0'+(i+1)+'</div><div><span class="eyebrow">'+(i?'DEPENDS ON ACCEPTANCE OF STAGE '+i:'START WITH RECOVERY')+'</span><h2>'+esc(stage.name)+'</h2><p>'+esc(stage.deliver)+'</p><div class="toolbar"><button data-plan-stage="'+stage.id+'">Acceptance & rollback ↗</button><button data-plan-zone="'+stage.zone+'">Inspect target zone ↗</button></div></div><span class="plan-label">'+esc(rolloutLabel(stage))+'</span></article>').join('')+'</div><div class="plan-notice"><strong>No live execution controls in this workspace</strong><span>Rollout is authorized and begins with recovery and management-access checks. See Activity & records for completed work and retained evidence. This view does not directly execute infrastructure changes; green source indicators do not complete a stage.</span></div>';
}
function planDiagram(){
 const flows=planFlows.map(f=>'<g tabindex="0" role="button" data-plan-flow="'+f.id+'" aria-label="Inspect proposed '+esc(f.name)+'"><path class="plan-flow-hit" d="'+f.path+'"/><path class="plan-flow '+(f.id==='operator'?'protected':'')+'" d="'+f.path+'" marker-end="url(#plan-arrow)"/>'+(f.label?'<text class="plan-flow-label" x="'+f.lx+'" y="'+f.ly+'">'+f.label+'</text>':'')+'</g>').join('');
 return '<div class="plan-map" aria-label="Proposed architecture; scroll to explore"><svg viewBox="0 0 1410 650" role="img" aria-label="Proposed seven-zone network architecture"><defs><marker id="plan-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#b1a5df"/></marker></defs><rect width="1410" height="650" fill="transparent"/><g class="plan-origin"><rect x="40" y="40" width="280" height="76" rx="12"/><text x="60" y="72">OPERATOR / MAC</text><text class="plan-small" x="60" y="96">Wi-Fi → WG1 · preserve access</text><rect x="1060" y="40" width="280" height="76" rx="12"/><text x="1080" y="72">INTERNET / VIEWERS</text><text class="plan-small" x="1080" y="96">Explicit published services only</text></g>'+flows+planZones.map((z,i)=>'<g class="plan-node" tabindex="0" role="button" data-plan-zone="'+z.id+'" aria-label="Inspect proposed '+esc(z.name)+'"><rect x="'+z.x+'" y="'+z.y+'" width="280" height="134" rx="12"/><text class="plan-number" x="'+(z.x+20)+'" y="'+(z.y+28)+'">0'+(i+1)+' / PROPOSED ZONE</text><text class="'+(z.id==='infrastructure'?'plan-name-wide':'')+'" x="'+(z.x+20)+'" y="'+(z.y+60)+'">'+esc(z.name)+'</text><text class="plan-small" x="'+(z.x+20)+'" y="'+(z.y+87)+'">'+esc(z.subtitle)+'</text><text class="plan-small" x="'+(z.x+20)+'" y="'+(z.y+114)+'">Boundary · evidence · rollback ↗</text></g>').join('')+'<text class="plan-small" x="40" y="610">Default deny between zones; arrows are proposed exceptions, not observed or applied firewall rules.</text><text class="plan-small" x="40" y="637">Select a zone or connection for scope, intended access and required security checks.</text></svg></div>';
}
function inspectPlan(){
 const selected=state.selected;
 if(selected?.kind==='plan-zone'){
  const z=planZones.find(x=>x.id===selected.id);if(!z)return false;
  const services=(state.cache.services?.services||[]).filter(s=>z.ids.includes(s.id));
  $('#inspector').innerHTML='<span class="eyebrow">PROPOSED ZONE / NOT APPLIED</span><h2>'+esc(z.name)+'</h2><p>'+esc(z.intent)+'</p>'+factsHTML([['Intended boundary',z.boundary],['Security acceptance',z.security],['Rollback requirement',z.rollback]])+'<h3>Related current catalog entries</h3><p class="count">Role references only. These entries have not been moved into the proposed zone; open one for its actual address and observed status.</p>'+serviceEvidenceList(services);return true;
 }
 if(selected?.kind==='plan-flow'){
  const f=planFlows.find(x=>x.id===selected.id);if(!f)return false;
  $('#inspector').innerHTML='<span class="eyebrow">PROPOSED FLOW / NOT A LIVE RULE</span><h2>'+esc(f.name)+'</h2>'+factsHTML([['From',f.from],['To',f.to],['Intended policy',f.rule],['Required verification',f.check]])+'<p>Validate exact endpoints, ports, stateful replies and current dependencies before writing a firewall rule. Unlisted inter-zone access remains denied in the target design.</p>';return true;
 }
 if(selected?.kind==='plan-stage'){
  const s=rolloutStages.find(x=>x.id===selected.id);if(!s)return false;
  $('#inspector').innerHTML='<span class="eyebrow">ROLLOUT GATE / EVIDENCE REQUIRED</span><h2>'+esc(s.name)+'</h2>'+rolloutEvidence(s)+factsHTML([['Deliverable',s.deliver],['Before',s.before],['During',s.during],['After',s.after],['Stop / rollback',s.stop]])+'<h3>Acceptance evidence to record</h3><p>Named operator, change/checkpoint reference, test timestamp and vantage point, expected and actual result, retained evidence location and rollback result. A reviewer must explicitly accept the stage before progression.</p><h3>Supporting current sources</h3>'+s.sources.map(key=>'<button class="source-link" data-source="'+key+'">'+esc(sourceNames[key])+' · '+esc(state.failures.has(key)?'Request failed':freshness(sourceValue(key)).label)+' ↗</button>').join('')+'<p class="count">No stage has been accepted or executed by this planning view.</p>';return true;
 }
 return false;
}
document.addEventListener('click',e=>{const tab=e.target.closest('[data-atlas-view]'),zone=e.target.closest('[data-plan-zone]'),flow=e.target.closest('[data-plan-flow]'),stage=e.target.closest('[data-plan-stage]');if(tab){state.atlasView=tab.dataset.atlasView;state.selected=null;history.replaceState(null,'','#'+({observed:'topology',design:'network-plan',checks:'network-checks',rollout:'network-rollout'}[state.atlasView]));render();$('#workspace').scrollTo(0,0)}if(zone){state.selected={kind:'plan-zone',id:zone.dataset.planZone};inspect()}if(flow){state.selected={kind:'plan-flow',id:flow.dataset.planFlow};inspect()}if(stage){state.selected={kind:'plan-stage',id:stage.dataset.planStage};inspect()}});

let environmentModule=null,environmentLoading=false,environmentError=false,pendingModelFocus=null;
function environmentViewWithoutUpdates(){
 if(!environmentModule){
  if(!environmentLoading&&!environmentError){environmentLoading=true;import('./environment.js?v=assurance-R69.10').then(m=>{environmentModule=m;environmentLoading=false;if(state.page==='operate')render()}).catch(()=>{environmentLoading=false;environmentError=true;if(state.page==='operate')render()})}
  return title('OPERATIONS','Operate','')+empty(environmentError?'The workspace module could not load. Reload this page to retry.':'Loading the environment workspace…');
 }
 if(pendingModelFocus){environmentModule.focus(pendingModelFocus);pendingModelFocus=null;}
 return environmentModule.render(state.failures.has('environment')?{...state.cache.environment,stale:true,_fetch_failed:true}:state.cache.environment,state.scope,()=>{const y=scrollY;render();scrollTo(0,y)},internetUpdatePanel());
}


const navigationGroups=[
 {label:'Explore',items:[['command','Overview'],['topology','Network atlas'],['system-inventory','Systems'],['services','Services'],['availability','Availability']]},
 {label:'Investigate',items:[['security-coverage','Security coverage'],['investigations','Events & investigations'],['/soc/','Security Onion'],['/tools/','Network scans'],['/tools/?network=wifi','Wi-Fi devices']]},
 {label:'Operate',items:[['updates','Updates'],['operate','Environment controls'],['operations','Jobs & recovery'],['/range-exercises/','Range exercises']]},
 {label:'Media',items:[['plex','Plex'],['livetv','Live TV']]},
 {label:'Records',items:[['workqueue','Work queue'],['records','Changes & documentation'],['git-records','Git']]}
];
const navigationLabels={operate:'Environment controls',operations:'Jobs & recovery',investigations:'Events & investigations',records:'Changes & documentation'};
function renderNavigation(){
 const active=state.page==='assets'?(state.assetView==='security'?'security-coverage':'system-inventory'):state.page==='records'&&state.recordView==='git'?'git-records':state.page;
 $('#navigation').innerHTML=navigationGroups.map(g=>'<section class="nav-family"><h2 class="nav-section-title">'+esc(g.label)+'</h2><div class="nav-destinations">'+g.items.map(([route,label])=>'<a class="nav-destination '+(active===route?'active':'')+'" href="'+(route.startsWith('/')?route:'#'+route)+'" '+(active===route?'aria-current="page"':'')+' title="'+esc(label)+'"><span class="nav-icon" aria-hidden="true">'+({command:'◈',topology:'⌘','security-coverage':'◎',plex:'▷',records:'≡'}[route]||'·')+'</span><span class="nav-label">'+esc(label)+'</span></a>').join('')+'</div></section>').join('');
}

function render(){
 state.pending=false;
 document.body.dataset.workspace=state.page;
 const priorGraph=$(".topology"),graphPosition=priorGraph?{left:priorGraph.scrollLeft,top:priorGraph.scrollTop}:null;
 renderNavigation();
 $("#scopes").innerHTML=Object.entries(environments).map(([id,label])=>'<button data-scope="'+id+'" class="'+(state.scope===id?"active":"")+'" aria-pressed="'+(state.scope===id)+'">'+label+'</button>').join("");
 const views={workqueue:workQueueView,updates:updatesView,operate:environmentView,command,livetv:liveTVView,availability:availabilityView,services:servicesView,topology:atlasView,assets,plex:()=>title("MEDIA","Plex","")+mediaView(),investigations,operations:operationsView,records};
 $("#workspace").innerHTML=state.signedIn?views[state.page]():title("PROJECT DAEMON","Network operations, clarified.","Sign in to inspect your infrastructure and its security evidence.")+empty("Protected data is not loaded until your session is authenticated.");
 if(state.signedIn&&state.readOnly){$('#workspace').insertAdjacentHTML('afterbegin','<p class="read-only-notice">Read-only deployment · Operational controls are disabled. Providers and current observations require separate configuration.</p>');for(const b of $('#workspace').querySelectorAll('[data-op],[data-console],[data-terminal],[data-reset-review],[data-plex-cleanup],[data-queue-edit],#queue-add'))b.disabled=true;}
 if(graphPosition&&$(".topology")){$(".topology").scrollLeft=graphPosition.left;$(".topology").scrollTop=graphPosition.top;}
 inspect();$("#session").textContent=state.signedIn?"Sign out":"Sign in";
 syncPageStatus();
}
function canRender(){return !state.mapDragging&&!document.querySelector("dialog[open],details[open],[role=menu]:not([hidden]),[aria-haspopup][aria-expanded=true],#workspace button:hover,#workspace a:hover,#navigation a:hover,#workspace :active")&&!["INPUT","SELECT","TEXTAREA"].includes(document.activeElement?.tagName)&&!(document.getSelection?.()?.type==="Range")}
function flushPendingRender(){if(state.pending&&canRender()){state.pending=false;const y=scrollY,top=$("#workspace").scrollTop;render();$("#workspace").scrollTop=top;scrollTo(0,y)}}
const loadedViews=new Set(),fetchedAt=new Map();
state.authEpoch=0;
function viewKey(){return [state.page,state.assetView,state.stream,state.operationView,state.recordView,state.atlasView].join(':')}
function neededSources(){
 const sets={
  workqueue:["workQueue"],
  updates:["improvements"],
  operate:["environment","improvements"],
  command:['improvements','protonEgress','bandwidth','bandwidthActivity','inventory','services','security','coverage','operations','environment','mediaPipeline','wazuh'],
  services:['services'],availability:['services','inventory'],
  plex:['plex','plexHealth','mediaPipeline','services'],livetv:['mediaPipeline','plexHealth'],
  topology:['inventory','services','coverage','security','caladanNetwork','improvements'],
  records:['enterprise','improvements'],operations:['inventory','services','operations','recovery','traffic','improvements','functional','restoreAssurance'],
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
function syncPageStatus(){
 const result=state.signedIn?pageDataStatus({signedIn:true,loading:state.loading,pending:state.pending,keys:neededSources(),failed:[...state.failures],loaded:[...fetchedAt.keys()],version:PHOENIX_UI_VERSION}):pageDataStatus({signedIn:false});
 $('#source-status').textContent=result.label;$('#source-status').dataset.state=result.kind;
}

async function load(options={}){
 if(!state.signedIn)return;
 if(state.loading){state.reloadRequested=true;return}
 const key=viewKey(),epoch=state.authEpoch,keys=neededSources().filter(k=>!options.reuse||!state.cache[k]||state.failures.has(k)||Date.now()-(fetchedAt.get(k)||0)>10000);
 if(!keys.length)return;
 state.loading=true;$('#refresh').disabled=true;syncPageStatus();
 // Bound concurrent connections; load only the current workspace's sources.
 let next=0,overviewPainted=false;const started=Date.now();
 await Promise.all(Array.from({length:Math.min(4,keys.length)},async()=>{
  while(next<keys.length&&state.signedIn&&epoch===state.authEpoch){
   const source=keys[next++];
   try{const data=await request(endpoints[source]);if(!state.signedIn||epoch!==state.authEpoch)return;state.cache[source]=data;fetchedAt.set(source,Date.now());state.failures.delete(source);if(!overviewPainted&&key===viewKey()&&state.page==='command'&&!loadedViews.has(key)&&['protonEgress','bandwidth','inventory','services'].every(k=>(fetchedAt.get(k)||0)>=started)&&!document.querySelector('dialog[open],details[open]')&&!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement?.tagName)){overviewPainted=true;render();$('#connection').textContent='Loading activity and security details…'}}
   catch(error){if(epoch!==state.authEpoch)return;state.failures.add(source);if(error instanceof SessionExpired){state.signedIn=false;state.authEpoch++;return}}
  }
 }));
 if(state.page==='operate'&&environmentModule?.refreshTrafficEvidence)environmentModule.refreshTrafficEvidence(state.failures.has('environment')?{...state.cache.environment,stale:true,_fetch_failed:true}:state.cache.environment);
 const observedWAN=state.cache.shodan?.public_ip;if(observedWAN&&(state.shodanIP===undefined||state.shodanIP===state.shodanOwnIP))state.shodanIP=observedWAN;state.shodanOwnIP=observedWAN||state.shodanOwnIP;
 state.loading=false;$('#refresh').disabled=false;
 if(!state.signedIn){state.cache={};fetchedAt.clear();loadedViews.clear();findingDetails.clear();state.findingEvent=null;state.selected=null;state.openRecords.clear();render();showLogin();return}
 $('#connection').textContent=neededSources().some(k=>state.failures.has(k))?'Some page data is unavailable':'Authenticated · page updated';
 if(state.contextPending&&keys.includes('inventory')&&!document.querySelector('dialog[open]')){inspect();state.contextPending=false;}
 const first=!loadedViews.has(key)&&key===viewKey();
 const firstReady=first&&!state.mapDragging&&!document.querySelector('dialog[open],details[open]')&&!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement?.tagName);
 if(canRender()||firstReady){const y=$('#workspace').scrollTop;render();$('#workspace').scrollTop=y;loadedViews.add(key);state.pending=false}else state.pending=true;
 $('#connection').textContent=neededSources().some(k=>state.failures.has(k))?'Some page data is unavailable':state.pending?'New data available · View kept open':'Authenticated · page updated';
 syncPageStatus();
 if(state.reloadRequested||key!==viewKey()){state.reloadRequested=false;queueMicrotask(()=>load({reuse:true}))}
}
function loadWorkspaceSoon(){setTimeout(()=>load({reuse:true}),0)}
document.addEventListener('click',e=>{if(e.target.closest('[data-source-workspace],[data-page],[data-asset-view],[data-stream],[data-operation-view],[data-record-view],[data-atlas-view],[data-source],[data-machine],[data-service],[data-job],#source-status'))loadWorkspaceSoon()});
window.addEventListener('hashchange',loadWorkspaceSoon);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&state.signedIn&&!state.refreshPaused)load({reuse:true})});

function navigate(page){if(!Object.hasOwn(pages,page))return;state.page=page;state.pageIndex=0;state.search="";state.selected=null;location.hash=page;render();$("#workspace").scrollTo(0,0);scrollTo(0,0);$("#workspace").focus({preventScroll:true})}
function showLogin(){if(!$("#login").open)$("#login").showModal();$("#password").focus()}
function find(){
 const term=$("#find-input").value.toLowerCase();const items=[...Object.entries(pages).map(([id,name])=>({name,type:"page",id})),...machines().map(g=>({name:g.name,type:"machine",id:g.vmid})),...(state.cache.services?.services||[]).map(s=>({name:s.name+" · "+s.host,type:"service",id:s.id}))].filter(x=>String(x.name).toLowerCase().includes(term)).slice(0,30);
 $("#find-results").innerHTML=items.map(x=>'<button data-'+x.type+'="'+esc(x.id)+'">'+esc(x.name)+' <small class="quiet">'+esc(x.type)+'</small></button>').join("")||empty("No matching workspace or machine.");
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-page],[data-scope],[data-machine],[data-service],[data-job],[data-finding],[data-pager]");if(!b)return;
 if(b.dataset.page){$("#finder").close();navigate(b.dataset.page)}
 if(b.dataset.scope){setEnvironment(b.dataset.scope)}
 if(b.dataset.machine){$("#finder").close();state.selected={kind:"machine",id:b.dataset.machine};state.contextPending=true;inspect()}
 if(b.dataset.job){state.selected={kind:"job",id:b.dataset.job};inspect()}
 if(b.dataset.service){$("#finder").close();state.selected={kind:"service",id:b.dataset.service};inspect()}
 if(b.dataset.finding){state.selected={kind:"finding",id:b.dataset.finding};inspect();loadFinding(b.dataset.finding)}
 if(b.dataset.pager){state.pageIndex=Math.max(0,state.pageIndex+Number(b.dataset.pager));render()}
});
document.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();$("#finder").showModal();$("#find-input").focus();find()}if(["Enter"," "].includes(e.key)&&e.target.matches("svg [role=button]")){e.preventDefault();e.target.dispatchEvent(new MouseEvent("click",{bubbles:true}))}});
document.addEventListener("input",e=>{if(e.target.id==="asset-search"){state.search=e.target.value;state.pageIndex=0;const pos=e.target.selectionStart;render();$("#asset-search").focus();$("#asset-search").setSelectionRange(pos,pos)}});
document.addEventListener("focusout",()=>setTimeout(flushPendingRender,0));document.addEventListener("toggle",()=>setTimeout(flushPendingRender,0),true);document.addEventListener("pointermove",()=>{if(state.pending)flushPendingRender()},{passive:true});$("#workspace").addEventListener("pointerleave",()=>setTimeout(flushPendingRender,0));$("#navigation").addEventListener("pointerleave",()=>setTimeout(flushPendingRender,0));
$("#search-open").onclick=()=>{$("#finder").showModal();$("#find-input").focus();find()};$("#find-input").oninput=find;$("#refresh").onclick=load;
$("#session").onclick=async()=>{if(!state.signedIn)return showLogin();try{await request("logout",{method:"POST",headers:{"X-Phoenix-Operation":"1"}});state.signedIn=false;state.authEpoch++;state.cache={};findingDetails.clear();state.findingEvent=null;state.selected=null;render();showLogin()}catch(e){$("#connection").textContent=e.message}};
$("#login-form").onsubmit=async e=>{e.preventDefault();const pw=$("#password");try{await request("login",{method:"POST",headers:{"Content-Type":"application/json","X-Phoenix-Operation":"1"},body:JSON.stringify({username:"admin",password:pw.value})});pw.value="";$("#login-error").textContent="";state.signedIn=true;state.authEpoch++;loadedViews.clear();$("#login").close();await load()}catch(error){pw.value="";$("#login-error").textContent=error.message||"Sign-in failed. Reload and try again."}};
window.addEventListener("hashchange",()=>{applyLocation();render();$("#workspace").scrollTo(0,0);scrollTo(0,0)});
function tick(){$("#clock").textContent=new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",hour:"2-digit",minute:"2-digit",second:"2-digit",timeZoneName:"short"}).format(new Date())}
applyLocation();render();tick();setInterval(tick,1000);setInterval(()=>{if(!state.refreshPaused&&!document.hidden)load();else request("session").then(x=>{if(!x.authenticated){state.signedIn=false;state.authEpoch++;state.cache={};findingDetails.clear();state.selected=null;render();showLogin()}}).catch(()=>{$("#connection").textContent="Session verification unavailable"})},15000);
request("session").then(async x=>{state.readOnly=x.actions_enabled===false;state.signedIn=!!x.authenticated;if(state.signedIn)await load();else showLogin()}).catch(()=>{$("#connection").textContent="Control plane unavailable";showLogin()});

document.addEventListener("click",e=>{const b=e.target.closest("[data-zoom]");if(!b)return;const svg=$(".topology svg"),before=state.graphScale||(svg?svg.getBoundingClientRect().width/svg.viewBox.baseVal.width:1);state.graphScale=b.dataset.zoom==="fit"?null:Math.min(3,Math.max(.2,before+(b.dataset.zoom==="in"?.2:-.2)));render()});


const resetActions={"sandbox-targets":"reset_sandbox_targets","range-full":"reset_range_environment"};
function resetAllowed(g,recovery=state.cache.recovery,ops=state.cache.operations,inventory=state.cache.inventory){
 const action=resetActions[g?.id],zone=g?.id==="sandbox-targets"?"sandbox":"range";
 return !!(action&&g.available&&g.ready&&g.baseline&&g.default_after_reset==="stopped"&&freshness(recovery,180).kind==="good"&&freshness(inventory,180).kind==="good"&&freshness(ops,180).kind==="good"&&ops.execution_enabled&&ops.actions?.some(a=>a.id===action&&a.available)&&recovery.safety?.enterprise_targets_allowed===false&&recovery.safety?.force_stop===false&&g.targets?.length&&g.targets.every(t=>{const machine=inventory.guests?.find(m=>Number(m.vmid)===Number(t.vmid));return t.identity_verified&&t.baseline_verified&&machine&&machine.name===t.name&&group(machine).includes(zone)&&![100,500,501,520,521,522,523,524,526,540].includes(Number(t.vmid));}));
}
function resetFingerprint(g){return JSON.stringify([g.id,g.baseline,g.version,g.default_after_reset,g.targets.map(t=>[Number(t.vmid),t.name,t.archive||t.baseline||"",t.power]).sort((a,b)=>a[0]-b[0])]);}
function reviewReset(id){
 const g=state.cache.recovery?.groups?.find(x=>x.id===id);if(!resetAllowed(g))return;
 const fingerprint=resetFingerprint(g),phrase=id==="sandbox-targets"?"RESET SANDBOX":"RESET RANGE";
 operationDialog.innerHTML='<form id="reset-form"><span class="eyebrow">BASELINE RESTORE REVIEW</span><h2>'+esc(g.name)+'</h2><div class="notice">This discards changes since '+esc(g.baseline)+'. Review every listed machine before submitting.</div><ol>'+g.targets.map(t=>'<li>'+esc(t.name)+' · '+esc(t.power)+'</li>').join("")+'</ol><p><strong>Preserved:</strong> '+esc((g.excluded||[]).join(", ")||"See controller policy")+'</p><p>'+esc(g.exclusion_reason||"")+'</p><p>Graceful shutdown only. The controller revalidates the baseline and network boundaries. Restored targets remain powered off.</p><label>Type '+phrase+'<input id="reset-phrase" autocomplete="off" required></label><p id="reset-error" role="alert"></p><div class="toolbar"><button type="button" id="reset-cancel">Cancel</button><button type="submit" id="reset-submit" class="primary" disabled>Restore reviewed baseline</button></div></form>';
 operationDialog.showModal();$("#reset-phrase").focus();$("#reset-phrase").oninput=()=>$("#reset-submit").disabled=$("#reset-phrase").value!==phrase||operationBusy;
 $("#reset-cancel").onclick=()=>{if(!operationBusy)operationDialog.close()};
 $("#reset-form").onsubmit=async e=>{e.preventDefault();if(operationBusy||$("#reset-phrase").value!==phrase)return;operationBusy=true;$("#reset-submit").disabled=true;$("#reset-cancel").disabled=true;
  try{const [r,o,i]=await Promise.all([request("lab-recovery"),request("operations"),request("inventory")]),current=r.groups?.find(x=>x.id===id);
   if(!resetAllowed(current,r,o,i)||resetFingerprint(current)!==fingerprint)throw Error("Baseline, targets, power state or readiness changed. Close and review the current group again.");
   await request("operations",{method:"POST",headers:{"Content-Type":"application/json","X-Phoenix-Operation":"1"},body:JSON.stringify({action:resetActions[id]})});operationBusy=false;operationDialog.close();state.operationView="history";navigate("operations");await load();$("#connection").textContent="Baseline restore requested · verify completion in action history";
  }catch(error){$("#reset-error").textContent=error.message}finally{operationBusy=false;if($("#reset-submit"))$("#reset-submit").disabled=$("#reset-phrase").value!==phrase;if($("#reset-cancel"))$("#reset-cancel").disabled=false;}
 };
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-reset-review]");if(b&&!b.disabled)reviewReset(b.dataset.resetReview)});

document.addEventListener("click",e=>{const b=e.target.closest("[data-record-view]");if(b){state.recordView=b.dataset.recordView;render();scrollTo(0,0)}});

const findingDetails=new Map(),findingPending=new Set();
async function loadFinding(id){
 if(!/^secpat-[a-f0-9]{16}$/.test(id)||findingPending.has(id))return;
 findingPending.add(id);if(state.selected?.id===id)inspectFinding(id);
 try{const data=await request("security/alert-detail?pattern_id="+encodeURIComponent(id));if(state.signedIn)findingDetails.set(id,{data,at:Date.now()})}catch(error){findingDetails.set(id,{error:error instanceof SessionExpired?"Session expired. Sign in again.":"Structured evidence is currently unavailable. Source summary remains visible."})}
 finally{findingPending.delete(id);if(state.signedIn&&state.selected?.kind==="finding"&&state.selected.id===id)inspectFinding(id)}
}
function inspectFinding(id){
 const f=state.cache.security?.operator_focus?.find(x=>String(x.pattern_id||x.title)===id),cached=findingDetails.get(id),d=cached?.data;
 if(!f){$("#inspector").innerHTML=empty("The selected finding is absent from the current source.");return;}
 const events=d?.events||[],selected=events.find(e=>e.event_id===state.findingEvent)||events[0];
 let content='<span class="eyebrow">INVESTIGATION CONTEXT</span><h2>'+esc(f.title)+'</h2><p>'+esc(f.summary||f.interpretation)+'</p><div class="inspector-value">'+count(f.detection_count)+'</div><p>Reported detections · '+esc(f.confidence_level||"Unknown")+' confidence</p><p class="count">A rule match is not proof of compromise.</p>';
 if(findingPending.has(id))content+='<p role="status">Loading structured evidence…</p>';
 if(cached?.error)content+='<p class="notice">'+esc(cached.error)+'</p>';
 if(d){content+='<h3>Linked evidence</h3><p>'+events.length+' available observations of '+count(d.referenced_events)+' references · source '+clock(d.source_generated_at)+'</p><p class="count">'+esc(d.lookup?.scope||'Indexed structured observations')+'</p>'+(d.lookup?.stale||d.lookup?.available===false?'<p class="notice">The evidence index is stale or unavailable. Retained observations may be shown.</p>':'')+(d.unavailable_references?'<p class="count">'+count(d.unavailable_references)+' references are outside the currently available lookup.</p>':'')+'<select id="finding-event" aria-label="Choose linked observation" '+(!events.length?'disabled':'')+'>'+(events.length?events.map((e,i)=>'<option value="'+esc(e.event_id)+'" '+(e===selected?'selected':'')+'>'+esc(clock(e.timestamp))+' · observation '+(i+1)+'</option>').join(""):'<option>No linked observations available</option>')+'</select>'+(!events.length?'<p role="status">No indexed observations are available for this finding. Refresh evidence or review source collection and retention.</p>':'');
 if(selected){const e=selected,source=e.source_context||{},dest=e.destination_context||{},event=e.event_context||{},host=e.endpoint_context||{};
 content+='<p>'+esc(e.explanation||"No interpretation supplied")+'</p>'+[["Observed",clock(e.timestamp)],["Reporting sensor",e.reporting_sensor],["Source",source.ip],["Source port",source.port],["Destination",dest.ip],["Destination port",dest.port],["Attributed host",host.name||host.hostname],["Sensor action",e.sensor_action],["Recorded outcome",event.outcome],["Response action",e.response_action||"None recorded"],["Evidence retrieval",clock(e.evidence_retrieved_at)]].map(([label,v])=>'<div class="event-fact"><span class="eyebrow">'+label+'</span><p>'+esc(v??"Not recorded")+'</p></div>').join("");
 if(e.protocol_context?.dns?.question?.name)content+='<div class="event-fact"><span class="eyebrow">DNS question</span><p>'+esc(e.protocol_context.dns.question.name)+'</p></div>';
 }
 }
 content+='<p><button data-reload-finding="'+esc(id)+'" '+(findingPending.has(id)?'disabled':'')+'>Refresh evidence</button></p>';$("#inspector").innerHTML=content;
}
document.addEventListener("change",e=>{if(e.target.id==="finding-event"){state.findingEvent=e.target.value;inspectFinding(state.selected.id)}});
document.addEventListener("click",e=>{const b=e.target.closest("[data-reload-finding]");if(b)loadFinding(b.dataset.reloadFinding)});

document.addEventListener("click",e=>{
 const layer=e.target.closest("[data-map-layer]");
 if(layer){state.mapLayer=layer.dataset.mapLayer;render()}
 if(e.target.closest("#map-power")){state.mapOnlyRunning=!state.mapOnlyRunning;render()}
 if(e.target.closest("#map-labels")){state.mapLabels=!state.mapLabels;render()}
 if(e.target.closest("#map-pause")){state.refreshPaused=!state.refreshPaused;render()}
 if(e.target.closest("#context-close")){state.selected=null;inspect()}
 if(e.target.closest("#map-fullscreen")){const action=document.fullscreenElement?document.exitFullscreen():$(".app").requestFullscreen();action?.catch(()=>{$("#connection").textContent="Full-screen mode is unavailable in this browser"})}
 if(e.target.closest("[data-machine]"))for(const node of document.querySelectorAll(".scene-machine"))node.classList.toggle("selected",node.dataset.machine===state.selected?.id);
});
document.addEventListener("input",e=>{if(e.target.id==="map-search"){state.mapSearch=e.target.value;const pos=e.target.selectionStart;render();const input=$("#map-search");input.focus();try{input.setSelectionRange(pos,pos)}catch{}}});
let mapDrag=null;
document.addEventListener("pointerdown",e=>{const surface=e.target.closest(".cinematic-map");if(!surface||e.button!==0||e.target.closest("[role=button]"))return;mapDrag={surface,x:e.clientX,y:e.clientY,left:surface.scrollLeft,top:surface.scrollTop};state.mapDragging=true;surface.setPointerCapture(e.pointerId);surface.classList.add("dragging")});
document.addEventListener("pointermove",e=>{if(!mapDrag)return;mapDrag.surface.scrollLeft=mapDrag.left-(e.clientX-mapDrag.x);mapDrag.surface.scrollTop=mapDrag.top-(e.clientY-mapDrag.y)});
function endMapDrag(){if(mapDrag)mapDrag.surface.classList.remove("dragging");mapDrag=null;state.mapDragging=false}
document.addEventListener("pointerup",endMapDrag);document.addEventListener("pointercancel",endMapDrag);
document.addEventListener("wheel",e=>{const surface=e.target.closest(".cinematic-map");if(!surface||!e.ctrlKey)return;e.preventDefault();const before=state.graphScale||1,next=Math.min(2.5,Math.max(.35,before*Math.exp(-e.deltaY*.003))),box=surface.getBoundingClientRect(),x=e.clientX-box.left,y=e.clientY-box.top,left=surface.scrollLeft,top=surface.scrollTop;state.graphScale=next;render();const after=$(".cinematic-map");after.scrollLeft=(left+x)*next/before-x;after.scrollTop=(top+y)*next/before-y},{passive:false});

function machineContext(g){
 const ips=new Set([...(g.addresses||[]),...(g.configured_addresses||[])]),events=sampledTelemetry().filter(({t})=>ips.has(t.source_ip)||ips.has(t.destination_ip)),services=machineServices(g),used=Number(g.mem),total=Number(g.maxmem),ratio=total>0&&Number.isFinite(used)?Math.min(100,used/total*100):null;
 return '<span class="eyebrow">MACHINE CONTEXT / LIVE INVENTORY</span><h2 style="margin-top:12px">'+esc(g.name)+'</h2>'+status(g.status,g.status==="running"?"good":"")+'<p>'+esc(group(g).map(k=>environments[k]||k).join(" / "))+'</p><div class="machine-meter"><strong>'+(Number.isFinite(used)?bytes(used):"Not reported")+'</strong><span>Host-reported memory / '+bytes(total)+' allocated</span><div class="capacity-track"><i style="width:'+(ratio??0)+'%"></i></div></div><div class="machine-facts">'+[["Allocated CPUs",g.maxcpu],["Uptime",g.status==="running"&&g.uptime!=null?Math.floor(Number(g.uptime)/3600)+" hours":"Not running"],["Guest agent",g.agent_state],["Observed addresses",(g.addresses||[]).join(", ")||"No current address"],["Configured addresses",(g.configured_addresses||[]).join(", ")||"No static address recorded"],["Network attachments",(g.interfaces||[]).map(n=>(n.bridge||"?")+" / VLAN "+(n.vlan||"untagged")).join(" · ")],["Inventory observed",clock(state.cache.inventory?.observed_at)]].map(([k,v])=>'<div class="event-fact"><span class="eyebrow">'+k+'</span><p>'+esc(v??"Not reported")+'</p></div>').join("")+'</div><p><a class="console-launch" href="/tools/?vmid='+encodeURIComponent(g.vmid)+'">Inspect with Nmap ↗</a></p><p><a class="console-launch" href="/console?vmid='+encodeURIComponent(g.vmid)+'&name='+encodeURIComponent(g.name)+'" target="_blank" rel="noopener noreferrer">Open full console ↗</a></p>'+actionControls(g)+'<h3 style="margin-top:26px">Managed services · '+services.length+'</h3>'+services.map(s=>'<div class="source"><button class="linkbutton" data-service="'+esc(s.id)+'">'+esc(s.name)+'</button>'+status(s.reachable===true?"Reachable":s.reachable===false?"Unreachable":"Unverified",s.reachable===true?"good":"warn")+'</div>').join("")+'<h3 style="margin-top:26px">Related telemetry · '+events.length+' sampled records</h3>'+(events.length?events.slice(0,6).map(({id,t})=>'<div class="asset-signal"><button class="linkbutton" data-scene-event="'+esc(id)+'">'+esc(eventTitle(t))+'</button><p>'+esc(t.summary||[t.source_ip,t.destination_ip].filter(Boolean).join(" → "))+'</p><time>'+clock(t.event_time)+'</time></div>').join(""):empty("No matching record in the loaded sample. Missing events do not establish inactivity."));
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-scene-event]");if(!b)return;const r=sampledTelemetry().find(x=>x.id===b.dataset.sceneEvent);if(!r)return;state.stream=Object.hasOwn(streams,r.t.kind)?r.t.kind:"firewall";state.eventSearch="";state.scope="all";state.selected={kind:"event",id:r.id};inspect()});

document.addEventListener("click",e=>{const trace=e.target.closest("[data-trace]"),lens=e.target.closest("[data-lens]"),windowButton=e.target.closest("[data-time-window]"),bin=e.target.closest("[data-time-bin]");if(trace){state.traceId=trace.dataset.trace;render()}if(lens){state.lens=lens.dataset.lens;render()}if(windowButton){state.windowMinutes=Number(windowButton.dataset.timeWindow);render()}if(bin){state.windowOffset=Number(bin.dataset.timeBin)*60;state.windowMinutes=60;render()}if(e.target.closest("#trace-reset")){state.traceId=null;render()}});
document.addEventListener("change",e=>{if(e.target.id==="trace-time"){state.windowOffset=Number(e.target.value);render();$("#trace-time")?.focus()}});

// Mission Control shell interactions.
document.addEventListener("click",e=>{const env=e.target.closest('[data-environment]');if(env){setEnvironment(env.dataset.environment)}if(e.target.closest('#sidebar-toggle')){const collapsed=document.body.dataset.sidebar!=='collapsed';document.body.dataset.sidebar=collapsed?'collapsed':'expanded';$("#sidebar-toggle").setAttribute('aria-expanded',String(!collapsed));$("#sidebar-toggle").setAttribute('aria-label',collapsed?'Expand sidebar':'Collapse sidebar');try{localStorage.setItem('phoenix-sidebar',collapsed?'collapsed':'expanded')}catch{}}});
document.addEventListener("input",e=>{if(e.target.id==='service-search'){state.serviceSearch=e.target.value.toLowerCase();const pos=e.target.selectionStart;render();$("#service-search").focus();$("#service-search").setSelectionRange(pos,pos)}});
try{if(localStorage.getItem('phoenix-sidebar')==='collapsed'){$('#sidebar-toggle').click()}}catch{}

document.addEventListener("click",e=>{if(e.target.closest("#source-status")&&state.signedIn){state.selected={kind:"sources"};inspect()}});

function toggleAtlasExpansion(force){const expanded=force??document.body.dataset.atlasExpanded!=='true';document.body.dataset.atlasExpanded=String(expanded);render();$('#atlas-expand')?.focus()}
document.addEventListener('click',e=>{if(e.target.closest('#atlas-expand'))toggleAtlasExpansion()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.dataset.atlasExpanded==='true'&&!document.querySelector('dialog[open]')){toggleAtlasExpansion(false)}});

document.addEventListener('click',e=>{const b=e.target.closest('[data-open-model]');if(!b||!/^vm:\d+$/.test(b.dataset.openModel))return;if(operationBusy)return;operationDialog.close();pendingModelFocus=b.dataset.openModel;navigate('operate');loadWorkspaceSoon();});

function operationAttribution(job){
 const a=job.request_context;
 if(!a)return '<p>Requester attribution was not recorded for this older operation.</p>';
 return '<section class="inspector-section"><h3>Request origin</h3><p>Shared dashboard administrator · connection from '+esc(a.source_ip)+'</p><p>Request ID: '+esc(a.request_id)+'</p><p>This identifies the authenticated shared session, not an individual person. The address is the connecting peer and may be a proxy.</p></section>';
}

document.addEventListener('click',e=>{if(e.target.closest('[data-overview-recovery]')){state.operationView='recovery';navigate('operations');loadWorkspaceSoon()}});
function securityCoverageView(){
 const d=state.cache.wazuh||{},c=d.endpoint_coverage||{},n=d.network_coverage||{},fresh=d.available===true&&c.available===true&&freshness(d,180).kind==='good',networkFresh=n.available===true&&freshness(n,180).kind==='good';
 const agents=c.agents||[],sources=n.sources||[],alerts=c.recent_alerts||[],rows=new Map();
 const norm=s=>String(s||'').toLowerCase().split('.')[0].replace(/^daemon-/,'').replace(/[^a-z0-9]/g,'').replace(/^phoenix$/,'ctrl01');
 for(const g of machines().filter(g=>!g.template&&group(g).includes('enterprise')))rows.set(norm(g.name),{name:g.name,guest:g,addresses:[...(g.addresses||[]),...(g.configured_addresses||[])]});
 for(const a of agents){const key=norm(a.name);let row=[...rows.values()].find(r=>r.addresses.includes(a.address))||rows.get(key);if(!row){row={name:a.name,addresses:[a.address]};rows.set(key,row)}row.agent=a;}
 for(const s of sources){const key=norm(s.name);let row=[...rows.values()].find(r=>r.addresses.includes(s.address))||rows.get(key);if(!row){row={name:s.name,addresses:[s.address]};rows.set(key,row)}row.source=s;}
 const list=[...rows.values()].filter(r=>(!state.contextSystem||norm(r.name)===norm(state.contextSystem))&&(!state.coverageSearch||r.name.toLowerCase().includes(state.coverageSearch.toLowerCase()))).sort((a,b)=>a.name.localeCompare(b.name));
 const body=list.map(r=>{const a=r.agent,s=r.source,l=a?.log_collection,iv=a?.inventory,policies=a?.assessments||[],recent=alerts.filter(x=>a?x.agent_id===a.id:s&&String(x.location||'').startsWith(s.source_directory+'/')),active=fresh&&a?.status?.startsWith('Active');
 const connection=r.guest?.status==='stopped'?'Offline · live reporting not expected':!fresh?'Unverified / stale':a?a.status:s?'Agentless · through LOG':'Not registered';
 const logText=a?(l?.available?count(l.interval_events)+' events in last interval · '+count(l.events)+' since collector start':'Collection counters unavailable'):s?(networkFresh?count(s.interval_events)+' events in last interval · '+count(s.watched_files)+' files watched':'Source counters stale'):'No collection evidence';
 const dropped=a?l?.interval_drops:s?.interval_drops;const historicalDrops=a?l?.drops:s?.collector_drops;
 const policyText=policies.length?Math.min(...policies.map(p=>Number(p.score)))+'% lowest score · '+policies.reduce((n,p)=>n+Number(p.failed||0),0)+' failed checks':a?'No policy result reported':'Not available for agentless forwarding';
 const invText=iv?.available?count(iv.package_count)+' collected · '+(iv.index_available===true?count(iv.indexed_package_count)+' indexed · '+(iv.index_count_match===true?'counts agree':iv.index_count_match===false?'MISMATCH — review inventory delivery':'comparison unavailable'):'index evidence unavailable')+' · '+(iv.last_sync_at?'last sync '+clock(iv.last_sync_at)+(iv.sync_healthy?'':' · stale / needs review'):'Sync freshness unavailable'):a?'Inventory unavailable':'Not provided by forwarded syslog';
 const recovery=d.coverage_remediation?.hosts?.find(x=>norm(x.name)===norm(r.name)),recoveryFresh=d.coverage_remediation?.available&&freshness(d.coverage_remediation,1200).kind==='good';
 const recoveryHTML=recovery?'<p>Automated coverage check: '+esc(recoveryFresh?recovery.state:'Stale')+' · '+esc(clock(recovery.observed_at))+'</p><p>'+esc(recovery.reason)+'</p>'+(Array.isArray(recovery.actions)?recovery.actions:[]).slice(-5).reverse().map(x=>'<p>Recovery '+esc(clock(x.at))+' · '+esc(x.action)+' · '+esc(x.result)+'</p>').join(''):'<p>Automatic agent repair is not enabled for this system. Monitoring remains separate.</p>';
 const assessment=d.vulnerability_assessment,scan=assessment?.hosts?.find(x=>norm(x.name)===norm(r.name)),scanFresh=assessment?.available&&freshness(assessment,108000).kind==='good'&&scan?.state==='assessed';
 const vulnerabilityHTML='<h3>Scheduled vulnerability assessment</h3>'+(scanFresh?'<p>'+count(scan.finding_count)+' package matches · '+count(scan.unique_cves)+' distinct advisories · '+count(scan.fix_available)+' with a published fixed version.</p><p>Assessed '+esc(clock(scan.observed_at))+' · Running kernel '+esc(scan.running_kernel)+'</p><p>'+(scan.new_findings===null?'First baseline':count(scan.new_findings)+' new matches · '+count(scan.no_longer_matched)+' no longer matched')+'</p>'+table(['Advisory','Package','Installed','Fixed','Severity'],(scan.examples||[]).map(x=>'<tr><td>'+esc(x.VulnerabilityID)+'</td><td>'+esc(x.PkgName)+'</td><td>'+esc(x.InstalledVersion)+'</td><td>'+esc(x.FixedVersion||'Not published')+'</td><td>'+esc(x.Severity)+'</td></tr>'))+'<p>Up to 20 prioritized matches shown. '+esc(scan.interpretation)+'</p>':'<p>'+esc(scan?'Assessment failed or stale; do not treat this as a clean result.':'This system is outside the scheduled OS-package scanner scope; vendor-specific review remains separate.')+'</p>');
 const details='<details><summary>Evidence & gaps</summary><p>Observed: '+esc(clock(c.observed_at))+'</p><p>Collection: '+esc(logText)+'</p><p>Drops in the latest interval: '+esc(dropped??'Unknown')+' · cumulative since collector start: '+esc(historicalDrops??'Unknown')+'</p>'+(s?'<p>Source log arrived at LOG: '+esc(clock(s.last_log_at))+' · '+esc(s.route)+'</p>':'')+'<p>Inventory: '+esc(invText)+'</p><p>Package index checked: '+esc(clock(iv?.index_observed_at))+' · Equal counts do not prove identical package contents.</p>'+policies.map(p=>'<p>'+esc(p.policy)+' · '+esc(p.passed)+' passed / '+esc(p.failed)+' failed / '+esc(p.invalid)+' not applicable · assessed '+esc(clock(p.ended_at))+'</p>').join('')+'<p>Recent matching alerts in bounded sample: '+recent.length+'</p>'+recent.slice(0,5).map(x=>'<p>'+esc(clock(x.timestamp))+' · Rule '+esc(x.rule_id)+' · Level '+esc(x.level)+' · '+esc(x.description)+'</p>').join('')+recoveryHTML+vulnerabilityHTML+'<p>Agent connectivity, collected logs, indexed alerts and policy assessment are separate evidence. No alert in this sample does not mean no logs arrived. A policy score is not a certification of security.</p></details>';
 const indexed=d.index_coverage,hit=a?indexed?.agents?.find(x=>x.id===a.id):indexed?.sources?.find(x=>x.name===s?.name),indexFresh=indexed?.available&&freshness(indexed,600).kind==='good';
 const indexText=!a&&!s?'No source mapping':!indexFresh?'Index evidence unavailable':hit?count(hit.alerts)+' alerts / 24h':'No indexed alerts / 24h';
 return '<tr><td><strong>'+esc(r.name)+'</strong><br><small>'+esc(r.guest?.status||'Infrastructure')+'</small></td><td>'+status(connection,active?'good':s&&networkFresh?'':'warn')+'<br><small>'+esc(a?'Native agent → Enterprise Wazuh (WAZUH-01)':s?'Via LOG-01 → Enterprise Wazuh (WAZUH-01)':'Reporting destination unverified')+'</small></td><td>'+esc(logText)+(dropped>0?'<br>'+status(dropped+' dropped','bad'):'')+'</td><td>'+esc(indexText)+(hit?'<br><small>Latest '+esc(clock(hit.latest))+'</small>':'')+'</td><td>'+esc(invText)+(a&&iv?.available&&(iv.index_available!==true||iv.index_count_match===false)?'<br>'+status(iv.index_available===true?'Package inventory mismatch':'Package index unavailable','warn'):'')+'<br><small>'+esc(scanFresh?count(scan.severity_counts?.CRITICAL||0)+' critical / '+count(scan.severity_counts?.HIGH||0)+' high package matches':scan?'Scan needs review':'Separate assessment required')+'</small></td><td>'+esc(policyText)+'</td><td>'+details+'</td></tr>';
 });
 const health=d.coverage_health,issues=health?.issues||[];
 const wd=d.freshness_watchdog||{},wdFresh=wd.available===true&&freshness(wd,180).kind==='good';
 const wdHTML=autonomyPanel(wd.automation)+'<section class="coverage-watchdog"><h3>Automatic freshness checks</h3>'+status(!wdFresh?'Watchdog evidence unavailable or stale':wd.state==='healthy'?'Collectors delivering current evidence':'Recovery needs attention',wdFresh&&wd.state==='healthy'?'good':'warn')+'<p>Checked '+esc(clock(wd.observed_at))+' · Runs every minute; recovery is limited to collector refreshes.</p><details><summary>Checks and recovery actions</summary>'+((wd.checks||[]).map(x=>'<p><strong>'+esc(x.name)+'</strong> · '+esc(x.state)+' · '+esc(x.action)+'</p>'+(x.issues||[]).map(i=>'<p>'+esc(i.source)+': '+esc(i.reason)+'</p>').join('')).join('')||'<p>No watchdog receipt available.</p>')+'<p>Fifteen-minute recovery cooldown; at most three attempts per collector per 24 hours. No host reboots or agent restarts.</p></details></section>';
 const healthPanel='<section class="coverage-health"><h3>Collection health</h3>'+status(!fresh?'Evidence stale':health?.status||'Awaiting health check',!fresh?'warn':health?.status==='healthy'?'good':health?.status==='critical'?'bad':'warn')+(issues.length?'<ul>'+issues.map(i=>'<li><strong>'+esc(i.system)+'</strong> — '+esc(i.message)+'</li>').join('')+'</ul>':'<p>'+(health&&fresh?'No collection-health warnings in the latest check.':'Waiting for current automated coverage checks.')+'</p>')+'<details class="view-help"><summary>Monitoring details</summary><p>Autonomous recovery checks run every five minutes on eligible Enterprise Linux agents, with maintenance overrides and three attempts per day.</p><p>Collection health is separate from configuration assessment and indexed-alert evidence.</p><p>Notification route: '+esc(d.coverage_notifications?.available?'Connected to existing Alertmanager receiver':d.coverage_notifications?.error||'Awaiting verification')+'. Persistent issues wait five minutes before notifying; recovered issues resolve automatically.</p><p>Indexed alert counts refresh every five minutes. Appliance counts use their source log path, independently of the LOG agent.</p></details></section>';
 return '<section class="security-coverage"><div class="sectionhead"><span class="count">Enterprise monitoring evidence</span>'+status(fresh?'Current Wazuh evidence':'Wazuh evidence unavailable or stale',fresh?'good':'warn')+'</div><p>'+agents.filter(a=>a.id!=='000'&&a.status.startsWith('Active')).length+' connected agents · '+sources.filter(s=>!agents.some(a=>a.address===s.address)).length+' forwarded systems · observed '+esc(clock(c.observed_at))+'</p>'+healthPanel+anomalyUI.anomalySection(d.anomaly_detection,fresh,{esc,status,clock})+wdHTML+'<div class="toolbar coverage-search"><label>Find a system<input id="coverage-search" type="search" placeholder="System name" value="'+esc(state.coverageSearch||'')+'"></label><span class="count">'+list.length+' systems shown</span></div>'+table(['System','Wazuh connection','Log collection','Indexed alerts','Software inventory','Security configuration','Details'],body)+(body.length?'':empty(c.available?'No systems match this focus or search. Clear the filter to see all systems.':'Waiting for Wazuh and system inventory.'))+'<details class="prose"><summary>How to read coverage</summary><p>Green connectivity means a current manager connection. Log counters show collection activity, not a guarantee that every event was indexed. Forwarded appliance logs do not provide a native package inventory or host policy assessment. Stale evidence is never treated as compliant. Range and Sandbox use their separate monitoring environment.</p></details></section>';
}

// Search retains focus and caret; polling respects active controls.
document.addEventListener('input',e=>{if(e.target.id!=='coverage-search')return;state.coverageSearch=e.target.value;const pos=e.target.selectionStart;render();const input=$('#coverage-search');input.focus();input.setSelectionRange?.(pos,pos)});

// Detail overlays never resize or scroll the underlying workspace.
const inspectorBackdrop=document.createElement('div');inspectorBackdrop.id='inspector-backdrop';inspectorBackdrop.hidden=true;document.body.append(inspectorBackdrop,$('#inspector'),$('#context-close'));
let inspectorReturnFocus=null,inspectorWasOpen=false;
function syncInspectorOverlay(){
 const open=!!state.selected&&state.signedIn;
 if(open&&!inspectorWasOpen)inspectorReturnFocus=document.activeElement;
 document.body.dataset.detailOpen=String(open);inspectorBackdrop.hidden=!open;
 const panel=$('#inspector');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('tabindex','-1');panel.setAttribute('aria-label','Selected detail');
 if(open&&!inspectorWasOpen)queueMicrotask(()=>panel.focus({preventScroll:true}));
 if(!open&&inspectorWasOpen)inspectorReturnFocus?.isConnected&&inspectorReturnFocus.focus({preventScroll:true});
 inspectorWasOpen=open;
}
new MutationObserver(syncInspectorOverlay).observe($('#inspector'),{childList:true});
function dismissInspector(){state.selected=null;inspect();}
inspectorBackdrop.addEventListener('click',dismissInspector);
inspectorBackdrop.addEventListener('wheel',e=>e.preventDefault(),{passive:false});
document.addEventListener('keydown',e=>{
 if(!inspectorWasOpen||document.querySelector('dialog[open]'))return;
 if(e.key==='Escape'){e.preventDefault();dismissInspector();}
 if(e.key==='Tab'){
  const controls=[$('#context-close'),...$('#inspector').querySelectorAll('a[href],button:not([disabled]),input,select,textarea,summary,[tabindex="0"]')].filter(x=>x.getClientRects().length);
  const first=controls[0],last=controls.at(-1);
  if(!first){e.preventDefault();return;}
  if(e.shiftKey&&(document.activeElement===first||document.activeElement===$('#inspector'))){e.preventDefault();last.focus({preventScroll:true});}
  else if(!e.shiftKey&&(document.activeElement===last||document.activeElement===$('#inspector'))){e.preventDefault();first.focus({preventScroll:true});}
 }
});
const evidencePopover=document.createElement('dialog');evidencePopover.id='evidence-popover';document.body.append(evidencePopover);
let evidenceReturnFocus=null;
document.addEventListener('click',e=>{
 const summary=e.target.closest('#workspace table details > summary');if(!summary)return;
 const details=summary.parentElement;e.preventDefault();evidenceReturnFocus=summary;
 evidencePopover.innerHTML='<button type="button" data-evidence-close aria-label="Close evidence">Close ×</button><h2>'+esc(summary.textContent)+'</h2><div class="evidence-content">'+[...details.children].filter(x=>x!==summary).map(x=>x.outerHTML).join('')+'</div>';
 evidencePopover.showModal();
});
evidencePopover.addEventListener('click',e=>{
 const r=evidencePopover.getBoundingClientRect();
 if(e.target.closest('[data-evidence-close]')||(e.target===evidencePopover&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)))evidencePopover.close();
});
evidencePopover.addEventListener('close',()=>{if(evidenceReturnFocus?.isConnected)evidenceReturnFocus.focus({preventScroll:true});});

function operationsView(){const ctx={esc,clock,status,fresh:(d,max)=>freshness(d,max).kind==='good'};const panels=['all','enterprise'].includes(state.scope)?functionalPanel(state.cache.functional||{},ctx)+restorePanel(state.cache.restoreAssurance||{},ctx):'';return panels+operationsViewWithoutUpdates();}

function records(){return internetUpdatePanel()+recordsWithoutUpdates();}

function internetUpdatePanel(){
 const d=state.cache.improvements?.internet_updates;
 if(!d)return '<section class="prose"><h2>Enterprise updates</h2><p>Update automation evidence is unavailable. No healthy state is assumed.</p></section>';
 const fresh=!state.failures.has('improvements')&&Date.now()/1000-Number(d.observed_at||0)<1800;
 const rows=(d.hosts||[]).map(h=>{
  const receipts=Object.entries(h.receipts||{}).map(([name,r])=>esc(name)+': '+esc(r.state||r.phase||'Unknown')+(r.running_version?' · '+esc(r.running_version):'')+(r.reboot_required?' · reboot pending':'')).join('<br>');
  return '<tr><td>'+esc(h.name)+'</td><td>'+status(fresh?h.state:'stale',fresh&&h.state==='ready'?'good':'warn')+'</td><td>'+esc(h.reason||'No current explanation')+'</td><td>'+receipts+'</td></tr>';
 });
 return '<section class="prose" id="enterprise-update-status"><div class="sectionhead"><h2>Enterprise updates</h2>'+status(fresh?d.state:'Stale',fresh&&d.state==='ready'?'good':'warn')+'</div><p>Checked '+clock(d.observed_at)+' · every 15 minutes. Plex official stable-release checks run every six hours. Cerberus and RelayX firmware remain manual.</p>'+(fresh?'':'<p role="alert">Update evidence is stale or unavailable; do not assume installations are permitted.</p>')+'<details><summary>Update owners, results and holds</summary>'+table(['Owner','State','Installation gate','Last result'],rows)+'<ul>'+(d.issues||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'<p>Kernel fixes requiring reboot remain pending until activated and verified. Maintenance holds do not mean software is current.</p></details><details><summary>Known-exploited advisory review · '+(d.advisory_feed_current?'feed current':'feed unavailable or stale')+'</summary><p>'+esc(d.advisory_scope||'Vendor matches require version and exposure assessment.')+'</p>'+table(['CVE','Vendor / product','Added'],(d.advisories||[]).map(a=>'<tr><td>'+esc(a.cveID)+'</td><td>'+esc(a.vendorProject)+' / '+esc(a.product)+'</td><td>'+esc(a.dateAdded)+'</td></tr>'))+'</details></section>';
}

function arrakisNetworkView(){
 const d=state.cache.improvements?.arrakis_network||{};
 const current=d.available&&!state.failures.has('improvements')&&Date.now()/1000-Number(d.observed_at||0)<180;
 const interfaces=d.interfaces||[],vlan=(d.vlans||[]).find(v=>v.name===d.storage_route_interface),primary=vlan?.parent||d.storage_route_interface,main=interfaces.find(x=>x.name===primary),active=current&&main?.carrier;
 const speed=current&&main?.speed_mbps?main.speed_mbps/1000+' Gb':'Unverified';
 const port=d.switch_mapping?.[primary]||'Mapping unverified';
 const color=!current?'#7b8798':active?'#66d9a8':'#ed8b83';
 const details=interfaces.map(i=>'<tr><td>'+esc(i.name)+'</td><td>'+esc(current?i.state:'Unverified')+'</td><td>'+esc(current&&i.speed_mbps?i.speed_mbps+' Mb/s':'Unknown')+'</td><td>'+esc(d.switch_mapping?.[i.name]||'Not established')+'</td><td>'+esc(i.name===primary?'Storage-route parent':i.ipv4_configured?'IPv4 configured':'No IPv4 address; no failover role established')+'</td><td>'+esc(current?i.rx_errors+' / '+i.tx_errors:'Unknown')+'</td></tr>');
 return '<section class="storage-fabric arrakis-fabric" id="arrakis-network-paths"><div class="sectionhead"><div><span class="eyebrow">ENTERPRISE / STORAGE CONNECTIONS</span><h2>Arrakis connection paths</h2></div><button data-service="arrakis">Arrakis services ↗</button></div><p class="count">'+esc(current?'Observed '+clock(d.observed_at):'Link evidence unavailable or stale')+' · '+esc(speed)+' negotiated · '+esc(d.storage_route_interface||'Route unverified')+' routes to Forge</p><div class="fabric-scroll"><svg viewBox="0 0 1080 290" role="img" aria-label="Arrakis eno1 to tagged VLAN80, with recorded RelayX sfp-sfpplus3 mapping. Separate link-up interfaces are not claimed as failover."><rect x="20" y="20" width="260" height="160" rx="14"/><text class="fabric-name" x="40" y="55">RelayX</text><text x="40" y="90">'+esc(port)+'</text><text x="40" y="122">Recorded switch mapping</text><path d="M280 100 H720" style="stroke:'+color+';stroke-width:4;fill:none"/><text x="500" y="80" text-anchor="middle">'+esc(speed)+' · NAS carrier '+esc(current?(active?'up':'down'):'unverified')+'</text><text x="500" y="127" text-anchor="middle">'+esc(vlan?'Tagged VLAN '+vlan.tag:'VLAN evidence unavailable')+'</text><rect x="720" y="20" width="340" height="160" rx="14"/><text class="fabric-name" x="740" y="55">Arrakis</text><text x="740" y="90">'+esc(primary||'Unknown')+' → '+esc(d.storage_route_interface||'Unknown')+'</text><text x="740" y="122">'+esc(d.bonds?.length?'Bond present — inspect details':'No bond observed')+'</text><path class="fabric-storage" d="M280 235 H720"/><text class="fabric-name" x="40" y="240">Forge-01</text><text x="500" y="220" text-anchor="middle">Logical storage access through RelayX</text><text x="740" y="240">Arrakis storage services</text></svg></div><details class="prose"><summary>Interfaces, counters and connection evidence</summary>'+table(['NIC','Link','Negotiated speed','RelayX port','Role','RX / TX errors'],details)+'<p>NAS observations refresh every minute and expire after three minutes. '+esc(d.switch_mapping_scope||'Switch mapping is unverified.')+' Mapping checked '+clock(d.switch_mapping_verified_at)+'.</p><p>Link-up is not a configured backup path. A separate 1 Gb link without an address or bond does not provide automatic failover. Negotiated speed is not measured throughput; counters are cumulative, not error rates.</p></details></section>';
}

function enterpriseStorageFabric(){return storageNetworkPane();}

function environmentView(){return environmentViewWithoutUpdates();}

function storageNetworkPane(){
 const a=state.cache.improvements?.arrakis_network||{},c=state.cache.caladanNetwork||{};
 const af=a.available&&!state.failures.has('improvements')&&Date.now()/1000-Number(a.observed_at||0)<180;
 const cf=c.available&&!state.failures.has('caladanNetwork')&&Date.now()/1000-Number(c.observed_at||0)<180;
 const vlan=(a.vlans||[]).find(v=>v.name===a.storage_route_interface),primary=vlan?.parent||a.storage_route_interface,nic=(a.interfaces||[]).find(i=>i.name===primary);
 const aspeed=af&&nic?.speed_mbps?nic.speed_mbps/1000+' Gb':'Unverified';
 const aport=a.switch_mapping?.[primary]||'Port unverified',acolor=!af||!nic?'#7b8798':nic.carrier?'#66d9a8':'#ed8b83';
 const mapping=[['eno4','ether35'],['eno1','ether36'],['eno3','ether39'],['eno2','ether40']];
 const lacp=c.mode==='802.3ad';let capacity=0,count=0;
 const lines=mapping.map(([name,port],i)=>{
  const m=(c.members||[]).find(x=>x.name===name),live=cf&&m;
  const participating=live&&(lacp?m.distributing:name===c.active);
  const up=live&&m.link==='up',color=!live?'#7b8798':participating?'#66d9a8':up?'#55b8bb':'#ed8b83';
  const speed=live?String(m.speed||'Unknown'):'Unverified',y=315+i*52;
  if(participating){count++;capacity+=parseInt(speed)||0;}
  return '<text x="40" y="'+(y+5)+'">'+esc(port)+'</text><path d="M320 '+y+' H720" style="stroke:'+color+';stroke-width:3;fill:none;'+(!participating?'stroke-dasharray:7 5;':'')+'"/><text x="520" y="'+(y-11)+'" text-anchor="middle">'+esc(speed)+' · '+esc(!live?'unverified':participating?(lacp?'distributing':'active'):up?'link up':'down')+'</text><text x="740" y="'+(y+5)+'">'+esc(name)+'</text>';
 }).join('');
 const adetail=(arrakisNetworkView().match(/<details class="prose">[\s\S]*?<\/details>/)||[''])[0].replace('<summary>','<summary>Arrakis · ');
 const cdetail=(caladanStorageFabric().match(/<details class="prose">[\s\S]*?<\/details>/)||[''])[0].replace('<summary>','<summary>Caladan · ');
 return '<section class="storage-fabric shared-storage-fabric" id="storage-network-paths"><div class="sectionhead"><div><span class="eyebrow">ENTERPRISE / STORAGE NETWORK</span><h2>RelayX → Arrakis &amp; Caladan</h2></div>'+status(af&&cf?'NAS observations current':'Evidence incomplete',af&&cf?'good':'warn')+'</div><p class="count">Arrakis: '+esc(af?aspeed+' negotiated · '+clock(a.observed_at):'link evidence unavailable or stale')+' · Caladan: '+esc(cf?(lacp?'LACP':'Bond')+' · '+count+' active members · '+clock(c.observed_at):'link evidence unavailable or stale')+'</p><div class="fabric-scroll"><svg viewBox="0 0 1100 650" role="img" aria-label="RelayX feeds Arrakis through its recorded ten-gigabit port and Caladan through four recorded one-gigabit LACP ports. Logical Forge storage access is shown separately."><rect x="20" y="20" width="300" height="530" rx="16"/><text class="fabric-name" x="40" y="55">RelayX</text><text x="40" y="85">Recorded switch ports</text><text x="40" y="127">'+esc(aport)+'</text><text x="40" y="192">Tagged management transport</text><text x="40" y="223">NAS-side state shown on links</text><rect x="720" y="20" width="360" height="190" rx="16"/><text class="fabric-name" x="740" y="55">Arrakis</text><text x="740" y="90">'+esc(primary||'Interface unverified')+' → '+esc(a.storage_route_interface||'Route unverified')+'</text><text x="740" y="128">'+esc(aspeed)+' negotiated capacity</text><text x="740" y="165">'+esc(a.bonds?.length?'Bond observed — see evidence':'No bond observed')+'</text><path d="M320 120 H720" style="stroke:'+acolor+';stroke-width:5;fill:none"/><text x="520" y="105" text-anchor="middle">'+esc(aspeed)+' · '+esc(af&&nic?(nic.carrier?'carrier up':'carrier down'):'unverified')+'</text><text x="520" y="150" text-anchor="middle">'+esc(vlan?'Tagged VLAN '+vlan.tag:'VLAN unverified')+'</text><rect x="720" y="260" width="360" height="290" rx="16"/><text class="fabric-name" x="740" y="291">Caladan</text>'+lines+'<text x="740" y="530">'+esc(cf?capacity/1000+' Gb active aggregate':'Capacity unverified')+'</text><path class="fabric-storage" d="M320 605 H720"/><text class="fabric-name" x="40" y="610">Forge-01</text><text x="520" y="588" text-anchor="middle">Logical storage access via RelayX</text><text x="740" y="610">Arrakis / Caladan services</text></svg></div><p class="count">Green: observed NAS carrier / active bond member. Dashed teal: link-up without active membership. Red: down. Gray: unverified. Switch mappings are dated evidence, not live switch polling. Negotiated capacity is not measured throughput; Caladan\'s aggregate does not make one flow 4 Gb.</p>'+adetail+cdetail+'<div class="fabric-services"><button data-service="arrakis">Arrakis services ↗</button><button data-service="caladan">Caladan services ↗</button></div></section>';
}

function updateOverview(){
 const d=state.cache.improvements?.internet_updates,fresh=d&&!state.failures.has('improvements')&&Date.now()/1000-Number(d.observed_at||0)<1800;
 const label=!fresh?'Status unavailable':d.maintenance_hold?'Installations held':d.state==='ready'?'Scheduled updates ready':'Updates need attention';
 return '<section class="prose update-overview"><div class="sectionhead"><h2>Enterprise updates</h2><a class="linkbutton" href="#updates">View updates →</a></div><p>'+esc(label)+' · Automatic checks every 15 minutes · No automatic reboots</p></section>';
}
function updatesView(){
 const d=state.cache.improvements?.internet_updates;
 const head=title('OPERATE','Updates','');
 if(!d)return head+'<section class="prose"><h2>Update status unavailable</h2><p>The update collector has not supplied evidence. Missing data is not a healthy result.</p></section>';
 const fresh=!state.failures.has('improvements')&&Date.now()/1000-Number(d.observed_at||0)<1800,hosts=d.hosts||[];
 const enabled=hosts.reduce((n,h)=>n+Object.values(h.units||{}).filter(u=>u.ActiveState==='active'&&u.UnitFileState==='enabled').length,0);
 const rebootEvidence=h=>h.role==='core'?(Array.isArray(h.reboot_members)?h.reboot_members:[]):(h.reboot_status?[h.reboot_status]:[]);
 const rebootFresh=h=>fresh&&rebootEvidence(h).length>0&&rebootEvidence(h).every(r=>r.available===true&&Date.now()/1000-Number(r.observed_at||0)>=-5&&Date.now()/1000-Number(r.observed_at||0)<1800);
 const reboots=hosts.filter(h=>rebootFresh(h)&&rebootEvidence(h).some(r=>r.required===true)).length;
 const rebootUnknown=hosts.filter(h=>!rebootFresh(h)).length;
 const names={'daemon-enterprise-update-cycle.timer':'Enterprise package rollout','daemon-enterprise-security-update.timer':'Operating-system security updates','daemon-plex-stable-update.timer':'Plex official stable release','daemon-seerr-auto-update.timer':'Seerr application update'};
 const cards=hosts.map(h=>{
  const timers=Object.entries(h.units||{}).map(([unit,u])=>'<tr><td>'+esc(names[unit]||unit)+'</td><td>'+esc(u.ActiveState==='active'&&u.UnitFileState==='enabled'?'Enabled':u.ActiveState||'Unknown')+'</td><td>'+esc(u.NextElapseUSecRealtime||'Not reported')+'</td></tr>');
  const receipts=Object.entries(h.receipts||{}).map(([job,r])=>'<tr><td>'+esc(job)+'</td><td>'+esc(r.state||r.phase||'Unknown')+'</td><td>'+clock(r.completed_at||r.finished_at||r.observed_at||r.started_at)+'</td><td>'+esc(r.running_version||'Not reported')+'</td></tr>');
  return '<article class="prose update-owner"><div class="sectionhead"><h2>'+esc(h.name)+'</h2>'+status(fresh?h.state:'Stale',fresh&&h.state==='ready'?'good':'warn')+'</div><p><strong>Installation gate:</strong> '+esc(h.reason||'Not reported')+'</p><p><strong>Recovery evidence:</strong> '+(h.backup_gate_passed?'Passed the configured check':'Not satisfied')+'</p>'+(h.reboot_status?'<p><strong>Current reboot check:</strong> '+esc(rebootFresh(h)?(h.reboot_status.required?'Required':'Not required'):'Unavailable or stale')+' · '+esc(clock(h.reboot_status.observed_at))+'<br>Running kernel '+esc(h.reboot_status.running_kernel||'Unknown')+' · Booted '+esc(clock(h.reboot_status.boot_at))+'</p>':(rebootFresh(h)?'<p><strong>Current kernel and reboot-marker checks:</strong> '+rebootEvidence(h).length+' members checked; '+rebootEvidence(h).filter(r=>r.required===true).length+' require coordinated activation. Per-member evidence is listed below.</p>':'<p>Current reboot evidence is unavailable or stale for one or more members of this rollout group.</p>'))+'<h3>Scheduled jobs</h3><div class="update-table">'+table(['Job','Timer','Next scheduled run · host timezone'],timers)+'</div><h3>Latest recorded results</h3><p>Installation eligibility is not proof of a successful update. Each result is dated below.</p><div class="update-table">'+table(['Job','Result','Last observation / completion','Running version'],receipts)+'</div>'+(rebootFresh(h)&&rebootEvidence(h).some(r=>r.required===true)?'<p class="update-warning">Reboot pending: installed kernel fixes may not be active. Reboots are coordinated separately.</p>':'')+'</article>';
 }).join('');
 return head+'<section class="prose update-summary"><div class="sectionhead"><h2>Scheduled automation</h2>'+status(!fresh?'Stale':d.maintenance_hold?'Maintenance hold':d.state,fresh&&d.state==='ready'?'good':'warn')+'</div><p><strong>'+enabled+' enabled schedules</strong> across '+hosts.length+' update owners · '+reboots+' owners with confirmed pending reboots · '+rebootUnknown+' owners without current reboot evidence</p><p>Last check '+clock(d.observed_at)+' · Readiness checks every 15 minutes · Plex release checks every 6 hours</p>'+(!fresh?'<p role="alert">This evidence is stale. Current scheduling and installation permission are unverified.</p>':'')+(d.maintenance_hold?'<p class="update-warning">'+esc(d.hold_reason||'Maintenance hold; current recovery acceptance needs verification')+'. Checks continue automatically; installations remain held. This hold is not a successful update.'+(d.scheduled_recovery?.first_due_at?' Next scheduled acceptance: '+esc(clock(d.scheduled_recovery.first_due_at))+'.':'')+'</p>':'')+'<p>Cerberus and RelayX firmware remain manual. No automatic host reboots. Core rollout: MON, LOG, Issuing CA, Phoenix/CTRL and Forge. Plex, Media Ops and Media Download are shown separately. Other appliances and application-native updaters are not covered by these six schedules.</p></section><div class="update-owners">'+cards+'</div><section class="prose"><h2>Required attention</h2>'+(d.issues?.length?'<ul>'+d.issues.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<p>No issues reported by this collector.</p>')+'<p>Local monitoring notification: '+esc(d.notification_delivered?'Delivered':'Not confirmed')+'. Backup evidence does not replace a full restore test.</p></section><details class="prose"><summary>Known-exploited advisory matches</summary><p>'+esc(d.advisory_scope||'Vendor matches require version and exposure review.')+'</p><p>Feed '+(d.advisory_feed_current?'current':'unavailable or stale')+'</p><div class="update-table">'+table(['CVE','Vendor / product','Added'],(d.advisories||[]).map(a=>'<tr><td>'+esc(a.cveID)+'</td><td>'+esc(a.vendorProject)+' / '+esc(a.product)+'</td><td>'+esc(a.dateAdded)+'</td></tr>'))+'</div></details>';
}

function command(){return commandWithoutUpdateSummary();}

const queueStatuses={open:'Backlog',next:'Next',in_progress:'In progress',deferred:'Deferred',completed:'Completed',cancelled:'Cancelled'};
let queueFilter='active',queuePage=0;
const PHOENIX_UI_VERSION='R69.18';
function phoenixReleaseLine(snapshot){
 let text='<p class="count">Phoenix Version '+esc(PHOENIX_UI_VERSION);
 if(snapshot&&typeof snapshot.version==='string'){
  if(typeof snapshot.git_tag==='string'&&snapshot.git_tag)text+=' · <a href="https://github.com/daemon-architect/project-daemon/releases/tag/'+encodeURIComponent(snapshot.git_tag)+'" target="_blank" rel="noopener noreferrer">Source snapshot '+esc(snapshot.version)+' ↗</a>';
  else text+=' · Source snapshot '+esc(snapshot.version);
  if(Number.isInteger(snapshot.file_count)&&snapshot.file_count>=0)text+=' · '+snapshot.file_count+' files in that snapshot';
 }
 return text+'</p>';
}

function workQueueView(){
 const d=state.cache.workQueue,items=d?.items||[],failure=state.failures.has('workQueue');
 const release=d?.release;
 const rank={in_progress:0,next:1,open:2,deferred:3,completed:4,cancelled:5},pr={high:0,normal:1,low:2};
 const shown=items.filter(x=>queueFilter==='all'||queueFilter==='active'?!['completed','cancelled'].includes(x.status)||queueFilter==='all':x.status===queueFilter).sort((a,b)=>(rank[a.status]??9)-(rank[b.status]??9)||(pr[a.priority]??1)-(pr[b.priority]??1)||a.created_at.localeCompare(b.created_at));
 const pages=Math.max(1,Math.ceil(shown.length/10));queuePage=Math.min(queuePage,pages-1);const visible=shown.slice(queuePage*10,(queuePage+1)*10);
 return title('RECORDS','Work queue','')+phoenixReleaseLine(release)+'<section class="prose"><div class="sectionhead"><p>Choose what comes next. Changes are saved on Phoenix; queue status does not execute infrastructure work.</p><button id="queue-add">Add work</button></div><label>Show <select id="queue-filter">'+Object.entries({active:'Active work',all:'All work',...queueStatuses}).map(([k,v])=>'<option value="'+k+'" '+(queueFilter===k?'selected':'')+'>'+esc(v)+'</option>').join('')+'</select></label><p>'+items.length+' tracked items · '+items.filter(x=>x.status==='next').length+' selected next</p>'+(failure?'<p role="alert">Queue refresh failed. Displayed items may be stale; refresh before editing.</p>':'')+'</section><div class="toolbar"><button data-queue-page="-1" '+(!queuePage?'disabled':'')+'>Previous</button><span>Page '+(queuePage+1)+' of '+pages+'</span><button data-queue-page="1" '+(queuePage>=pages-1?'disabled':'')+'>Next page</button></div><div class="work-queue-list">'+visible.map(x=>'<article class="prose queue-item"><div class="sectionhead"><h2>'+esc(x.title)+'</h2><button data-queue-edit="'+esc(x.id)+'">Edit</button></div><p><strong>'+esc(queueStatuses[x.status]||x.status)+'</strong> · '+esc(x.priority||'normal')+' priority'+(x.due_at?' · Due '+esc(new Date(x.due_at).toLocaleString()):'')+'</p>'+(!x.priority?'<p class="count">Historical item — status needs review.</p>':'')+'<p class="queue-notes">'+esc(x.notes||'No notes')+'</p><p class="count">Updated '+esc(new Date(x.updated_at).toLocaleString())+'</p></article>').join('')+'</div>'+(!shown.length?empty(d?'No work matches this filter.':'Loading your work queue…'):'');
}
const queueDialog=document.createElement('dialog');queueDialog.className='queue-dialog';document.body.append(queueDialog);
function editQueue(id){
 const item=(state.cache.workQueue?.items||[]).find(x=>x.id===id)||{title:'',notes:'',status:'open',priority:'normal',due_at:''};
 queueDialog.innerHTML='<form id="queue-form"><div class="sectionhead"><h2>'+esc(id?'Edit work':'Add work')+'</h2><button type="button" id="queue-close">Close</button></div><label>Title<input name="title" required maxlength="180" value="'+esc(item.title)+'"></label><label>Status<select name="status">'+Object.entries(queueStatuses).map(([k,v])=>'<option value="'+k+'" '+(item.status===k?'selected':'')+'>'+v+'</option>').join('')+'</select></label><label>Priority<select name="priority">'+['high','normal','low'].map(k=>'<option '+((item.priority||'normal')===k?'selected':'')+'>'+k+'</option>').join('')+'</select></label><label>Notes<textarea name="notes" rows="7" maxlength="4000">'+esc(item.notes||'')+'</textarea></label><label>Due date (optional, your local timezone)<input type="datetime-local" name="due_at" value="'+(item.due_at?new Date(new Date(item.due_at).getTime()-new Date(item.due_at).getTimezoneOffset()*60000).toISOString().slice(0,16):'')+'"></label><p id="queue-error" role="alert"></p><button type="submit">Save work</button><p class="count">Saving changes the plan only. It does not run commands or schedule deployment.</p></form>';
 queueDialog.querySelector('#queue-close').onclick=()=>queueDialog.close();queueDialog.showModal();
 queueDialog.querySelector('form').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector('[type=submit]');button.disabled=true;
  try{const f=new FormData(form),payload={action:id?'update':'add',title:f.get('title'),notes:f.get('notes'),status:f.get('status'),priority:f.get('priority'),due_at:f.get('due_at')?new Date(f.get('due_at')).toISOString():''};if(id){payload.id=id;payload.expected_updated_at=item.updated_at;}
   await request('reminders',{method:'POST',headers:{'Content-Type':'application/json','X-Phoenix-Operation':'1'},body:JSON.stringify(payload)});
   state.cache.workQueue=await request('reminders');state.failures.delete('workQueue');queueDialog.close();const y=scrollY;render();scrollTo(0,y);
  }catch(error){queueDialog.querySelector('#queue-error').textContent=error.message||'Save failed. Your edits are retained.';}finally{button.disabled=false;}
 };
}
queueDialog.addEventListener('click',e=>{if(e.target===queueDialog){const r=queueDialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)queueDialog.close();}});
document.addEventListener('click',e=>{const pg=e.target.closest('[data-queue-page]');if(pg){queuePage=Math.max(0,queuePage+Number(pg.dataset.queuePage));render();return;}if(e.target.closest('#queue-add'))editQueue();const b=e.target.closest('[data-queue-edit]');if(b)editQueue(b.dataset.queueEdit);});
document.addEventListener('change',e=>{if(e.target.id==='queue-filter'){queueFilter=e.target.value;queuePage=0;render();}});

const releaseDialog=document.querySelector('#release-history');
document.querySelector('#release-open').addEventListener('click',()=>releaseDialog.showModal());
releaseDialog.addEventListener('click',e=>{if(e.target===releaseDialog){const r=releaseDialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)releaseDialog.close();}});

function overviewBriefs(){
 const cache=state.cache,now=Date.now()/1000;
 const fresh=(key,d,limit)=>!!d&&!state.failures.has(key)&&Number(d.observed_at)>0&&now-Number(d.observed_at)>=0&&now-Number(d.observed_at)<=limit;
 const stamp=d=>d?.observed_at?'Observed '+clock(d.observed_at):'No observation received';
 const services=availabilityServices(state.scope),sf=fresh('services',cache.services,180),failed=services.filter(x=>serviceState(x)==='unreachable'),held=services.filter(x=>serviceState(x)==='held');
 const w=cache.wazuh,wf=fresh('wazuh',w,180)&&w.available===true&&w.endpoint_coverage?.available===true,issues=w?.coverage_health?.issues||[],agents=w?.endpoint_coverage?.agents||[];
 const stores=cache.inventory?.storage||[],stf=fresh('inventory',cache.inventory,180),pressure=stores.filter(s=>s.active&&Number(s.total)>0&&Number(s.avail)/Number(s.total)<0.15),inactive=stores.filter(s=>!s.active);
 const updates=cache.improvements?.internet_updates,uf=fresh('improvements',updates,1800);
 const media=cache.mediaPipeline,mf=fresh('mediaPipeline',media,180),checks=media?.checks||[],review=checks.filter(c=>c.status!=='healthy');
 const jobs=scopedJobs(),of=fresh('operations',cache.operations,180),badJobs=jobs.filter(j=>j.status==='failed'),running=jobs.filter(j=>['running','queued','pending'].includes(j.status));
 const unknown='Current evidence is unavailable or stale. This is not a healthy result.';
 return [
 {id:'services',name:'Service availability',scope:environments[state.scope],value:!sf?'Unverified':failed.length+' unreachable · '+held.length+' held',tone:!sf?'unknown':failed.length?'bad':held.length?'warn':'good',reason:!sf?unknown:failed.length?failed.slice(0,3).map(s=>s.name).join(', '):held.length?'Checks are held; inspect the reason before restarting anything.':'Configured listener checks are responding.',time:stamp(cache.services),href:'#availability',action:'Inspect services',facts:services.slice(0,30).map(s=>[s.name,serviceState(s)+' · '+(s.reason||s.status_label||'Listener check only')]),limit:'Listener reachability does not prove application correctness. Stopped systems are not automatically failures.'},
 {id:'security',name:'Security collection',scope:'Enterprise',value:!wf?'Unverified':issues.length+' collection warnings',tone:!wf?'unknown':issues.length?'warn':'good',reason:!wf?unknown:issues.length?issues.slice(0,2).map(i=>i.system+': '+i.message).join(' · '):agents.filter(a=>a.id!=='000'&&String(a.status).startsWith('Active')).length+' connected native agents; forwarded appliances are tracked separately.',time:stamp(w),href:'#security-coverage',action:'Inspect coverage',facts:issues.length?issues.map(i=>[i.system,i.message]):agents.map(a=>[a.name,a.status]),limit:'Agent connectivity, log arrival, indexing and vulnerability assessment are separate checks. No warnings does not mean no vulnerabilities.'},
 {id:'storage',name:'Storage headroom',scope:'Forge storage mounts',value:!stf?'Unverified':pressure.length+' low headroom · '+inactive.length+' inactive',tone:!stf?'unknown':pressure.length||inactive.length?'warn':'good',reason:!stf?unknown:pressure.length?pressure.map(s=>s.storage+': '+bytes(s.avail)+' free').slice(0,3).join(' · '):'Review mount capacity and availability before large operations.',time:stamp(cache.inventory),href:'#storage',action:'Inspect storage',facts:stores.map(s=>[s.storage,(s.active?'Active':'Inactive')+' · '+bytes(s.avail)+' available / '+bytes(s.total)+' reported capacity']),limit:'Low headroom means less than 15% available. Mounts may share a pool; capacities must not be added. This is not a physical-disk health check.'},
 {id:'updates',name:'Updates & maintenance',scope:'Enterprise',value:!uf?'Unverified':updates.maintenance_hold?'Installations held':updates.state==='ready'?'Schedules ready':'Review results',tone:!uf?'unknown':updates.maintenance_hold||updates.state!=='ready'?'warn':'good',reason:!uf?unknown:updates.maintenance_hold?'Recovery and migration gates hold installations; checks continue.':'Review per-system results and pending reboots.',time:stamp(updates),href:'#updates',action:'Inspect update results',facts:(updates?.hosts||[]).map(h=>[h.name,(h.state||'Unverified')+' · '+(h.reason||'No reason reported')]),limit:'Readiness is not proof of an installed update. Cerberus and RelayX firmware remain manual; no automatic host reboots.'},
 {id:'media',name:'Media delivery',scope:'Shared services',value:!mf?'Unverified':review.length+' checks need review',tone:!mf?'unknown':review.length?'warn':'good',reason:!mf?unknown:review.length?review.slice(0,2).map(c=>c.name+': '+c.detail).join(' · '):'Download, import and library checks passed.',time:stamp(media),href:'#plex',action:'Inspect media pipeline',facts:checks.map(c=>[c.name,c.status+' · '+(c.detail||'No detail reported')]),limit:'Playback is a separate check. Download permission still depends on verified Proton protection.'},
 {id:'operations',name:'Operational activity',scope:environments[state.scope],value:!of?'Unverified':running.length+' active · '+badJobs.length+' failed records',tone:!of?'unknown':badJobs.length?'warn':'good',reason:!of?unknown:badJobs.length?'Failures are historical job results; inspect receipts to see whether they were resolved.':running.length?'Work is queued or running. Open its result before assuming completion.':'No active jobs in the loaded scoped history.',time:stamp(cache.operations),href:'#operations',action:'Inspect job receipts',facts:jobs.slice(0,20).map(j=>[String(j.action||'Operation').replaceAll('_',' '),(j.status||'Unknown')+' · '+clock(j.finished_at||j.created_at)]),limit:'This is bounded operation history, not a complete audit of every service or background task.'}
 ];
}
function clarityOverview(){
 const rows=overviewBriefs(),attention=rows.filter(r=>r.tone==='bad'||r.tone==='warn'),unknown=rows.filter(r=>r.tone==='unknown');
 return '<section class="overview-briefing" aria-labelledby="briefing-title"><header class="briefing-heading"><div><h2 id="briefing-title">Operations at a glance</h2><p>'+attention.length+' areas need review · '+unknown.length+' awaiting current evidence</p></div><a href="#workqueue">Work queue ↗</a></header><div class="briefing-grid">'+rows.map(r=>'<button type="button" class="briefing-item '+r.tone+'" data-overview-brief="'+r.id+'"><span class="briefing-label">'+esc(r.name)+'<small>'+esc(r.scope)+'</small></span><strong>'+esc(r.value)+'</strong><span class="briefing-reason">'+esc(r.reason)+'</span><span class="briefing-footer"><time>'+esc(r.time)+'</time><span>Why & next step ↗</span></span></button>').join('')+'</div></section>';
}
const overviewBriefDialog=document.createElement('dialog');overviewBriefDialog.className='overview-brief-dialog';overviewBriefDialog.setAttribute('aria-labelledby','overview-brief-title');document.body.append(overviewBriefDialog);
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-overview-brief]');if(!b)return;const r=overviewBriefs().find(x=>x.id===b.dataset.overviewBrief);if(!r)return;
 overviewBriefDialog.innerHTML='<header><div><span>'+esc(r.scope)+'</span><h2 id="overview-brief-title">'+esc(r.name)+'</h2></div><button type="button" data-brief-close aria-label="Close evidence">Close ×</button></header><strong>'+esc(r.value)+'</strong><p>'+esc(r.reason)+'</p><p class="count">'+esc(r.time)+' · Snapshot held while this panel is open.</p><dl>'+r.facts.slice(0,30).map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>').join('')+'</dl>'+(!r.facts.length?'<p>No detailed evidence received.</p>':'')+'<p class="briefing-limit">'+esc(r.limit)+'</p><a class="briefing-next" href="'+r.href+'">'+esc(r.action)+' →</a>';
 overviewBriefDialog.querySelector('[data-brief-close]').onclick=()=>overviewBriefDialog.close();overviewBriefDialog.querySelector('a').onclick=()=>overviewBriefDialog.close();overviewBriefDialog.showModal();
});
overviewBriefDialog.addEventListener('click',e=>{if(e.target===overviewBriefDialog){const r=overviewBriefDialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)overviewBriefDialog.close();}});

let criticalPollBusy=false;
async function refreshCriticalTrafficPath(){
 if(criticalPollBusy||state.page!=='operate'||!state.signedIn||document.hidden||state.refreshPaused||!environmentModule?.refreshCriticalPath)return;
 criticalPollBusy=true;
 try{const report=await request('proton-egress');if(state.signedIn&&state.page==='operate')environmentModule.refreshCriticalPath(report,false);}
 catch(error){environmentModule?.refreshCriticalPath(null,true);}
 finally{criticalPollBusy=false;}
}
setInterval(refreshCriticalTrafficPath,5000);

function bandwidthActivityView(){
 const d=state.cache.bandwidthActivity||{},fresh=!state.failures.has('bandwidthActivity')&&d.available&&freshness(d,180).kind==='good',sources=d.sources||{},events=d.events||[];
 const rate=n=>Number.isFinite(Number(n))?(Number(n)/1e6).toFixed(1)+' Mbps':'—';
 const metric=(label,value,note)=>'<button class="bw-activity-event" data-bandwidth-event="all"><span><small>'+esc(label)+'</small><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small><small>View evidence ↗</small></span></button>';
 const incomplete=!sources.download||!sources.media||Object.values(sources.coverage||{}).some(x=>!x);
 return '<section class="bandwidth-panel bandwidth-activity"><div class="sectionhead"><div><h2>What used the bandwidth?</h2><p>Automatic event correlation · '+esc(clock(d.observed_at))+'</p></div>'+status(!fresh?'Collector stale / unavailable':incomplete?'Partial evidence':'Monitoring',!fresh||incomplete?'warn':'good')+'</div><div class="bw-activity-summary">'+metric('Downloader now',fresh&&sources.download?rate(Number(d.queue?.bytes_per_second||0)*8):'Unavailable',sources.download?String(d.queue?.state||'Unknown')+' · '+(d.queue?.jobs||[]).length+' queued jobs':'Downloader evidence unavailable')+metric('Unexplained · 24h',d.unexplained_count??'—','Review evidence; this alone does not indicate an attack')+'</div>'+(events.length?events.slice(0,4).map(e=>'<button class="bw-activity-event" data-bandwidth-event="'+esc(e.id)+'"><span><strong>'+esc(e.attribution)+'</strong><small>'+esc(clock(e.start))+' → '+esc(clock(e.end))+'</small></span><span><b>'+rate(e.peak_bps)+'</b><small>'+((e.download_bytes+e.upload_bytes)/1e9).toFixed(2)+' GB during high-usage intervals</small></span><span>'+esc(e.matches?.length?'SABnzbd · MEDIA-DOWNLOAD-01':'Source not established')+'<small>Open timeline and evidence ↗</small></span></button>').join(''):'<p>No sustained spike has been recorded in the available history.</p>')+'<div class="toolbar"><button data-bandwidth-event="all">View retained events ('+events.length+')</button><span>Threshold '+rate(d.threshold_bps||300000000)+' · one-minute observations · 7-day retention</span></div><p class="count">'+esc(d.limit||'Waiting for the first collector result.')+'</p></section>';
}
function openBandwidthActivity(id){
 const d=state.cache.bandwidthActivity||{},all=d.events||[],events=id==='all'?all:all.filter(e=>e.id===id);
 let dialog=document.getElementById('bandwidth-activity-dialog');if(dialog)dialog.remove();
 dialog=document.createElement('dialog');dialog.id='bandwidth-activity-dialog';dialog.className='bw-activity-dialog';
 const facts=e=>'<p>'+esc(e.evidence)+'</p>'+factsHTML([['Interval',clock(e.start)+' → '+clock(e.end)],['Peak minute average',(e.peak_bps/1e6).toFixed(1)+' Mbps'],['WAN downloaded',(e.download_bytes/1e9).toFixed(2)+' GB'],['WAN uploaded',(e.upload_bytes/1e9).toFixed(2)+' GB']]);
 dialog.innerHTML='<div class="sectionhead"><h2>Bandwidth event evidence</h2><button autofocus data-close-bandwidth aria-label="Close bandwidth evidence">Close ×</button></div><p>Measurements refreshed '+esc(clock(d.observed_at))+'. '+esc(d.limit||'')+'</p><p>Downloader snapshot: '+esc(d.queue?.state||'Unavailable')+' · '+(d.queue?.jobs||[]).length+' jobs · '+(Number(d.queue?.bytes_per_second||0)*8/1e6).toFixed(1)+' Mbps. Collection '+esc(clock(d.observed_at))+'.</p>'+events.map(e=>'<article><h3>'+esc(e.attribution)+'</h3>'+facts(e)+(e.matches||[]).map(m=>'<section><h4>Verified application workflow · '+esc(m.application)+' → SABnzbd</h4><ol class="bw-timeline">'+(m.request?'<li><time>'+esc(clock(m.request.at))+'</time> '+esc(m.request.origin)+' · request #'+esc(m.request.number)+'</li>':'<li>Original request not established by the collected evidence.</li>')+'<li><time>'+esc(clock(m.grabbed_at))+'</time> '+esc(m.trigger)+' submitted the job to the downloader.</li><li><time>'+esc(clock(m.completed))+'</time> '+esc(m.download_status)+' · '+(m.bytes/1e9).toFixed(2)+' GB received.</li><li>'+(m.imported_at?'<time>'+esc(clock(m.imported_at))+'</time> Import recorded by '+esc(m.application)+'. Plex indexing/playback is not verified by this event.':'No import receipt collected yet.')+'</li></ol><p class="count">Evidence: matching hashed downloader identifiers across application history. Content names and account identities are omitted.</p></section>').join('')+'</article>').join('');
 document.body.appendChild(dialog);dialog.addEventListener('click',e=>{if(e.target===dialog||e.target.closest('[data-close-bandwidth]'))dialog.close()});dialog.addEventListener('close',()=>dialog.remove());dialog.showModal();
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-bandwidth-event]');if(b)openBandwidthActivity(b.dataset.bandwidthEvent)});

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
   body+='<p>'+esc((h.storage||[]).filter(p=>p.enabled===0).length)+' cluster storage definitions are not enabled on this host; they are excluded from this availability table.</p>';
   body+=table(['Storage','Type','Availability','Used','Free','Total','Scope'],(h.storage||[]).filter(p=>p.enabled!==0).map(p=>'<tr><td>'+esc(p.storage)+'</td><td>'+esc(p.type)+'</td><td>'+esc(current?(p.active?'Available':'Unavailable'):'Unknown / stale')+'</td><td>'+bytes(p.used)+'</td><td>'+bytes(p.avail)+'</td><td>'+bytes(p.total)+'</td><td>'+esc(p.shared?'Shared storage reference':'Host-local')+'</td></tr>'));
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


function hypervisorUpdateView(){
 const d=state.cache.improvements?.hypervisor_updates;
 if(!d)return '<section class="prose"><h2>Hypervisor updates</h2><p>Update observations are unavailable. No installation or health is inferred.</p></section>';
 const fresh=!state.failures.has('improvements')&&Date.now()/1000-Number(d.observed_at||0)<900,cycle=d.cycle||{},timer=d.timer||{};
 const scheduled=timer.ActiveState==='active'&&timer.UnitFileState==='enabled';
 return '<section class="hypervisor-update-status"><div class="sectionhead"><h2>Forge cluster updates</h2>'+status(fresh?'Current observations':'Stale observations',fresh?'good':'warn')+'</div><p>'+esc(d.scope)+' · observed '+esc(clock(d.observed_at))+'</p><p>Schedule: '+esc(scheduled?'Enabled':'Disabled / unavailable')+' · next '+esc(timer.NextElapseUSecRealtime||'Not scheduled')+'. Automatic reboot: disabled.</p><p>Last cycle: '+esc(cycle.state||'Not run')+' · '+esc(clock(cycle.completed_at||cycle.started_at))+' · service result '+esc(d.service_result?.Result||'Unknown')+'</p>'+(cycle.reason?'<p>'+esc(cycle.reason)+'</p>':'')+table(['Host','Platform','Running kernel','Newest installed kernel','Activation','Last update result','Verified independent copy'],(d.hosts||[]).map(h=>{const r=h.receipt||{},ok=fresh&&h.available,copy=cycle.hosts?.[h.name]?.independent_replica_verified;return '<tr><td>'+esc(h.name)+'</td><td>'+esc(h.platform_version||'Unknown')+'</td><td>'+esc(h.running_kernel||'Unknown')+'</td><td>'+esc(h.newest_installed_kernel||'Unknown')+'</td><td>'+esc(!ok?'Unverified':h.kernel_activation_pending===true?'Planned reboot needed':h.kernel_activation_pending===false?'Current kernel active':'Unknown')+'</td><td>'+esc(r.phase||'Not run')+' · '+esc(clock(r.completed_at||r.started_at))+(r.error?'<br>'+esc(r.error):'')+'</td><td>'+esc(copy?'Verified for recorded cycle':'Not verified for this cycle')+'</td></tr>';}))+'<p class="count">Fresh observations are separate from the dated installation result. The cycle requires verified recovery copies, source-encrypted configuration replicas on Arrakis, full quorum, healthy services and no active Proxmox tasks. A failed gate stops the sequence. Kernel activation remains planned maintenance.</p></section>';
}
const updatesBeforeHypervisors=updatesView;
updatesView=function(){return hypervisorUpdateView()+updatesBeforeHypervisors();};

document.addEventListener('click',event=>{const button=event.target.closest('[data-functional-group],[data-restore-profile]');if(!button)return;const functional=button.hasAttribute('data-functional-group');evidenceReturnFocus=button;evidencePopover.innerHTML='<button type="button" data-evidence-close aria-label="Close evidence">Close ×</button>'+assuranceDetail(functional?'functional':'restore',functional?button.dataset.functionalGroup:button.dataset.restoreProfile,functional?state.cache.functional:state.cache.restoreAssurance,{esc,clock,fresh:(d,max)=>freshness(d,max).kind==='good'});evidencePopover.showModal();});

document.addEventListener("click",e=>{if(e.target.closest("#map-network-definitions")){state.selected={kind:"zone",id:state.scope};inspect();}});

anomalyUI.installAnomalyControls(()=>state.cache.wazuh?.anomaly_detection,{esc,status,clock,table});
