"""Narrow existing-pipeline R69.6-to-R69.7 overlay, with exact source anchors."""
FORWARDING_MARKER='def integrity_evidence(value, now):'
UI=r'''
function applicationProvenance(p){
 if(!p)return '';
 const rows=Array.isArray(p.apps)?p.apps:[];
 const lines=rows.map(r=>{
  if(r.available!==true)return '<li>'+esc(r.app)+': Reference verification unavailable.</li>';
  const c=r.counts||{},version=Array.isArray(r.version_components)?r.version_components.join('.'):'';
  return '<li><strong>'+esc(r.app)+' '+esc(version)+'</strong> · '+esc(c.matches)+' matching files; '+esc(c.different)+' different, '+esc(c.missing)+' missing, '+esc(c.unreadable)+' unreadable and '+esc(c.unexpected)+' additional files. '+esc(r.aide_paths_matching_reference)+' AIDE paths match the reference. · '+esc(clock(r.observed_at))+'</li>';
 }).join('');
 return '<div class="application-provenance-summary"><p><strong>Publisher bundle verification</strong> · '+(p.available===true?'Current results':'Incomplete or unavailable evidence')+'</p><ul>'+lines+'</ul><p>Comparisons require the publisher SHA-256 and a completed antivirus scan. An unavailable result is not a clean scan. This auditor never installs or runs downloaded code. Matches establish bytes against that publisher reference; they do not authorize historical changes or prove a malware-free system. AIDE baselines remain unchanged.</p></div>';
}
'''
def patch_probe(source,forwarding):
 if source.count(FORWARDING_MARKER)!=1 or 'def provenance_evidence' in source:raise ValueError('Unexpected probe base')
 source=source.replace('import datetime,json,math,pathlib,re,subprocess,sys,time','import datetime,json,math,pathlib,re,stat,subprocess,sys,time',1)
 source=source.replace(FORWARDING_MARKER,forwarding+'\n\n'+FORWARDING_MARKER,1)
 source=source.replace("        return {'available':valid,'observed_at':observed if math.isfinite(observed) else None,","        out={'available':valid,'observed_at':observed if math.isfinite(observed) else None,",1)
 needle="                'validation':native_integrity_evidence(value.get('validation'),observed,source,now)}"
 assert source.count(needle)==1
 addition="""
        marker=pathlib.Path('/usr/local/sbin/daemon-media-provenance')
        if marker.is_file():
            try:
                path=pathlib.Path('/var/lib/daemon/app-provenance/current.json');s=path.lstat()
                if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022 or s.st_size>65536:raise ValueError()
                out['application_provenance']=provenance_evidence(json.loads(path.read_text()),now)
            except (OSError,ValueError):out['application_provenance']={'available':False,'apps':[],'baseline_accepted':False}
        return out"""
 source=source.replace(needle,needle+addition,1);return source

def patch_script(source):
 if source.count("const PHOENIX_UI_VERSION='R69.6';")!=1 or 'function applicationProvenance(' in source:raise ValueError('Unexpected UI base')
 source=source.replace("const PHOENIX_UI_VERSION='R69.6';","const PHOENIX_UI_VERSION='R69.7';",1)
 anchor='function autonomyPanel(a={}){';assert source.count(anchor)==1;source=source.replace(anchor,UI+'\n'+anchor,1)
 old="nativeIntegrityValidation(i.attribution?.validation):''))";new="nativeIntegrityValidation(i.attribution?.validation)+applicationProvenance(i.attribution?.application_provenance):''))"
 if source.count(old)!=1:raise ValueError('Unexpected evidence renderer')
 return source.replace(old,new,1)

def patch_index(source):
 for before,after in [('>Version R69.6</button>','>Version R69.7</button>'),('Phoenix Version R69.6</h2>','Phoenix Version R69.7</h2>'),('command.js?v=integrity-validation-R69.6-final','command.js?v=publisher-provenance-R69.7-final')]:
  if source.count(before)!=1:raise ValueError('Unexpected index base')
  source=source.replace(before,after,1)
 marker='<h3>R69.6 — Native integrity evidence</h3>';assert source.count(marker)==1
 return source.replace(marker,'<h3>R69.7 — Publisher reference verification</h3><p>Read-only scheduled comparison of installed media applications with antivirus-checked official release archives. Per-application file counts and dates appear behind the retained integrity finding; baselines remain unchanged.</p>'+marker,1)
