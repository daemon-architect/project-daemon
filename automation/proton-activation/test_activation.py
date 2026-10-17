import base64,json,tempfile,pathlib,unittest,xml.etree.ElementTree as ET
from unittest.mock import patch
import activation_receiver as receiver
from test_api import Handler
import proton_api
class ActivationTests(unittest.TestCase):
 def root(self):
  return ET.fromstring('<opnsense><OPNsense><wireguard><server><servers><server uuid="'+receiver.SERVER+'"><instance>4</instance><enabled>1</enabled><tunneladdress>192.0.2.1/32</tunneladdress><privkey>x</privkey><pubkey>x</pubkey></server></servers></server><client><clients><client uuid="'+receiver.PEER+'"><pubkey>x</pubkey><serveraddress>x</serveraddress><serverport>1</serverport><psk/></client></clients></client></wireguard></OPNsense><interfaces><wg1>protected</wg1></interfaces><revision>old</revision></opnsense>')
 def profile(self):return {'private_key':base64.b64encode(b'a'*32).decode(),'public_key':base64.b64encode(b'b'*32).decode(),'endpoint':'8.8.8.8','port':51820,'address':'192.0.2.1/32'}
 def test_runtime_roaming_and_peer_order_are_not_policy_changes(self):
  a='[Interface]\nPrivateKey = fixture\n[Peer]\nPublicKey = first\nAllowedIPs = 192.0.2.1/32\nEndpoint = 192.0.2.10:1\n[Peer]\nPublicKey = second\nAllowedIPs = 192.0.2.2/32\n'
  b='[Interface]\nPrivateKey = fixture\n[Peer]\nPublicKey = second\nAllowedIPs = 192.0.2.2/32\n[Peer]\nPublicKey = first\nAllowedIPs = 192.0.2.1/32\nEndpoint = 192.0.2.11:2\n'
  self.assertEqual(receiver.runtime_invariants(a),receiver.runtime_invariants(b))
  self.assertNotEqual(receiver.runtime_invariants(a),receiver.runtime_invariants(b.replace('192.0.2.1/32','192.0.2.0/24')))
  self.assertNotEqual(receiver.runtime_invariants(a),receiver.runtime_invariants(b.replace('fixture','changed')))
 def test_refuse_address_change_and_private_endpoint(self):
  for key,value in [('address','192.0.2.2/32'),('endpoint','127.0.0.1')]:
   p=self.profile();p[key]=value
   with self.assertRaises(ValueError):receiver.validate({'action':'activate','profile':p},self.root())
 def test_other_configuration_is_protected(self):
  r=self.root();sig=receiver.signature(r);r.find('interfaces/wg1').text='changed';self.assertNotEqual(sig,receiver.signature(r))
 def test_mutable_profile_fields_only(self):
  r=self.root();sig=receiver.signature(r);s,p=receiver.fields(r);s.find('privkey').text='new';p.find('serveraddress').text='new';r.find('revision').text='new';self.assertEqual(sig,receiver.signature(r))
 def test_activation_api_rejects_unready_and_traversal(self):
  with tempfile.TemporaryDirectory() as t:
   with patch.object(proton_api,'ROOT',pathlib.Path(t)):
    for ident in ['a'*32,'../secrets']:
     h=Handler({'profile_id':ident});h.path='/api/v1/proton-profiles/activate';proton_api.route(h,True);self.assertEqual(h.response[0],409)
 def test_queue_and_no_duplicate(self):
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);(root/'public').mkdir();(root/'activation-requests').mkdir();(root/'public/activation-ready.json').write_text('{}');(root/'public'/('a'*32+'.json')).write_text('{"status":"staged"}')
   with patch.object(proton_api,'ROOT',root):
    for expected in [202,409]:
     h=Handler({'profile_id':'a'*32});h.path='/api/v1/proton-profiles/activate';proton_api.route(h,True);self.assertEqual(h.response[0],expected)
 def test_failed_validation_rolls_back(self):
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);conf=root/'wg4.conf';conf.write_text('fixture')
   with patch.object(receiver,'ROOT',root),patch.object(receiver,'CONF',conf),patch.object(receiver,'run',return_value='wg4'),patch.object(receiver.subprocess,'Popen'),patch.object(receiver,'save_settings',side_effect=RuntimeError()),patch.object(receiver,'rollback') as rollback:
    self.assertEqual(receiver.activate(self.profile(),self.root())['state'],'rolled_back');rollback.assert_called_once()
if __name__=='__main__':unittest.main()
