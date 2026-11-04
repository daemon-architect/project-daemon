import importlib.util
from pathlib import Path
import tempfile
import time
import os
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('verify_native',Path(__file__).with_name('verify_native.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class AcceptanceTests(unittest.TestCase):
 def run_case(self,resume=False,completed=True,recent=True,query_ok=True,body=None,status_rc=0,cluster_ok=True):
  with tempfile.TemporaryDirectory() as root:
   root=Path(root);(root/'version').write_text('3.4.0');(root/'log').write_text('### soup has been served at Wed Nov 4 12:00:00 UTC 2026 ###\n' if completed else 'Updating\n')
   (root/'log').chmod(0o600)
   if resume:(root/'resume').write_text('3.3.0')
   paths={'/etc/soversion':root/'version','/etc/sopostversion':root/'resume','/root/soup.log':root/'log'}
   def es(path,body=None):
    if path=='_cluster/health':return cluster_ok,{'status':'green','number_of_nodes':1,'unassigned_shards':0}
    if path.startswith('_nodes'):return True,{'nodes':{'fixture':{'version':'9.4.8'}}}
    value={'hits':{'total':{'value':20,'relation':'eq'}},'timed_out':False,'_shards':{'failed':0},'aggregations':{'datasets':{'buckets':[{'key':'zeek.conn','doc_count':20}]}}}
    return query_ok,overridden if overridden is not None else value
   overridden=body
   def command(args,timeout=45):
    if args[0]=='date':return 0,str(int(time.time()) if recent else 1)
    return status_rc,'This onion is ready'
   original_lstat=Path.lstat
   def root_lstat(p):
    st=original_lstat(p)
    if p==root/'log':
     values=list(st);values[4]=0;return os.stat_result(values)
    return st
   with patch.object(Path,'lstat',root_lstat),patch.object(m,'Path',side_effect=lambda p:paths[p]),patch.object(m,'es',side_effect=es),patch.object(m,'command',side_effect=command):return m.collect('3.4.0',time.time()-1)
 def test_complete_native_snapshot(self):self.assertTrue(self.run_case()['vendor_application_snapshot_accepted'])
 def test_written_version_with_resume_is_incomplete(self):self.assertFalse(self.run_case(resume=True)['vendor_application_snapshot_accepted'])
 def test_running_log_is_incomplete(self):self.assertFalse(self.run_case(completed=False)['vendor_application_snapshot_accepted'])
 def test_old_completion_in_newly_touched_log_is_not_new_acceptance(self):self.assertFalse(self.run_case(recent=False)['vendor_application_snapshot_accepted'])
 def test_failed_status_cannot_pass(self):self.assertFalse(self.run_case(status_rc=1)['vendor_application_snapshot_accepted'])
 def test_cluster_query_failure_cannot_be_overwritten_by_later_success(self):self.assertFalse(self.run_case(cluster_ok=False)['vendor_application_snapshot_accepted'])
 def test_partial_or_malformed_search_cannot_pass(self):
  for body in [{'timed_out':True},{'hits':{'total':2},'aggregations':[],'_shards':[]},{'hits':{'total':{'value':True,'relation':'eq'}},'timed_out':False,'_shards':{'failed':0}}]:
   with self.subTest(body=body):self.assertFalse(self.run_case(body=body)['vendor_application_snapshot_accepted'])
 def test_failed_search_cannot_pass(self):self.assertFalse(self.run_case(query_ok=False)['vendor_application_snapshot_accepted'])

if __name__=='__main__':unittest.main()
