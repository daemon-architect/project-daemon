"""Keep local execution on its accepted host until node-two placement passes."""
import ast

GUARD = """if guest.get('node') != 'forge-01':
    raise ValueError('Guest action unavailable: owning host has not passed execution acceptance')
"""

def patch(source):
    tree=ast.parse(source)
    f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='execute')
    if 'owning host has not passed execution acceptance' in source:
        raise ValueError('Already installed')
    index=next(i for i,n in enumerate(f.body) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='guest' for x in n.targets))
    guard=f.body[index+1]
    assert isinstance(guard,ast.If) and isinstance(guard.body[0],ast.Raise)
    assert "guest.get('type')" in ast.unparse(guard) and "guest.get('template')" in ast.unparse(guard)
    lines=source.splitlines(True)
    lines[guard.end_lineno:guard.end_lineno]=['    '+line+'\n' for line in GUARD.splitlines()]
    result=''.join(lines);compile(result,'worker.py','exec');return result

if __name__=='__main__':
    import pathlib,shutil,subprocess,time
    state=subprocess.check_output(['systemctl','show','phoenix-operations.service','-p','ActiveState','--value'],text=True).strip()
    assert state=='inactive','Operations worker is active; defer'
    command=subprocess.check_output(['systemctl','show','phoenix-operations.service','-p','ExecStart','--value'],text=True)
    p=pathlib.Path('/opt/daemon/phoenix/execution/worker.py');assert str(p) in command
    old=p.read_text();new=patch(old)
    cp=pathlib.Path('/opt/daemon/phoenix/checkpoints')/('node-action-guard-'+str(time.time_ns()));cp.mkdir(mode=0o700);shutil.copy2(p,cp/'worker.py')
    p.write_text(new)
    print('Owner guard installed; next worker invocation loads it. Rollback: '+str(cp/'worker.py'))
