import importlib.util,pathlib,sys,types,unittest
from unittest.mock import patch
sys.modules.setdefault('apt',types.SimpleNamespace())
s=importlib.util.spec_from_file_location('worker',pathlib.Path(__file__).with_name('worker.py'));w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
class PolicyTests(unittest.TestCase):
 def version(self,origin,component,trusted=True,codename="trixie"):return types.SimpleNamespace(origins=[types.SimpleNamespace(origin=origin,component=component,trusted=trusted,codename=codename)])
 def test_origins(self):
  self.assertTrue(w.trusted(self.version('Debian','main')))
  self.assertTrue(w.trusted(self.version('Proxmox','pve-no-subscription')))
  self.assertFalse(w.trusted(self.version('Proxmox','pvetest')))
  self.assertFalse(w.trusted(self.version('Proxmox','pve-no-subscription',False)))
  self.assertFalse(w.trusted(self.version('Unknown','main')))
  self.assertFalse(w.trusted(self.version('Debian','main',codename='sid')))
  self.assertFalse(w.trusted(self.version('Proxmox','pve-no-subscription',codename='forky')))
 def test_quorum_required(self):
  with patch.object(w,'command',return_value='Quorate: Yes\nTotal votes: 2\n'):
   with self.assertRaisesRegex(AssertionError,'Full quorum'):w.health('forge-02')
 def test_active_task_blocks(self):
  def command(a,*args,**kwargs):
   if a[0]=='pvecm':return 'Quorate: Yes\nTotal votes: 3\n'
   if a[0]=='pvesh':return '[{"type":"vzdump"}]'
   return ''
  with patch.object(w,'command',side_effect=command),patch.object(w.subprocess,'run',return_value=types.SimpleNamespace(returncode=0)):
   with self.assertRaisesRegex(AssertionError,'Active Proxmox'):w.health('forge-02')
if __name__=='__main__':unittest.main()
