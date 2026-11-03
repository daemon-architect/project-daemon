"""Prevent published current owners from drifting away from their rebuild inputs."""
import pathlib,runpy,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent.parent
class Source(unittest.TestCase):
 def test_current_owner_reconstructs_from_published_base_and_notice_patch(self):
  base=(ROOT/'implementations/monitoring/collector-autonomy/source/update_control.py').read_text()
  patch=runpy.run_path(str(ROOT/'implementations/monitoring/auxiliary-library-activation/source/patch_readiness.py'))['patch']
  self.assertEqual(patch(base),(HERE/'coordinator.py').read_text())
 def test_hold_module_matches_current_canonical_dependency(self):
  self.assertEqual((HERE/'update_hold_policy.py').read_bytes(),(ROOT/'implementations/monitoring/collector-autonomy/source/update_hold_policy.py').read_bytes())
if __name__=='__main__':unittest.main()
