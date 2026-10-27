import pathlib,tempfile,unittest
from types import SimpleNamespace
import persistent_timer_holds as h

class Holds(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.calls=[];self.states={};self.disabled=set()
 def tearDown(self):self.tmp.cleanup()
 def command(self,args,**kw):
  self.calls.append(args);verb=args[1];unit=args[2] if len(args)>2 else ''
  if verb=='stop':self.states[unit]='inactive'
  if verb=='start':self.states[unit]='active'
  out=''
  if verb=='show':
   out=self.states.get(unit,'active') if '--value' in args else 'ActiveState='+self.states.get(unit,'active')+'\nUnitFileState='+('disabled' if unit in self.disabled else 'enabled')+'\n'
  return SimpleNamespace(stdout=out)
 def apply(self,resume=(),held=()):return h.synchronize({'units':list(resume),'held':list(held)},unit_root=self.root/'units',marker_root=self.root/'markers',run=self.command,require_root=False)
 def test_active_timer_stopped_and_boot_hold_persists(self):
  u='daemon-hypervisor-updates.timer';r=self.apply(held=[u]);self.assertTrue(r['held_verified'][0]['persistent_boot_hold']);p=self.root/'units'/(u+'.d')/h.SUFFIX;self.assertIn('ConditionPathExists=!',p.read_text());self.assertTrue((self.root/'markers'/u).exists());self.assertEqual(self.states[u],'inactive')
 def test_repeat_enforces_stop_without_reloading_unchanged_units(self):
  u='daemon-enterprise-update-cycle.timer';self.apply(held=[u]);self.calls.clear();self.states[u]='active';self.apply(held=[u]);self.assertIn(['systemctl','stop',u],self.calls);self.assertNotIn(['systemctl','daemon-reload'],self.calls)
 def test_released_hold_restores_only_originally_enabled_timer(self):
  u='daemon-threadfin-update.timer';self.apply(held=[u]);r=self.apply(resume=[u]);self.assertEqual(r['units'][0]['state'],'active');self.assertFalse((self.root/'markers'/u).exists());self.assertFalse((self.root/'units'/(u+'.d')/h.SUFFIX).exists())
 def test_disabled_policy_preserved(self):
  u='daemon-threadfin-update.timer';self.disabled.add(u);r=self.apply(resume=[u]);self.assertEqual(r['units'][0]['state'],'policy_hold_disabled');self.assertNotIn(['systemctl','start',u],self.calls)
 def test_no_service_stop_or_enable_disable_command(self):
  self.apply(resume=['daemon-event-journal-archive.timer'],held=['daemon-hypervisor-updates.timer']);self.assertTrue(all(c[1] not in ['enable','disable','restart','mask','unmask'] for c in self.calls));self.assertTrue(all(c[2].endswith('.timer') for c in self.calls if c[1] in ['stop','start']))
 def test_unrecognized_unit_rejected_before_writes(self):
  with self.assertRaises(ValueError):self.apply(held=['ssh.service'])
  self.assertEqual(self.calls,[]);self.assertEqual(list(self.root.iterdir()),[])
 def test_conflicting_or_duplicate_plan_rejected(self):
  u='daemon-threadfin-update.timer'
  for resume,held in [([u],[u]),([],[u,u])]:
   with self.assertRaises(ValueError):self.apply(resume,held)
 def test_foreign_override_preserved(self):
  u='daemon-threadfin-update.timer';p=self.root/'units'/(u+'.d')/h.SUFFIX;p.parent.mkdir(parents=True);p.write_text('foreign')
  with self.assertRaises(ValueError):self.apply(held=[u])
  self.assertEqual(p.read_text(),'foreign');self.assertEqual(self.calls,[])
 def test_foreign_marker_preserved(self):
  u='daemon-threadfin-update.timer';p=self.root/'markers'/u;p.parent.mkdir();p.write_text('foreign')
  with self.assertRaises(ValueError):self.apply(held=[u])
  self.assertEqual(p.read_text(),'foreign')
 def test_symlink_rejected(self):
  u='daemon-threadfin-update.timer';p=self.root/'markers'/u;p.parent.mkdir();target=self.root/'other';target.write_text('keep');p.symlink_to(target)
  with self.assertRaises(ValueError):self.apply(held=[u])
  self.assertEqual(target.read_text(),'keep')

if __name__=='__main__':unittest.main()
