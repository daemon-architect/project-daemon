"""Read-only proof for the fixed Phoenix HTTPS probe; no addresses returned."""
import hashlib,json,re,subprocess
SOURCE='192.168.80.23'
def parse(text,source=SOURCE):
 result=[]
 for block in re.split(r'(?=^\S)',text,flags=re.M):
  first=block.splitlines()[0] if block else ''
  m=re.fullmatch(r'\S+ tcp ([0-9.]+):443 <- '+re.escape(source)+r':(\d+)\s+\S+',first)
  age=re.search(r'age (\d+):(\d+):(\d+),',block)
  if not m or not age or not 49210<=int(m[2])<=49259:continue
  if sum(int(v)*scale for v,scale in zip(age.groups(),[3600,60,1]))>25:continue
  if not re.search(r'route-to: [^\s]+@wg4(?:\s|$)',block):continue
  if not re.search(r'origif: vlan0\.80(?:\s|$)',block):continue
  result.append({'local_port':int(m[2]),'remote_digest':hashlib.sha256(m[1].encode()).hexdigest(),'route_interface':'wg4','route_verified':True})
 return result
if __name__=='__main__':
 try:
  p=subprocess.run(['/sbin/pfctl','-ss','-vv'],capture_output=True,text=True,timeout=4)
  print(json.dumps(parse(p.stdout) if p.returncode==0 else []))
 except Exception:print('[]')
