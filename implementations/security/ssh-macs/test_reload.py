import unittest
from install import wait_active

class ReloadTests(unittest.TestCase):
    def test_reload_transition_is_not_failure(self):
        states=iter(['reloading','reloading','active']);waits=[]
        self.assertEqual(wait_active('ssh.service',lambda *args:next(states),waits.append),['reloading','reloading','active'])
        self.assertEqual(waits,[0.2,0.2])

    def test_real_failure_does_not_wait_out_timeout(self):
        waits=[]
        with self.assertRaises(RuntimeError):wait_active('ssh.service',lambda *args:'failed',waits.append)
        self.assertEqual(waits,[])

    def test_stuck_reload_is_bounded(self):
        waits=[]
        with self.assertRaises(TimeoutError):wait_active('ssh.service',lambda *args:'reloading',waits.append)
        self.assertEqual(len(waits),49)

if __name__=='__main__':unittest.main()
