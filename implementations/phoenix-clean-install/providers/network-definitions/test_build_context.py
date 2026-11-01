import unittest
from build_context import render,BEGIN
class ContextBuild(unittest.TestCase):
 def module(self):return 'export function networkSegments(){return [];}\nexport function networkContextHTML(){return "context";}\n'
 def test_source_is_embedded_without_import(self):
  s=render('import {networkContextHTML} from "./network_context.js?v=R69.12";',self.module());self.assertIn(BEGIN,s);self.assertNotIn('export function',s);self.assertNotIn('from "./network_context',s);self.assertIn('(()=>{',s)
 def test_rebuild_is_idempotent(self):
  s=render('import {networkContextHTML} from "./network_context.js?v=R69.12";',self.module());self.assertEqual(render(s,self.module()),s)
 def test_missing_marker_is_refused(self):
  with self.assertRaises(ValueError):render('unrelated source',self.module())
 def test_ambiguous_block_is_refused(self):
  s=render('import {networkContextHTML} from "./network_context.js?v=R69.12";',self.module())
  with self.assertRaises(ValueError):render(s+s,self.module())
if __name__=='__main__':unittest.main()
