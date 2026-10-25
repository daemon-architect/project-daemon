"""Update only embedded inventory node routing; preserve field allowlists."""
import ast

HELPERS = '''
def inventory_node(value):
    if value not in ('forge-01', 'forge-02'):
        raise ValueError('Unsupported inventory node')
    return value

def inventory_config_path(item, kind, vmid):
    if kind not in ('qemu', 'lxc') or not str(vmid).isdigit():
        raise ValueError('Invalid guest configuration identity')
    return Path('/etc/pve/nodes') / inventory_node(item.get('node')) / ('qemu-server' if kind == 'qemu' else 'lxc') / (str(vmid) + '.conf')

def inventory_agent_command(guest):
    vmid = guest.get('vmid')
    if not str(vmid).isdigit():
        raise ValueError('Invalid guest identity')
    return ['pvesh', 'get', '/nodes/' + inventory_node(guest.get('node')) + '/qemu/' + str(vmid) + '/agent/network-get-interfaces', '--output-format', 'json']
'''

def patch(source):
    tree = ast.parse(source)
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PROXMOX_READ_SCRIPT' for t in n.targets))
    script = assignment.value.value
    if 'def inventory_node(' in script:
        raise ValueError('Already patched')
    class Routing(ast.NodeTransformer):
        paths = 0
        commands = 0
        responses = 0
        def visit_Assign(self, n):
            if any(isinstance(t, ast.Name) and t.id == 'path' for t in n.targets) and any(isinstance(v, ast.Constant) and v.value == '/etc/pve/nodes/forge-01' for v in ast.walk(n.value)):
                n.value = ast.parse('inventory_config_path(item, kind, vmid)', mode='eval').body
                self.paths += 1
            return self.generic_visit(n)
        def visit_FunctionDef(self, n):
            if n.name != 'observe_addresses':
                return self.generic_visit(n)
            for child in ast.walk(n):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute) and child.func.attr == 'run' and child.args and isinstance(child.args[0], ast.List):
                    values = child.args[0].elts
                    if values and isinstance(values[0], ast.Constant) and values[0].value == 'qm':
                        child.args[0] = ast.parse('inventory_agent_command(g)', mode='eval').body
                        self.commands += 1
                if isinstance(child, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'interfaces' for t in child.targets):
                    child.value = ast.Subscript(value=child.value, slice=ast.Constant('result'), ctx=ast.Load())
                    self.responses += 1
            return self.generic_visit(n)
    routing = Routing()
    changed = routing.visit(ast.parse(script))
    assert (routing.paths, routing.commands, routing.responses) == (1, 1, 1)
    changed.body = ast.parse(HELPERS).body + changed.body
    result = ast.unparse(ast.fix_missing_locations(changed)) + '\n'
    compile(result, '<inventory>', 'exec')
    lines = source.splitlines(True)
    output = ''.join(lines[:assignment.lineno-1]) + 'PROXMOX_READ_SCRIPT = ' + repr(result) + '\n' + ''.join(lines[assignment.end_lineno:])
    compile(output, '<module>', 'exec')
    return output
