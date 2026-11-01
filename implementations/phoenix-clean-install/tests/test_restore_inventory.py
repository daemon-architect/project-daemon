import ast,json,pathlib,subprocess,types,unittest,tempfile
from unittest.mock import patch
HERE=pathlib.Path(__file__).parent
SOURCE=HERE/'infrastructure_inventory_reconciled.py' if (HERE/'infrastructure_inventory_reconciled.py').exists() else HERE.parent/'payload/opt/daemon/phoenix/api/infrastructure_inventory.py'
def snippet():
 tree=ast.parse(SOURCE.read_text());node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROXMOX_READ_SCRIPT' for t in n.targets));text=ast.literal_eval(node.value);a=text.index('restore_assurance = {');inside=ast.parse(text);projection=ast.literal_eval(next(n.value for n in inside.body if isinstance(n,ast.Assign) and any(getattr(x,'id',None)=='RESTORE_PROJECTION_SOURCE' for x in n.targets)));return 'RESTORE_PROJECTION_SOURCE = '+repr(projection)+'\n'+text[a:text.index('pools = ',a)]
class InventoryRestoreContracts(unittest.TestCase):
 def status(self):
  return {'available':True,'observed_at':1000,'state':'healthy','schedule':'Weekly rotation','profiles':[{'id':name,'source_vmid':vmid,'last_test':{'state':'verified','verified_at':990,'cleanup':'temporary_vm_removed','network_disconnected':True,'checks':[{'name':'Restored operating system readable','passed':True}]}} for name,vmid in [('log',521),('ctrl',523),('wazuh',525),('mon',522)]],'automation':{'rotation':{'enabled':True,'active':True,'future_deadline':True}}}
 def run_case(self,value=None,error=None):
  ns={'subprocess':subprocess,'json':json,'errors':[]}
  with tempfile.TemporaryDirectory() as root,patch.object(subprocess,'run',side_effect=error,return_value=types.SimpleNamespace(stdout=json.dumps(value))):
   ns['Path']=lambda _:pathlib.Path(root);exec(compile(snippet(),'restore-inventory-contract','exec'),ns)
  return ns
 def test_all_four_real_profile_identities_are_preserved(self):
  out=self.run_case(self.status());self.assertEqual({x['source_vmid'] for x in out['restore_verifications']},{521,522,523,525});self.assertEqual(out['restore_verification']['source_vmid'],522);self.assertTrue(all(x['isolation_verified'] and x['guest_checks']['root_readable'] for x in out['restore_verifications']));self.assertEqual(out['restore_schedule']['interval_days'],7)
 def test_elapsed_native_deadline_never_becomes_active_schedule(self):
  value=self.status();value['automation']['rotation']['future_deadline']=False;out=self.run_case(value);self.assertEqual(out['restore_schedule']['timer']['ActiveState'],'inactive')
 def test_failed_native_query_does_not_reuse_old_accepted_receipt(self):
  out=self.run_case(error=subprocess.CalledProcessError(1,['native-status']));self.assertEqual(out['restore_verifications'],[]);self.assertEqual(out['restore_schedule'],{});self.assertTrue(out['errors'])
if __name__=='__main__':unittest.main()
