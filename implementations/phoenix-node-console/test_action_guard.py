import unittest
from action_guard import patch
SOURCE="""def execute(job):
    guest=job
    if not guest or guest.get('type') != 'qemu' or guest.get('template'):
        raise ValueError('Invalid guest')
    return 'existing action'
"""
class Tests(unittest.TestCase):
    def test_owner_guard(self):
        ns={};exec(patch(SOURCE),ns)
        self.assertEqual(ns['execute']({'node':'forge-01','type':'qemu'}),'existing action')
        for node in ('forge-02',None,'unknown'):
            with self.assertRaisesRegex(ValueError,'execution acceptance'):ns['execute']({'node':node,'type':'qemu'})
    def test_existing_rejections_preserved(self):
        ns={};exec(patch(SOURCE),ns)
        with self.assertRaisesRegex(ValueError,'Invalid guest'):ns['execute']({'node':'forge-01','type':'qemu','template':1})
if __name__=='__main__':unittest.main()
