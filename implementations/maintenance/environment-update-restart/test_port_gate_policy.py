import unittest
from port_gate_policy import guard_blocks_torrent as check
class Policy(unittest.TestCase):
 def setUp(self):self.v=dict(permitted=False,observed_at=100,units=['qbittorrent-nox@media-download.service'])
 def test_fresh_denial_and_inactive_client(self):self.assertTrue(check(self.v,110,'inactive'))
 def test_active_client_is_not_excused(self):self.assertFalse(check(self.v,110,'active'))
 def test_failed_client_is_not_excused(self):self.assertFalse(check(self.v,110,'failed'))
 def test_permitted_inactive_is_failure(self):self.v['permitted']=True;self.assertFalse(check(self.v,110,'inactive'))
 def test_stale_gate_is_failure(self):self.assertFalse(check(self.v,161,'inactive'))
 def test_future_gate_is_failure(self):self.assertFalse(check(self.v,99,'inactive'))
 def test_missing_client_is_failure(self):self.v['units']=[];self.assertFalse(check(self.v,110,'inactive'))
if __name__=='__main__':unittest.main()
