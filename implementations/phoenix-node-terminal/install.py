"""Run on controller as root after the console node-map deployment."""
import ast,base64,json,pathlib,shlex,shutil,subprocess,time
from patch import patch

def namespace(source):
    tree=ast.parse(source)
    selected=[n for n in tree.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SSH' for t in n.targets)) or (isinstance(n,ast.FunctionDef) and n.name in ('call','execute','terminal_node_ssh'))]
    ns={'json':json,'subprocess':subprocess,'shlex':shlex,'base64':base64}
    exec(compile(ast.Module(body=selected,type_ignores=[]),'<terminal>','exec'),ns);return ns

def install():
    p=pathlib.Path('/opt/daemon/phoenix/execution/terminal_broker.py');old=p.read_text();new=patch(old);before=namespace(old);after=namespace(new)
    for node in ('forge-01','forge-02'):
        r=subprocess.run(after['terminal_node_ssh'](node)+['hostname'],capture_output=True,text=True,timeout=15)
        assert r.returncode==0 and r.stdout.strip()==node,'Strict SSH validation failed'
    # Use the deployed exact resource query, never a guest execution command.
    f=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='execute')
    resource=next(ast.literal_eval(n.value) for n in f.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='resource' for t in n.targets))
    a=before['execute']({'argv':resource});b=after['execute']({'argv':resource})
    identity=lambda rows:sorted((g.get('vmid'),g.get('node'),g.get('type')) for g in rows)
    assert identity(a)==identity(b),'Inventory changed; defer'
    pid=int(subprocess.check_output(['systemctl','show','phoenix-terminal.service','-p','MainPID','--value'],text=True));assert pid>0
    connections=subprocess.check_output(['ss','-Hntp','state','established'],text=True)
    assert ('pid='+str(pid)+',') not in connections,'Terminal request active; defer'
    processes=subprocess.check_output(['ps','-eo','pid=,ppid=,comm='],text=True)
    assert not any(int(line.split()[1])==pid for line in processes.splitlines()),'Terminal child active; defer'
    cp=pathlib.Path('/opt/daemon/phoenix/checkpoints')/('node-terminal-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/'terminal_broker.py')
    try:
        p.write_text(new)
        subprocess.run(['systemctl','restart','phoenix-terminal.service'],check=True,capture_output=True,timeout=30)
        subprocess.run(['systemctl','is-active','--quiet','phoenix-terminal.service'],check=True,timeout=10)
    except Exception:
        shutil.copy2(cp/'terminal_broker.py',p)
        subprocess.run(['systemctl','restart','phoenix-terminal.service'],check=True,capture_output=True,timeout=30)
        raise
    return {'checkpoint':str(cp),'both_strict_ssh_transports_verified':True,'resource_identity_preserved':True,'resources':len(b),'terminal_service_active':True,'guest_commands_executed':False,'vm_restart':False,'forge02_guest_acceptance':'pending: no guest on host','observed_at':time.time()}
if __name__=='__main__':print(json.dumps(install()))
