import json,unittest
from unittest.mock import patch as mocked
from patch import patch
SOURCE='''import json,subprocess,shlex
SSH=['ssh','-o','StrictHostKeyChecking=yes','root@primary']
def call(argv):
    p=subprocess.run(SSH+[shlex.join(argv)],capture_output=True,text=True,timeout=38)
    return json.loads(p.stdout)
def execute(payload):
    argv=payload['argv'];vmid=int(argv[3]);name=payload['expected_name'];gs=call(['pvesh','get','/cluster/resources'])
    if not any(g.get('vmid')==vmid and g.get('name')==name and g.get('type')=='qemu' and g.get('status')=='running' and not g.get('template') for g in gs):
        raise ValueError('Guest identity invalid')
    if argv[2]!='cmd':raise ValueError('Command invalid')
    return call(argv)
'''
class Tests(unittest.TestCase):
    def test_routing_and_command_preserved(self):
        for node in ('forge-01','forge-02'):
            ns={};exec(patch(SOURCE),ns);calls=[]
            def call(argv,owner=None):
                calls.append((argv,owner))
                return [{'vmid':900,'name':'canary','node':node,'type':'qemu','status':'running'}] if len(calls)==1 else {'success':True}
            ns['call']=call;argv=['qm','guest','cmd','900','ping']
            with mocked('pathlib.Path.read_text',return_value=json.dumps({'forge-01':'root@primary','forge-02':'root@secondary'})):
                self.assertEqual(ns['execute']({'argv':argv,'expected_name':'canary'}),{'success':True})
            self.assertEqual(calls[-1],(argv,node))
    def test_bad_identity_and_unknown_node_rejected(self):
        for change in ({'node':'unknown'},{'status':'stopped'},{'template':1},{'name':'wrong'}):
            ns={};exec(patch(SOURCE),ns)
            ns['call']=lambda argv:[dict({'vmid':900,'name':'canary','node':'forge-02','type':'qemu','status':'running'},**change)]
            with mocked('pathlib.Path.read_text',return_value='{"forge-02":"root@secondary"}'):
                with self.assertRaises(ValueError):ns['execute']({'argv':['qm','guest','cmd','900','ping'],'expected_name':'canary'})
    def test_host_key_policy_and_bad_destination(self):
        ns={};exec(patch(SOURCE),ns)
        with mocked('pathlib.Path.read_text',return_value='{"forge-02":"root@secondary"}'):
            self.assertEqual(ns['terminal_node_ssh']('forge-02'),['ssh','-o','StrictHostKeyChecking=yes','root@secondary'])
        with mocked('pathlib.Path.read_text',return_value='{"forge-02":"root@host;command"}'):
            with self.assertRaises(ValueError):ns['terminal_node_ssh']('forge-02')
    def test_repeat_rejected(self):
        with self.assertRaises(AssertionError):patch(patch(SOURCE))
if __name__=='__main__':unittest.main()
