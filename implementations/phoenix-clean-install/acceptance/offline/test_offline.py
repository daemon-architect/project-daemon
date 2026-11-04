import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from cleanup_owned import check_identity
BASE=Path(__file__).resolve().parent

class Ownership(unittest.TestCase):
    def values(self):
        run='1'*32;commit='2'*40;sha='3'*64
        lease={'run_id':run,'git_commit':commit,'git_archive_sha256':sha,'vmid':9911}
        config={'name':'PHOENIX-CLEAN-VERIFY','description':'phoenix-clean-acceptance:'+run,'onboot':0,'scsi0':'local-lvm:vm-9911-disk-0,size=16G','ide2':'local:iso/phoenix-clean-'+run+'.iso,media=cdrom'}
        return lease,config,run,commit,sha
    def test_exact_identity_accepted(self):check_identity(*self.values())
    def test_different_nonce_refused(self):
        args=list(self.values());args[0]=dict(args[0],run_id='9'*32)
        with self.assertRaises(ValueError):check_identity(*args)
    def test_different_source_commit_refused(self):
        args=list(self.values());args[0]=dict(args[0],git_commit='9'*40)
        with self.assertRaises(ValueError):check_identity(*args)
    def test_different_archive_refused(self):
        args=list(self.values());args[0]=dict(args[0],git_archive_sha256='9'*64)
        with self.assertRaises(ValueError):check_identity(*args)
    def test_other_vm_id_refused(self):
        args=list(self.values());args[0]=dict(args[0],vmid=100)
        with self.assertRaises(ValueError):check_identity(*args)
    def test_persistent_or_networked_guest_refused(self):
        for change in [{'onboot':1},{'net0':'virtio,bridge=example'},{'description':'unrelated'}]:
            args=list(self.values());args[1]=dict(args[1],**change)
            with self.assertRaises(ValueError):check_identity(*args)
    def test_foreign_disk_or_iso_refused(self):
        for change in [{'scsi0':'local-lvm:vm-100-disk-0'},{'ide2':'local:iso/other.iso,media=cdrom'},{'efidisk0':'external:vm-9911-disk-9'}]:
            args=list(self.values());args[1]=dict(args[1],**change)
            with self.assertRaises(ValueError):check_identity(*args)

class CachedIndexParser(unittest.TestCase):
    def parse(self,lines,version='1',digest='a'*64):
        tree=ast.parse((BASE/'verify_cache.py').read_text());node=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='accept');ns={'wanted':{('sample',version):digest},'index_hits':{}};exec(compile(ast.Module(body=[node],type_ignores=[]),'actual-index-parser','exec'),ns);ns['accept'](lines);return ns['index_hits']
    def test_actual_byte_index_record_matches(self):self.assertEqual(len(self.parse([b'Package: sample\n',b'Version: 1\n',b'SHA256: '+b'a'*64+b'\n'])),1)
    def test_wrong_digest_refused(self):self.assertEqual(self.parse([b'Package: sample\n',b'Version: 1\n',b'SHA256: '+b'b'*64+b'\n']),{})
    def test_wrong_version_refused(self):self.assertEqual(self.parse([b'Package: sample\n',b'Version: 2\n',b'SHA256: '+b'a'*64+b'\n']),{})
    def test_wrong_package_refused(self):self.assertEqual(self.parse([b'Package: other\n',b'Version: 1\n',b'SHA256: '+b'a'*64+b'\n']),{})

class FactoryScript(unittest.TestCase):
    def script(self):
        tree=ast.parse((BASE/'create_guest.py').read_text());node=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='script' for x in n.targets));return ast.literal_eval(node.value)
    def test_embedded_shell_syntax(self):self.assertEqual(subprocess.run(['bash','-n'],input=self.script(),text=True,capture_output=True).returncode,0)
    def test_failed_independent_step_does_not_stop_later_steps(self):
        script=self.script();start=script.index('step() {');end=script.index('\nstep base',start);function=script[start:end]
        with tempfile.TemporaryDirectory() as d:
            function=function.replace('/root/acceptance-results',d);body='set -eu\n'+function+'\nstep failed sh -c "exit 7"\nstep next true\n';p=subprocess.run(['bash'],input=body,text=True,capture_output=True);self.assertEqual(p.returncode,0);self.assertEqual((Path(d)/'failed.rc').read_text(),'7');self.assertEqual((Path(d)/'next.rc').read_text(),'0')
    def test_pinned_cache_has_no_duplicate_or_path_escape(self):
        rows=json.loads((BASE/'cached-packages.json').read_text());self.assertEqual(len(rows),13);self.assertEqual(len({x['file'] for x in rows}),13)
        for r in rows:self.assertEqual(Path(r['file']).name,r['file']);self.assertRegex(r['sha256'],r'^[0-9a-f]{64}$');self.assertEqual(set(r),{'file','package','version','sha256'})
    def test_probe_compiles_without_running(self):compile((BASE/'verify_guest.py').read_text(),'verify-guest','exec')

if __name__=='__main__':unittest.main()
