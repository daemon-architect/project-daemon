"""Optional root-owned site adapters. Runtime values stay outside application source."""
import json,pathlib,re
ROOT=pathlib.Path('/etc/daemon/phoenix')
def configuration(name):
 path=ROOT/(name+'.json')
 try:
  s=path.lstat();assert path.is_file() and not path.is_symlink() and s.st_uid==0 and not s.st_mode&0o022 and s.st_size<=65536
  value=json.loads(path.read_text());assert isinstance(value,dict);return value
 except FileNotFoundError:return {}
def media_payload(value,bindings=None):
 bindings=configuration('media-bindings') if bindings is None else bindings;keys=bindings.get('key_aliases',{});values=bindings.get('value_aliases',{})
 assert isinstance(keys,dict) and isinstance(values,dict) and all(isinstance(k,str) and isinstance(v,str) for table in [keys,values] for k,v in table.items());assert len(set(keys.values()))==len(keys.values())
 def normalize(item):
  if isinstance(item,dict):
   out={}
   for k,v in item.items():
    key=keys.get(k,k)
    if key in out:raise ValueError('Site binding collides with an existing field')
    out[key]=normalize(v)
   return out
  if isinstance(item,list):return [normalize(x) for x in item]
  return values.get(item,item) if isinstance(item,str) else item
 return normalize(value)
def staging_actions():
 value=configuration('staging-actions');actions=value.get('actions',{})
 if not isinstance(actions,dict) or set(actions)-{'cleanup','recover'} or any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9_.@-]+\.service',v) for v in actions.values()):raise ValueError('Invalid configured worker mapping')
 return actions
