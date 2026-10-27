import json,pathlib,tempfile,unittest,ipaddress
import render
class Render(unittest.TestCase):
 def test_all_templates_render_and_compile_without_lab_access(self):
  root=pathlib.Path(__file__).parent;site=json.loads((root/'site.json.example').read_text());site={k:('host.example.invalid' if 'DNS' in k else str(ipaddress.IPv4Address(0xC000020A))) for k in site};files=render.render(root,site);self.assertGreaterEqual(len(files),8);self.assertIn(pathlib.Path('application-config.json'),files)
 def test_unknown_key_fails(self):
  with self.assertRaises(ValueError):render.render(pathlib.Path(__file__).parent,{'UNRECOGNIZED':'value'})
 def test_newlines_are_rejected(self):
  root=pathlib.Path(__file__).parent;site=json.loads((root/'site.json.example').read_text());site={k:('host.example.invalid' if 'DNS' in k else str(ipaddress.IPv4Address(0xC000020A))) for k in site};site[next(iter(site))]='invalid\nvalue'
  with self.assertRaises(ValueError):render.render(root,site)
if __name__=='__main__':unittest.main()
