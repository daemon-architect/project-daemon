"""Run as root on controller with a protected, verified node-map JSON argument."""
import ast, asyncio, json, os, pathlib, shutil, subprocess, sys, time
from patch import patch

def target_namespace(source):
    tree=ast.parse(source)
    selected=[n for n in tree.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SSH' for t in n.targets)) or (isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ('target','console_node_ssh'))]
    ns={'asyncio':asyncio,'json':json}
    exec(compile(ast.Module(body=selected,type_ignores=[]),'<console-target>','exec'),ns)
    return ns

def install(mapping):
    p=pathlib.Path('/opt/daemon/phoenix/execution/console_gateway.py');old=p.read_text();new=patch(old)
    prior=target_namespace(old)
    assert set(mapping)=={'forge-01','forge-02'}
    import re
    for name,destination in mapping.items():
        assert isinstance(destination,str) and re.fullmatch(r'root@[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}',destination)
        r=subprocess.run(prior['SSH'][:-1]+[destination,'hostname'],capture_output=True,text=True,timeout=15)
        assert r.returncode==0 and r.stdout.strip()==name,'Strict SSH transport validation failed'
    pid=int(subprocess.check_output(['systemctl','show','phoenix-console.service','-p','MainPID','--value'],text=True))
    assert pid>0
    connections=subprocess.check_output(['ss','-Hntp','state','established'],text=True)
    assert ('pid='+str(pid)+',') not in connections,'Console connection active; defer deployment'
    processes=subprocess.check_output(['ps','-eo','pid=,ppid=,comm='],text=True)
    assert not any(int(line.split()[1])==pid for line in processes.splitlines()),'Console child active; defer deployment'
    checkpoint=pathlib.Path('/opt/daemon/phoenix/checkpoints')/('node-console-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700)
    shutil.copy2(p,checkpoint/'console_gateway.py')
    config=pathlib.Path('/etc/daemon/phoenix-console-nodes.json');had_config=config.exists()
    if had_config:shutil.copy2(config,checkpoint/config.name)
    config.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(config,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as f:json.dump(mapping,f)
    os.chmod(config,0o600)
    service_changed=False
    try:
        candidate=target_namespace(new)
        snapshot=json.loads(pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json').read_text())
        guest=next(g for g in snapshot['guests'] if g.get('type')=='qemu' and g.get('status')=='running' and not g.get('template') and g.get('node')=='forge-01')
        before=asyncio.run(prior['target'](guest['vmid'],guest['name']))
        after=asyncio.run(candidate['target'](guest['vmid'],guest['name']))
        assert after.pop('node')=='forge-01' and after==before,'Console mode changed'
        # Recheck immediately before the brief console-only service reload.
        connections=subprocess.check_output(['ss','-Hntp','state','established'],text=True)
        assert ('pid='+str(pid)+',') not in connections,'Console became active; defer'
        p.write_text(new)
        service_changed=True
        subprocess.run(['systemctl','restart','phoenix-console.service'],check=True,capture_output=True,timeout=30)
        subprocess.run(['systemctl','is-active','--quiet','phoenix-console.service'],check=True,timeout=10)
    except Exception:
        shutil.copy2(checkpoint/'console_gateway.py',p)
        if had_config:shutil.copy2(checkpoint/config.name,config)
        else:config.unlink(missing_ok=True)
        if service_changed:
            subprocess.run(['systemctl','restart','phoenix-console.service'],check=True,capture_output=True,timeout=30)
        raise
    return {'checkpoint':str(checkpoint),'strict_transport_both_hosts':True,'existing_guest_mode_preserved':True,'service_active':True,'application_vms_restarted':False,'forge02_console_acceptance':'routing tests only; no guest on host','observed_at':time.time()}
if __name__=='__main__':
    print(json.dumps(install(json.loads(pathlib.Path(sys.argv[1]).read_text()))))
