"""Preserve console authorization/tickets; route using verified guest ownership."""
import ast

HELPERS = '''
def console_node_ssh(node):
    import pathlib
    import re
    mapping = json.loads(pathlib.Path('/etc/daemon/phoenix-console-nodes.json').read_text())
    if node not in ('forge-01', 'forge-02') or node not in mapping:
        raise ValueError('Console host is not accepted')
    destination = mapping[node]
    if not isinstance(destination, str) or not re.fullmatch(r'root@[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}', destination):
        raise ValueError('Invalid console host configuration')
    return SSH[:-1] + [destination]
'''

def patch(source):
    tree = ast.parse(source)
    assert not any(isinstance(n, ast.FunctionDef) and n.name == 'console_node_ssh' for n in tree.body), 'Already installed'
    target = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'target')
    guard = next(n for n in target.body if isinstance(n, ast.If) and isinstance(n.test, ast.UnaryOp) and isinstance(n.test.operand, ast.Call) and isinstance(n.test.operand.func, ast.Name) and n.test.operand.func.id == 'any')
    generator = guard.test.operand.args[0]
    assert isinstance(generator, ast.GeneratorExp)
    # Existing identity/type/running/template predicate stays intact.
    comprehension = ast.ListComp(elt=ast.Name(id='g', ctx=ast.Load()), generators=generator.generators)
    comprehension.generators[0].ifs.append(generator.elt)
    select = ast.Assign(targets=[ast.Name(id='matches',ctx=ast.Store())], value=comprehension)
    guard.test = ast.parse('len(matches) != 1',mode='eval').body
    index = target.body.index(guard)
    target.body.insert(index,select)
    index = target.body.index(guard)
    target.body[index+1:index+1] = ast.parse("node = matches[0].get('node')\nconsole_node_ssh(node)\n").body
    config = next(n for n in target.body if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id=='config_proc' for t in n.targets))
    call = config.value.value
    assert isinstance(config.value,ast.Await) and isinstance(call,ast.Call)
    assert any(isinstance(n,ast.Constant) and isinstance(n.value,str) and '/nodes/forge-01/' in n.value for n in ast.walk(call))
    call.args[1] = ast.parse("'pvesh get /nodes/' + node + '/qemu/' + str(vmid) + '/config --output-format json'",mode='eval').body
    returns=0
    for n in ast.walk(target):
        if isinstance(n,ast.Return) and isinstance(n.value,ast.Dict):
            n.value.keys.append(ast.Constant('node'));n.value.values.append(ast.Name(id='node',ctx=ast.Load()));returns+=1
    assert returns==2
    stream=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='stream')
    count=0
    for n in ast.walk(stream):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='create_subprocess_exec':
            assert isinstance(n.args[0],ast.Starred) and isinstance(n.args[0].value,ast.Name) and n.args[0].value.id=='SSH'
            n.args[0].value=ast.parse("console_node_ssh(session['node'])",mode='eval').body;count+=1
    assert count==1
    # Rewrite only the two functions, preserving all other source and policy.
    lines=source.splitlines(True)
    for n in sorted((target,stream),key=lambda n:n.lineno,reverse=True):
        lines[n.lineno-1:n.end_lineno]=[ast.unparse(ast.fix_missing_locations(n))+'\n']
    result=''.join(lines)
    # Helpers before target, after module imports/constants.
    marker=next(n.lineno for n in ast.parse(result).body if isinstance(n,ast.AsyncFunctionDef) and n.name=='target')
    lines=result.splitlines(True);lines[marker-1:marker-1]=[HELPERS+'\n'];result=''.join(lines)
    compile(result,'console_gateway.py','exec')
    return result
