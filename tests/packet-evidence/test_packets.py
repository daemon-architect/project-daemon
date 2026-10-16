import unittest,tempfile,pathlib,struct,time,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/'automation'/'packet-evidence'));import packet_reader as a
class Packets(unittest.TestCase):
 def test_scope_and_limits(self):
  t=time.time();v=dict(source='192.0.2.23',destination='198.51.100.8',start=t-60,end=t,protocol='tcp',port=443);a.validate(v)
  for change in [dict(start=t-400),dict(destination='$(id)'),dict(source='203.0.113.4'),dict(port=True),dict(protocol='shell'),dict(end=float('nan'))]:
   with self.assertRaises((ValueError,TypeError)):a.validate(v|change)
 def test_vlan_tuple_and_export(self):
  t=int(time.time())-10;ip=b'\x45\x00'+b'\x00'*7+b'\x06'+b'\x00'*2+b'\xc0\x00\x02\x17'+b'\xc6\x33\x64\x08';tcp=struct.pack('!HH',1234,443)+b'\x00'*16
  plain=b'\0'*12+b'\x08\x00'+ip+tcp;tagged=b'\0'*12+b'\x81\x00\x00\x50\x08\x00'+ip+tcp
  with tempfile.TemporaryDirectory() as d:
   a.ROOT=pathlib.Path(d);(a.ROOT/'1').mkdir();p=a.ROOT/'1'/('so-pcap.'+str(t+10))
   for order,magic in [('<',0xa1b2c3d4),('>',0xa1b2c3d4)]:
    raw=struct.pack(order+'IHHIIII',magic,2,4,0,0,262144,1)
    for pkt in [plain,tagged]:raw+=struct.pack(order+'IIII',t,0,len(pkt),len(pkt))+pkt
    p.write_bytes(raw);v=dict(source='192.0.2.23',destination='198.51.100.8',start=t-2,end=t+2,protocol='tcp',port=443);r=a.extract(v);self.assertEqual(r['packets'],2);self.assertFalse(r['partial'])
    self.assertEqual(a.extract(v|{'port':53})['packets'],0)
    self.assertEqual(a.extract(v|{'source':'198.51.100.8','destination':'192.0.2.23'})['packets'],2)
    p.write_bytes(raw+b'bad');self.assertEqual(a.extract(v)['packets'],2)
if __name__=='__main__':unittest.main()
