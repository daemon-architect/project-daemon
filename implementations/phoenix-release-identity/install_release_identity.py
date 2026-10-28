#!/usr/bin/python3
"""Narrow R69.2 to R69.3 UI upgrade; no application service restart."""
import pathlib,json,sys,time,hashlib,shutil,re,os
v=json.load(sys.stdin);base=pathlib.Path('/opt/daemon/phoenix-next');web=base/'web';old=web.resolve();assert web.is_symlink() and old.name=='phoenix-R69.2';source=(old/'command.js').read_text();before=hashlib.sha256(source.encode()).hexdigest();assert before=='6f0414507724d85ae76705b68e825060980b123952c82180a92cdb676e719632'
old_banner='''(release?'<p class="count">Phoenix Version '+esc(release.version)+' · <a href="https://github.com/daemon-architect/project-daemon/releases/tag/'+encodeURIComponent(release.git_tag)+'" target="_blank" rel="noopener noreferrer">Release record ↗</a> · '+esc(release.file_count)+' code files fingerprinted</p>':'')'''
assert source.count(old_banner)==1;source=source.replace(old_banner,'phoenixReleaseLine(release)',1);anchor='function workQueueView(){';assert source.count(anchor)==1;source=source.replace(anchor,v['fragment']+'\n'+anchor,1);anchor='"Page source checks completed · Version R69.2"';assert source.count(anchor)==1;source=source.replace(anchor,'"Page source checks completed · Version "+PHOENIX_UI_VERSION',1)
release=base/'releases/phoenix-R69.3';assert not release.exists();release.mkdir(mode=0o755)
for p in old.iterdir():
 if p.is_file() and p.suffix in ['.html','.js','.css'] and '.before' not in p.name:shutil.copy2(p,release/p.name)
(release/'command.js').write_text(source);p=release/'index.html';s=p.read_text();s,n=re.subn(r'(/next/command\.js\?v=)[^"\']+',r'\g<1>release-identity-R69.3',s);assert n==1;p.write_text(s)
for p in release.iterdir():p.chmod(0o644)
assert web.resolve()==old and hashlib.sha256((old/'command.js').read_bytes()).hexdigest()==before
meta={'version':'R69.3','base_version':'R69.2','deployed_at':time.time(),'previous_web_target':str(old),'new_web_target':str(release),'files':{n:hashlib.sha256((release/n).read_bytes()).hexdigest() for n in ['command.js','command.css','index.html']},'scope':'Single deployed UI version shared by footer and Work queue; historical Git source snapshot separately labeled.'};(release/'release.json').write_text(json.dumps(meta,indent=2));(release/'release.json').chmod(0o644);q=base/'web.release-identity-new';assert not q.exists() and not q.is_symlink();q.symlink_to(release);q.replace(web);print(json.dumps({'deployed':True,**meta,'api_restart_performed':False}))
