import unittest,tempfile,pathlib,json,io,sys
from unittest.mock import patch
import profile as parser
sys.modules['proton_profile']=parser
import proton_api
from test_profile import CONF
class Handler:
 path='/api/v1/proton-profiles'
 def __init__(self,v=None):
  body=json.dumps(v).encode();self.headers={'Content-Length':str(len(body))};self.rfile=io.BytesIO(body);self.response=None
 def send_json(self,v,status=200):self.response=(status,v)
 def security_event(self,*args):pass
class IntakeTests(unittest.TestCase):
 def test_upload_published_atomically(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp)
   for name in ['incoming','public']:(root/name).mkdir()
   h=Handler({'label':'Synthetic test','configuration':CONF})
   with patch.object(proton_api,'ROOT',root):proton_api.route(h,post=True)
   self.assertEqual(h.response[0],202);self.assertEqual(len(list((root/'incoming').glob('*.json'))),1);self.assertEqual(list((root/'incoming').glob('*.pending')),[])
 def test_rejection_reason_excludes_input(self):
  for conf,reason in [(CONF.replace('Address = 10.2.0.2/32','Address = SECRET_SENTINEL'),'Address must contain valid IPv4 or IPv6 interface addresses.'),(CONF.replace('[Peer]','PostUp = SECRET_SENTINEL\n[Peer]'),'Unsupported settings or executable hooks are not accepted.')]:
   h=Handler({'label':'US - Miami #85','configuration':conf});proton_api.route(h,True)
   self.assertEqual(h.response[0],400);self.assertIn(reason,h.response[1]['error']);self.assertNotIn('SECRET_SENTINEL',str(h.response));self.assertNotIn('fd00',str(h.response))
 def test_malformed_payload_does_not_echo_input(self):
  h=Handler({'label':'SECRET_SENTINEL'});proton_api.route(h,True)
  self.assertEqual(h.response[0],400);self.assertNotIn('SECRET_SENTINEL',str(h.response))
 def test_metadata_allowlist_and_pending(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp)
   for name in ['incoming','public']:(root/name).mkdir()
   (root/'public/test.json').write_text(json.dumps({'id':'test','label':'Fixture','status':'staged','private_key':'not-real-secret','peer_identity':'not-public'}))
   (root/'incoming'/('a'*32+'.json')).write_text('{}');h=Handler()
   with patch.object(proton_api,'ROOT',root):proton_api.route(h)
   self.assertEqual(h.response[1]['pending'],['a'*32]);self.assertNotIn('private_key',h.response[1]['profiles'][0]);self.assertNotIn('peer_identity',h.response[1]['profiles'][0])
if __name__=='__main__':unittest.main()
