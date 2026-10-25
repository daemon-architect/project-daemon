#!/usr/bin/python3
"""Controller-side R69 to R69.1 storage scope correction; no storage changes."""
import pathlib,shutil,subprocess,os,json
web=pathlib.Path('/opt/daemon/phoenix-next/web');previous=web.resolve();release=web.parent/'releases'/'phoenix-R69.1';assert not release.exists()
s=(previous/'command.js').read_text();assert s.count('Version R69')==1
old='const pools=a?.pools||[],stores=inv?.storage||[];';assert s.count(old)==1;s=s.replace(old,'const pools=a?.pools||[],stores=(inv?.storage||[]).filter(p=>p.enabled!==0);',1)
old="body+=table(['Storage','Type','Availability','Used','Free','Total','Scope'],(h.storage||[]).map";assert s.count(old)==1
new="body+='<p>'+esc((h.storage||[]).filter(p=>p.enabled===0).length)+' cluster storage definitions are not enabled on this host; they are excluded from this availability table.</p>';\n   body+=table(['Storage','Type','Availability','Used','Free','Total','Scope'],(h.storage||[]).filter(p=>p.enabled!==0).map"
s=s.replace(old,new,1).replace('Version R69','Version R69.1',1);shutil.copytree(previous,release);(release/'command.js').write_text(s);subprocess.run(['node','--check',str(release/'command.js')],check=True,capture_output=True);link=web.parent/'web.next';assert not link.exists();link.symlink_to(release);os.replace(link,web);print(json.dumps({'release':'R69.1','previous_release':str(previous),'node_disabled_storage_not_reported_failed':True}))
