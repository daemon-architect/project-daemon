import unittest
from verify_isolated_restore import validate
class IsolationTests(unittest.TestCase):
 def base(self):return {'name':'RECOVERY-TEST-CTRL','onboot':0,'scsi0':'local-lvm:vm-994-disk-0,size=64G'}
 def test_isolated_disk(self):self.assertTrue(validate(self.base(),994,'local-lvm','RECOVERY-TEST-CTRL')['isolation_verified'])
 def test_foreign_volume(self):
  c=self.base();c['scsi0']='local-lvm:vm-523-disk-0'
  with self.assertRaises(AssertionError):validate(c,994,'local-lvm','RECOVERY-TEST-CTRL')
 def test_external_paths_rejected(self):
  for k in ['net0','hostpci0','usb0','virtiofs0','hookscript','args','ivshmem','cicustom','unused0','unused1','serial0']:
   c=self.base();c[k]='unexpected'
   with self.assertRaises(AssertionError):validate(c,994,'local-lvm','RECOVERY-TEST-CTRL')
 def test_physical_optical_drive_rejected(self):
  c=self.base();c['ide2']='cdrom,media=cdrom'
  with self.assertRaises(AssertionError):validate(c,994,'local-lvm','RECOVERY-TEST-CTRL')
 def test_production_vmid_rejected(self):
  with self.assertRaises(AssertionError):validate(self.base(),523,'local-lvm','RECOVERY-TEST-CTRL')
 def test_autoboot_rejected(self):
  c=self.base();c['onboot']=1
  with self.assertRaises(AssertionError):validate(c,994,'local-lvm','RECOVERY-TEST-CTRL')
if __name__=='__main__':unittest.main()
