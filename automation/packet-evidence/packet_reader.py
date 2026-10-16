#!/usr/bin/python3
"""Sanitized reference extraction of the deployed bounded PCAP reader.
Scope and capture root use example values; no remote queries or credentials.
"""
import pathlib,time,ipaddress,struct,base64,hashlib
ROOT=pathlib.Path('/var/lib/project-daemon/retained-pcap')
LIMIT=20*1024**2

def validate(v):
 if set(v)!={'source','destination','start','end','protocol','port'}:raise ValueError('Unexpected fields')
 a=ipaddress.IPv4Address(v['source']);b=ipaddress.IPv4Address(v['destination'])
 if not any(a in ipaddress.ip_network(n) or b in ipaddress.ip_network(n) for n in ['192.0.2.0/24']):raise ValueError('One endpoint must be an Enterprise or media system')
 start=float(v['start']);end=float(v['end'])
 if not time.time()-7*86400<=start<end<=time.time()+5 or end-start>300:raise ValueError('Use at most five minutes within the last seven days')
 if v['protocol'] not in ['any','tcp','udp','icmp']:raise ValueError('Unsupported protocol')
 port=v['port']
 if port is not None and (type(port)!=int or not 1<=port<=65535 or v['protocol'] not in ['tcp','udp']):raise ValueError('Port requires TCP or UDP')
 return a.packed,b.packed,start,end

def matches(p,a,b,proto,port):
 if len(p)<34:return False
 off=14;kind=struct.unpack('!H',p[12:14])[0]
 for _ in range(2):
  if kind not in [0x8100,0x88a8]:break
  if len(p)<off+4:return False
  kind=struct.unpack('!H',p[off+2:off+4])[0];off+=4
 if kind!=0x800 or len(p)<off+20 or p[off]>>4!=4:return False
 ihl=(p[off]&15)*4
 if ihl<20 or len(p)<off+ihl:return False
 src=p[off+12:off+16];dst=p[off+16:off+20]
 if (src,dst) not in [(a,b),(b,a)]:return False
 prot=p[off+9]
 if proto!='any' and prot!={'tcp':6,'udp':17,'icmp':1}[proto]:return False
 if port is not None:
  if struct.unpack('!H',p[off+6:off+8])[0]&0x1fff:return False
  if len(p)<off+ihl+4:return False
  if port not in struct.unpack('!HH',p[off+ihl:off+ihl+4]):return False
 return True

def extract(v):
 a,b,start,end=validate(v);begin=time.monotonic();files=[]
 for p in ROOT.glob('*/so-pcap.*'):
  if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(ROOT.resolve()):continue
  try:t=int(p.name.rsplit('.',1)[1]);st=p.stat()
  except (ValueError,OSError):continue
  if st.st_mtime<start:continue
  try:
   with p.open('rb') as f:h=f.read(40)
   if len(h)<40:continue
   order='<' if h[:4] in [b'\xd4\xc3\xb2\xa1',b'\x4d\x3c\xb2\xa1'] else '>'
   first=struct.unpack(order+'I',h[24:28])[0]
   # Rotation filenames use write time, which can follow the packet timestamp.
   if first<=end:files.append((first,p,st.st_size))
  except OSError:continue
 files.sort(reverse=True);records=[];read=0;total=0;scanned=0;reasons=[]
 for _,p,size in files:
  if scanned>=64 or read+size>2*1024**3 or time.monotonic()-begin>20:reasons.append('Input/time budget reached; subset only');break
  scanned+=1;read+=size
  with p.open('rb') as f:
   h=f.read(24)
   fm={b'\xd4\xc3\xb2\xa1':('<',1000000),b'\xa1\xb2\xc3\xd4':('>',1000000),b'\x4d\x3c\xb2\xa1':('<',1000000000),b'\xa1\xb2\x3c\x4d':('>',1000000000)}
   if len(h)!=24 or h[:4] not in fm:reasons.append('Unsupported packet file header');continue
   order,scale=fm[h[:4]]
   if struct.unpack(order+'I',h[20:24])[0]!=1:reasons.append('Non-Ethernet capture skipped');continue
   while f.tell()+16<=size:
    rh=f.read(16)
    if not rh:break
    if len(rh)!=16:reasons.append('Partial rotating record skipped');break
    sec,frac,n,original=struct.unpack(order+'IIII',rh)
    if n>262144 or n>original:reasons.append('Invalid packet record skipped');break
    if f.tell()+n>size:reasons.append("Partial rotating packet skipped");break
    stamp=sec+frac/scale
    if stamp<start or stamp>end:
     f.seek(n,1)
     if time.monotonic()-begin>20:reasons.append("Time budget reached");break
     continue
    packet=f.read(n)
    if len(packet)!=n:reasons.append('Partial rotating packet skipped');break
    stamp=sec+frac/scale
    if start<=stamp<=end and matches(packet,a,b,v['protocol'],v['port']):
     if total+16+n>LIMIT or len(records)>=20000:reasons.append('Output budget reached');break
     records.append((stamp,struct.pack('<IIII',sec,int(frac*1000000/scale),n,original)+packet));total+=16+n
    if time.monotonic()-begin>20:reasons.append('Time budget reached');break
  if reasons and ('budget' in reasons[-1].lower()):break
 records.sort(key=lambda x:x[0]);raw=struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,262144,1)+b''.join(r[1] for r in records)
 return {'packets':len(records),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'candidate_files':len(files),'scanned_files':scanned,'input_bytes':read,'partial':bool(reasons),'limitations':sorted(set(reasons))+['Retained IPv4 Ethernet packets only; capture gaps and encrypted payloads remain.'],'data':base64.b64encode(raw).decode() if records else None}
