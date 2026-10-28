#!/usr/bin/python3
# Root entry point extracted from the reviewed deployment orchestration.
import pathlib,json,sys,subprocess,time,hashlib,shutil,os,re
v=json.load(sys.stdin);base=pathlib.Path('/opt/daemon/phoenix-next');web=base/'web';old=web.resolve();assert web.is_symlink() and old.name=='phoenix-R69.1';source=(old/'command.js').read_text();old_hash=hashlib.sha256(source.encode()).hexdigest();assert 'function nativeRecoverySection(' not in source;assert source.count('Version R69.1')==1
anchor='recovery.actions.slice(-5)';assert source.count(anchor)==1;source=source.replace(anchor,"(Array.isArray(recovery.actions)?recovery.actions:[]).slice(-5)");
anchor=" '<details><summary>Application recovery checks</summary>'";assert source.count(anchor)==1;source=source.replace(anchor," nativeRecoverySection(hosts)+\n"+anchor,1);anchor='function migrationFailureBanner(){';assert source.count(anchor)==1;source=source.replace(anchor,v['javascript']+'\n'+anchor,1);source=source.replace('Version R69.1','Version R69.2')
release=base/'releases/phoenix-R69.2';assert not release.exists();release.mkdir(mode=0o755)
for p in old.iterdir():
 if p.is_file() and p.suffix in ['.html','.js','.css'] and '.before' not in p.name:shutil.copy2(p,release/p.name)
(release/'command.js').write_text(source);p=release/'command.css';p.write_text(p.read_text()+'\n'+v['css']);p=release/'index.html';s=p.read_text();s,n=re.subn(r'(/next/command\.js\?v=)[^"\']+',r'\g<1>storage-boot-recovery-R69.2',s);assert n==1;s,n=re.subn(r'(/next/command\.css\?v=)[^"\']+',r'\g<1>storage-boot-recovery-R69.2',s);assert n==1;p.write_text(s)
for p in release.iterdir():p.chmod(0o644)
assert web.resolve()==old and hashlib.sha256((old/'command.js').read_bytes()).hexdigest()==old_hash,'Live build changed during preparation'
meta={'version':'R69.2','base_version':'R69.1','deployed_at':time.time(),'previous_web_target':os.readlink(web),'new_web_target':str(release),'files':{n:hashlib.sha256((release/n).read_bytes()).hexdigest() for n in ['command.js','command.css','index.html']},'scope':'Native Enterprise boot and archive recovery evidence in unattended-operation details; no new polling.'};(release/'release.json').write_text(json.dumps(meta,indent=2));(release/'release.json').chmod(0o644)
q=base/'web.native-recovery-new';assert not q.exists() and not q.is_symlink();q.symlink_to(release);q.replace(web)
print(json.dumps({'deployed':True,**meta,'api_restart_performed':False}))
