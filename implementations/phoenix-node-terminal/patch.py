"""Resolve terminal guest commands at the broker's execution boundary."""
import ast
HELPER = '''
def terminal_node_ssh(node):
    import pathlib
    import re
    mapping = json.loads(pathlib.Path('/etc/daemon/phoenix-console-nodes.json').read_text())
    if node not in ('forge-01', 'forge-02') or node not in mapping:
        raise ValueError('Terminal host is not accepted')
    destination = mapping[node]
    if not isinstance(destination, str) or not re.fullmatch(r'root@[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}', destination):
        raise ValueError('Invalid terminal host configuration')
    return SSH[:-1] + [destination]
'''
def patch(source):
    tree=ast.parse(source)
    assert not any(isinstance(n,ast.FunctionDef) and n.name=='terminal_node_ssh' for n in tree.body),'Already installed'
    call=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='call')
    assert len(call.args.args)==1
    call.args.args.append(ast.arg(arg='node'));call.args.defaults.append(ast.Constant(None))
    run=next(n for n in ast.walk(call) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='run')
    assert isinstance(run.args[0],ast.BinOp) and isinstance(run.args[0].left,ast.Name) and run.args[0].left.id=='SSH'
    run.args[0].left=ast.parse('SSH if node is None else terminal_node_ssh(node)',mode='eval').body
    execute=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='execute')
    guard=next(n for n in execute.body if isinstance(n,ast.If) and isinstance(n.test,ast.UnaryOp) and isinstance(n.test.operand,ast.Call) and isinstance(n.test.operand.func,ast.Name) and n.test.operand.func.id=='any')
    generator=guard.test.operand.args[0];assert isinstance(generator,ast.GeneratorExp)
    comprehension=ast.ListComp(elt=ast.Name(id='g',ctx=ast.Load()),generators=generator.generators);comprehension.generators[0].ifs.append(generator.elt)
    selection=ast.Assign(targets=[ast.Name(id='matches',ctx=ast.Store())],value=comprehension)
    guard.test=ast.parse('len(matches) != 1',mode='eval').body
    execute.body.insert(execute.body.index(guard),selection)
    index=execute.body.index(guard)
    execute.body[index+1:index+1]=ast.parse("node = matches[0].get('node')\nterminal_node_ssh(node)\n").body
    last=execute.body[-1];assert isinstance(last,ast.Return) and isinstance(last.value,ast.Call) and isinstance(last.value.func,ast.Name) and last.value.func.id=='call'
    assert len(last.value.args)==1
    last.value.args.append(ast.Name(id='node',ctx=ast.Load()))
    lines=source.splitlines(True)
    for n in sorted((call,execute),key=lambda n:n.lineno,reverse=True):lines[n.lineno-1:n.end_lineno]=[ast.unparse(ast.fix_missing_locations(n))+'\n']
    result=''.join(lines);marker=next(n.lineno for n in ast.parse(result).body if isinstance(n,ast.FunctionDef) and n.name=='call')
    lines=result.splitlines(True);lines[marker-1:marker-1]=[HELPER+'\n'];result=''.join(lines);compile(result,'terminal_broker.py','exec');return result
