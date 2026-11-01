"""Embed the small context renderer; no extra browser request or runtime dependency."""
import argparse,hashlib,pathlib,re
BEGIN='// BEGIN GENERATED NETWORK CONTEXT';END='// END GENERATED NETWORK CONTEXT'
def bundle(module):
 if module.count('export function ')!=2 or re.search(r'^import ',module,re.M):raise ValueError('Expected the two pure context exports')
 body=re.sub(r'^export function ', 'function ',module,flags=re.M)
 return BEGIN+' '+hashlib.sha256(module.encode()).hexdigest()+'\nconst {networkContextHTML}=(()=>{\n'+body.rstrip()+'\nreturn {networkContextHTML};\n})();\n'+END

def render(command,module):
 block=bundle(module)
 if BEGIN in command:
  if command.count(BEGIN)!=1 or command.count(END)!=1:raise ValueError('Ambiguous generated block')
  a=command.index(BEGIN);z=command.index(END,a)+len(END);return command[:a]+block+command[z:]
 marker='import {networkContextHTML} from "./network_context.js?v=R69.12";'
 if command.count(marker)!=1:raise ValueError('Expected context insertion marker')
 return command.replace(marker,block,1)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,default=pathlib.Path(__file__).with_name('network_context.js'));p.add_argument('--target',type=pathlib.Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();old=a.target.read_text();new=render(old,a.source.read_text())
 if a.check:
  if new!=old:raise ValueError('Generated renderer differs from its source')
 else:a.target.write_text(new)
 print('Network context source and embedded renderer match.')
if __name__=='__main__':main()
