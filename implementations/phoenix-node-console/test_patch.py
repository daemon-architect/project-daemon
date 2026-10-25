import ast, asyncio, json, unittest
from unittest.mock import patch as mockpatch
from patch import patch, HELPERS

SOURCE = '''import asyncio,json
SSH=['ssh','-o','StrictHostKeyChecking=yes','root@host-one']
async def target(vmid,name):
    p=await asyncio.create_subprocess_exec(*SSH,'resources')
    out,_=await p.communicate()
    if not any(g.get('vmid')==vmid and g.get('name')==name and g.get('type')=='qemu' and g.get('status')=='running' and not g.get('template') for g in json.loads(out)):
        raise ValueError('Guest rejected')
    config_proc=await asyncio.create_subprocess_exec(*SSH,'pvesh get /nodes/forge-01/qemu/'+str(vmid)+'/config --output-format json')
    config_out,_=await config_proc.communicate()
    config=json.loads(config_out)
    display=config.get('vga','std')
    if display=='serial0':return {'mode':'serial','device':display}
    return {'mode':'graphical'}
async def stream(request):
    proc=await asyncio.create_subprocess_exec(*SSH,command)
'''
class Result:
    def __init__(self,data):self.data=data
    async def communicate(self):return json.dumps(self.data).encode(),b''
class Tests(unittest.TestCase):
    def test_routing_and_ticket_owner(self):
        for node in ('forge-01','forge-02'):
            for config in ({'vga':'std'},{'vga':'serial0'}):
                ns={};exec(patch(SOURCE),ns);calls=[]
                async def run(*args):
                    calls.append(args)
                    return Result([{'vmid':900,'name':'canary','node':node,'type':'qemu','status':'running'}] if len(calls)==1 else config)
                with mockpatch('asyncio.create_subprocess_exec',run),mockpatch('pathlib.Path.read_text',return_value=json.dumps({'forge-01':'root@host-one','forge-02':'root@host-two'})):
                    answer=asyncio.run(ns['target'](900,'canary'))
                    self.assertEqual(answer['node'],node)
                    self.assertIn('/nodes/'+node+'/qemu/900/config',calls[1][-1])
    def test_wrong_identity_stopped_template_and_unknown_host(self):
        baseline={'vmid':900,'name':'canary','node':'forge-02','type':'qemu','status':'running'}
        for changes in ({'name':'other'},{'status':'stopped'},{'template':1},{'node':'untrusted'}):
            ns={};exec(patch(SOURCE),ns)
            async def run(*args):return Result([{**baseline,**changes}])
            with mockpatch('asyncio.create_subprocess_exec',run),mockpatch('pathlib.Path.read_text',return_value='{}'):
                with self.assertRaises(ValueError):asyncio.run(ns['target'](900,'canary'))
    def test_stream_uses_ticket_node_and_preserves_host_key_policy(self):
        result=patch(SOURCE)
        self.assertIn("*console_node_ssh(session['node'])",result)
        ns={};exec(result,ns)
        with mockpatch('pathlib.Path.read_text',return_value='{"forge-02":"root@host-two"}'):
            self.assertEqual(ns['console_node_ssh']('forge-02'),['ssh','-o','StrictHostKeyChecking=yes','root@host-two'])
    def test_bad_destination_and_repeat_rejected(self):
        ns={};exec(patch(SOURCE),ns)
        with mockpatch('pathlib.Path.read_text',return_value='{"forge-02":"root@host;command"}'):
            with self.assertRaises(ValueError):ns['console_node_ssh']('forge-02')
        with self.assertRaises(AssertionError):patch(patch(SOURCE))
if __name__=='__main__':unittest.main()
