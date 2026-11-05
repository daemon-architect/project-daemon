import copy,hashlib,importlib.util,json,pathlib,stat,types,unittest
spec=importlib.util.spec_from_file_location('policy_verifier',pathlib.Path(__file__).with_name('verify.py'));v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
M=json.loads(pathlib.Path(__file__).with_name('MANIFEST.json').read_text())
class PolicyTests(unittest.TestCase):
 def reader(self,p):
  r=next(x for x in M['files'] if str(p).endswith(x['path']));data=(pathlib.Path(__file__).parent/r['source']).read_bytes();return data,types.SimpleNamespace(st_mode=stat.S_IFREG|r['mode'])
 def test_exact_bundle(self):self.assertEqual(v.verify_files('/owned',M,self.reader)['exact_files'],10)
 def test_unreviewed_antivirus_setting(self):
  def reader(p):
   raw,meta=self.reader(p)
   if str(p).endswith('/etc/freshclam.conf'):raw+=b'HTTPProxyServer unreviewed.example\n'
   return raw,meta
  with self.assertRaisesRegex(v.Review,'active_configuration_difference'):v.verify_files('/owned',M,reader)
 def test_duplicate(self):
  d=copy.deepcopy(M);d['files'][1]=d['files'][0]
  with self.assertRaises(v.Review):v.validate_manifest(d)
 def test_escape(self):
  d=copy.deepcopy(M);d['files'][0]['source']='../escape'
  with self.assertRaises(v.Review):v.validate_manifest(d)
 def test_hash(self):
  d=copy.deepcopy(M);d['files'][0]['sha256']='0'*64
  with self.assertRaises(v.Review):v.verify_files('/owned',d,self.reader)
 def test_mode(self):
  d=copy.deepcopy(M);d['files'][0]['mode']=420 if d['files'][0]['mode']==384 else 384
  with self.assertRaises(v.Review):v.verify_files('/owned',d,self.reader)
 def test_relative_root(self):
  with self.assertRaises(v.Review):v.verify_files('relative',M,self.reader)
 def runner(self,args):
  table={'modprobe':'\n'.join('blacklist '+x for x in v.MODULES),'augenrules':'No change','auditctl':'enabled 1\nfailure 1\n','getenforce':'Enforcing\n'};return types.SimpleNamespace(returncode=0,stdout=table[args[0]],stderr='')
 def test_effective_blacklist(self):self.assertEqual(v.native_checks(self.runner,lambda:'')['autoload_blacklists'],8)
 def test_loaded(self):
  with self.assertRaisesRegex(v.Review,'blacklisted_module_loaded'):v.native_checks(self.runner,lambda:'sctp 100 0 - Live')
 def test_install_false_is_not_blacklist(self):
  def run(a):return types.SimpleNamespace(returncode=0,stdout='\n'.join('install '+m+' /bin/false' for m in v.MODULES),stderr='')
  with self.assertRaisesRegex(v.Review,'autoload_policy_difference'):v.native_checks(run,lambda:'')
 def test_command_failure(self):
  def run(a):return types.SimpleNamespace(returncode=1,stdout='',stderr='')
  with self.assertRaisesRegex(v.Review,'module_policy_unavailable'):v.native_checks(run,lambda:'')
 def test_audit_inactive(self):
  def run(a):return types.SimpleNamespace(returncode=0,stdout='enabled 0',stderr='') if a[0]=='auditctl' else self.runner(a)
  with self.assertRaisesRegex(v.Review,'kernel_audit_unavailable'):v.native_checks(run,lambda:'')
 def test_selinux_permissive(self):
  def run(a):return types.SimpleNamespace(returncode=0,stdout='Permissive',stderr='') if a[0]=='getenforce' else self.runner(a)
  with self.assertRaisesRegex(v.Review,'selinux_not_enforcing'):v.native_checks(run,lambda:'')
if __name__=='__main__':unittest.main()
