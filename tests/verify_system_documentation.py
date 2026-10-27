"""Check primary system names, navigation and source explanation targets without network access."""
from pathlib import Path
import json,re,sys
ROOT=Path(__file__).resolve().parents[1]
v=json.loads((ROOT/'docs/infrastructure/system-index.json').read_text())
errors=[]
architecture=(ROOT/'docs/showcase/architecture.md').read_text()
foundation=architecture.split('## 1. The physical foundation',1)[1].split('## 2.',1)[0]
for system in v['systems']:
    p=ROOT/system['guide']
    if not p.is_file():
        errors.append('Missing guide: '+system['id']);continue
    text=p.read_text()
    for required in ['connections.md','decisions/README.md','reference/automation.md']:
        if required not in text:errors.append(system['id']+': missing '+required)
    for dep in system['depends_on']:
        if dep not in {x['id'] for x in v['systems']}:errors.append('Unknown dependency: '+dep)
    if system['id'] in ['forge-01','forge-02','arrakis','caladan','cerberus','relayx']:
        if system['id'].replace('-','').lower() not in foundation.replace('-','').lower():
            errors.append('Missing physical foundation row: '+system['id'])
    decision=system['decision']
    decisions=(ROOT/'docs/decisions/README.md').read_text()
    headings=[re.sub(r'[^\w -]','',x.lower()).replace(' ','-') for x in re.findall(r'^## (.+)$',decisions,re.M)]
    if decision not in headings:errors.append('Missing decision: '+decision)
script_page=(ROOT/'docs/reference/automation.md').read_text()
source_links=0
for path,line in re.findall(r'\]\(../../([^()#]+)#L(\d+)\)',script_page):
    p=ROOT/path;source_links+=1
    if not p.is_file() or int(line)>len(p.read_text().splitlines()):errors.append('Invalid source line: '+path+':'+line)
if '| [Forge-02]' not in foundation:errors.append('Forge-02 must be a linked physical row')
if re.search(r'^    X --- SBX\[',architecture,re.M):errors.append('Host-local Sandbox must not be drawn as a RelayX uplink')
print(json.dumps({'systems_checked':len(v['systems']),'source_lines_checked':source_links,'errors':errors},indent=2))
sys.exit(bool(errors))
