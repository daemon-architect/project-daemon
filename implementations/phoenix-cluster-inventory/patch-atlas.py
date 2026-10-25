#!/usr/bin/env python3
"""Run on the controller to upgrade the verified R68 release to R68.1."""
import pathlib,re,shutil,subprocess,os,json
web=pathlib.Path('/opt/daemon/phoenix-next/web');previous=web.resolve();release=web.parent/'releases'/'phoenix-R68.1'
assert not release.exists();source=(previous/'command.js').read_text();assert source.count('Version R68')==1
pattern=r'(physical=services\.filter\(s=>\[[^\n;]+?\]\.includes\(s\.id\))\);'
assert len(re.findall(pattern,source))==1
source=re.sub(pattern,r"\1||(state.cache.inventory?.hosts||[]).some(h=>String(h.node).toLowerCase()===String(s.host).toLowerCase()));",source,count=1).replace('Version R68','Version R68.1',1)
shutil.copytree(previous,release);(release/'command.js').write_text(source)
subprocess.run(['node','--check',str(release/'command.js')],check=True,capture_output=True)
link=web.parent/'web.next';assert not link.exists();link.symlink_to(release);os.replace(link,web)
print(json.dumps({'release':'R68.1','previous_release':str(previous),'atlas_uses_cluster_host_inventory':True}))
