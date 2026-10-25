#!/usr/bin/env python3
# Run on the Phoenix controller as root after reviewing the runbook.
import pathlib,json,sys,ast,time,shutil,subprocess,runpy,os,difflib
root=pathlib.Path(__file__).resolve().parent;v={'collector':(root/'collect-hosts.py').read_text(),'panel':(root/'panel.js').read_text()};p=pathlib.Path('/opt/daemon/phoenix/api/infrastructure_inventory.py');old=p.read_text();tree=ast.parse(old)
a=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='PROXMOX_READ_SCRIPT' for x in n.targets));script=a.value.value;st=ast.parse(script)
last=next(n for n in reversed(st.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='print')
assert 'cluster_hosts' not in script
value=last.value.args[0].args[0];assert isinstance(value,ast.Dict)
value.keys.append(ast.Constant(value='hosts'));value.values.append(ast.Name(id='cluster_hosts',ctx=ast.Load()))
lines=script.splitlines(True);newscript='import re\n'+''.join(lines[:last.lineno-1])+v['collector']+'\n'+ast.unparse(last)+'\n'+''.join(lines[last.end_lineno:]);compile(newscript,'cluster_collector','exec')
module=old.splitlines(True);new=''.join(module[:a.lineno-1])+'PROXMOX_READ_SCRIPT = '+repr(newscript)+'\n'+''.join(module[a.end_lineno:]);compile(new,str(p),'exec')
cp=pathlib.Path('/opt/daemon/phoenix/checkpoints')/('cluster-inventory-'+str(time.time_ns()));cp.mkdir(mode=0o700);(cp/p.name).write_text(old)
candidate=cp/'candidate.py';candidate.write_text(new);sys.path.insert(0,str(p.parent));m=runpy.run_path(str(candidate),run_name='inventory_validation');payload=m['collect']();hosts=payload.get('hosts',[]);assert sorted(x['node'] for x in hosts)==['forge-01','forge-02'];assert all(x['status']=='online' and x.get('storage') for x in hosts);assert payload.get('guests')
web=pathlib.Path('/opt/daemon/phoenix-next/web');previous=web.resolve();release=web.parent/'releases'/'phoenix-R68';assert not release.exists();shutil.copytree(previous,release)
f=release/'command.js';js=f.read_text();assert js.count('Version R67')==1;js=js.replace('Version R67','Version R68')+'\n'+v['panel'];f.write_text(js)
subprocess.run(['node','--check',str(f)],check=True,capture_output=True,timeout=20)
p.write_text(new)
try:
 subprocess.run(['systemctl','start','phoenix-inventory.service'],check=True,capture_output=True,timeout=90)
 snapshot=json.loads(pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json').read_text());assert len(snapshot.get('hosts',[]))==2
 link=web.parent/'web.next';assert not link.exists();link.symlink_to(release);os.replace(link,web)
except Exception:
 p.write_text(old);raise
receipt={'release':'R68','checkpoint':str(cp),'previous_release':str(previous),'hosts':[{'name':x['node'],'status':x['status'],'storage_count':len(x.get('storage',[])),'network_count':len(x.get('network',[]))} for x in hosts],'guest_count_preserved':len(payload['guests']),'syntax_checked':True,'observed_at':time.time(),'service_restart_required':False}
(cp/'receipt.json').write_text(json.dumps(receipt));print(json.dumps(receipt))
