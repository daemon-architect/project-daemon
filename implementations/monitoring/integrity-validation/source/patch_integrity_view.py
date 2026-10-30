"""Narrow R69.5-to-R69.6 overlay: execution health and integrity review evidence."""
HELPER=r'''function nativeIntegrityValidation(v){
 if(v?.available!==true)return '<p>Native integrity validation is unavailable; no clean result is inferred.</p>';
 const c=v.categories,m=v.metadata,checks=Array.isArray(v.checks)?v.checks:[];
 const fields=['package_matches','package_configuration_differences','generated_policy_differences','generated_conversion_cache_differences','other_package_differences','unowned_present','unowned_missing','metadata_review','generated_review','other_review'];
 if(!c||!m||!fields.every(k=>Number.isInteger(c[k])&&c[k]>=0))return '<p>Native integrity validation is incomplete; review the collector.</p>';
 const labels={selinux:'SELinux',nginx:'nginx configuration',accounts:'Account databases',groups:'Group database'},states={pass:'Passed',warning:'Warning',fail:'Failed',unavailable:'Unavailable',not_applicable:'Not installed',observer_required:'Awaiting management check'};
 const lines=checks.map(r=>'<li>'+esc(labels[r.id]||'Unknown check')+': '+esc(states[r.state]||'Unknown')+(r.id==='accounts'&&r.state==='warning'?' · '+esc(r.warning_count)+' missing-home warning(s)':'')+(r.observed_at?' · '+esc(clock(r.observed_at)):'')+'</li>').join('');
 return '<div class="integrity-validation-summary"><p><strong>Current native checks</strong> · '+esc(clock(v.observed_at))+'</p><ul>'+lines+'</ul><p><strong>File evidence:</strong> '+esc(c.package_matches)+' match the installed RPM database; '+esc(c.package_configuration_differences)+' configuration differences; '+esc(c.generated_policy_differences+c.generated_conversion_cache_differences)+' differences at generated policy/cache paths; '+esc(c.other_package_differences)+' other package-content differences.</p><p><strong>Permissions:</strong> '+esc(m.world_writable_regular_files)+' world-writable regular files; '+esc(m.unowned_privileged_regular_files)+' files without a unique RPM owner with privileged modes; '+esc(m.unowned_capability_files)+' files without a unique RPM owner with capabilities.</p><p><strong>Without a unique RPM owner:</strong> '+esc(c.unowned_present)+' present paths and '+esc(c.unowned_missing)+' missing paths. No files were removed by this check.</p><p>Baseline unchanged. Configuration checks and generated-file labels do not establish change authorization, third-party code origin or a malware-free system.</p></div>';
}

'''
def patch_script(s):
    assert s.count('function nativeIntegrityValidation(')==0
    marker='function autonomyPanel(a={}){';assert s.count(marker)==1;s=s.replace(marker,HELPER+marker,1)
    needle=' const days=Math.max(0,Number(a.healthy_observation_seconds)||0)/86400;';assert s.count(needle)==1
    s=s.replace(needle,needle+"\n const workflowOk=current&&a.workflow_state==='healthy'&&Number(a.workflow_issue_count)===0;\n const securityFindings=issues.filter(i=>i.kind==='security_finding').length;",1)
    needle="status(!current?'Inspection unavailable or stale':issues.length?'Automation needs attention':'Registered workflows passed',current&&!issues.length?'good':'warn')+";assert s.count(needle)==1
    s=s.replace(needle,"status(!current?'Inspection unavailable or stale':workflowOk?'Workflow checks passed':'Workflow checks need attention',workflowOk?'good':'warn')+(securityFindings?status(securityFindings+' security findings require review','warn'):'')+",1)
    end="+'</p>').join('')+\n (!issues.length?"
    start=s.index('function autonomyPanel(a={}){');position=s.find(end,start);assert position>=0
    s=s[:position]+s[position:].replace(end,"+'</p>'+(i.kind==='security_finding'?nativeIntegrityValidation(i.attribution?.validation):'')).join('')+\n (!issues.length?",1)
    needle="const PHOENIX_UI_VERSION='R69.5';";assert s.count(needle)==1
    return s.replace(needle,"const PHOENIX_UI_VERSION='R69.6';",1)

def patch_index(s):
    old='/next/command.js?v=collector-autonomy-R69.5';assert s.count(old)==1;s=s.replace(old,'/next/command.js?v=integrity-validation-R69.6-final')
    s=s.replace('>Version R69.5</button>','>Version R69.6</button>').replace('<h2>Phoenix Version R69.5</h2>','<h2>Phoenix Version R69.6</h2>')
    marker='<h3>R69.5 — Collector supervision and update activation evidence</h3>';assert s.count(marker)==1
    entry='<h3>R69.6 — Native integrity evidence</h3><p>Daily native configuration and metadata validation, bounded aggregate forwarding, and separate workflow-health and security-finding presentation. Original baselines and findings remain intact.</p>'
    return s.replace(marker,entry+marker)
