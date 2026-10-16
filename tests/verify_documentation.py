"""Offline checks for relative documentation links and screenshot integrity."""
import hashlib,json,pathlib,re,struct,urllib.parse
root=pathlib.Path(__file__).resolve().parents[1]
errors=[];links=0
for p in root.rglob('*.md'):
 if '.git' in p.parts:continue
 for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if link.startswith(('http:','https:','#','mailto:')):continue
  target=urllib.parse.unquote(link.split('#')[0]);links+=1
  if target and not (p.parent/target).exists():errors.append(str(p.relative_to(root))+': '+target)
manifest=json.loads((root/'docs/screenshots/manifest.json').read_text())
for item in manifest:
 p=root/'docs/screenshots'/item['file'];data=p.read_bytes()
 if hashlib.sha256(data).hexdigest()!=item['sha256']:errors.append('Hash mismatch: '+item['file'])
 if data[:8]!=b'\x89PNG\r\n\x1a\n':errors.append('Invalid PNG: '+item['file']);continue
 offset=8
 while offset<len(data):
  length=struct.unpack('>I',data[offset:offset+4])[0];kind=data[offset+4:offset+8]
  if kind in [b'tEXt',b'iTXt',b'zTXt',b'eXIf']:errors.append('Metadata needs review: '+item['file'])
  offset+=12+length
print(json.dumps({'relative_links_checked':links,'screenshots_checked':len(manifest),'errors':errors}))
raise SystemExit(bool(errors))
