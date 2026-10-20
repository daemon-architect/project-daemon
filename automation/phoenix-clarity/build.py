"""Apply bounded clarity changes to the verified R47 frontend; no runtime data embedded."""
from pathlib import Path
import re

def build(root,assets):
 root,assets=Path(root),Path(assets)
 p=root/'command.js';s=p.read_text()
 old='function command(){return updateOverview()+commandWithoutUpdateSummary();}'
 assert old in s;s=s.replace(old,'function command(){return commandWithoutUpdateSummary();}')
 old="+vpnEgressView()+'<div class=\"overview-context\">";assert old in s
 s=s.replace(old,"+vpnEgressView()+clarityOverview()+'<div class=\"overview-context\">",1)
 old="command:['improvements','protonEgress','bandwidth','inventory','services','security','coverage','operations','environment']";assert old in s
 s=s.replace(old,old[:-1]+",'mediaPipeline']")
 old="+link(repo,'Open repository')+link(pr,'Review merged pull request')";assert old in s
 s=s.replace(old,"+link(repo,'Open repository')+link('https://github.com/users/daemon-architect/projects/1','Project board')+link(pr,'Review merged pull request')")
 old="const recordTabs='<div class=\"toolbar\">'+Object.entries(";assert old in s
 s=s.replace(old,"const recordTabs='<div class=\"toolbar\"><a href=\"https://github.com/users/daemon-architect/projects/1\" target=\"_blank\" rel=\"noopener noreferrer\">Project board ↗</a><a href=\"#workqueue\">Work queue ↗</a>'+Object.entries(")
 s=s.replace('Version R47','Version R49');s+='\n'+(assets/'clarity.js').read_text();p.write_text(s)
 p=root/'command.css';p.write_text(p.read_text()+'\n'+(assets/'clarity.css').read_text())
 p=root/'index.html';s=p.read_text().replace('Version R47','Version R49').replace('/tag/phoenix/R47','/tag/phoenix/R49')
 s=re.sub(r'command\.(js|css)(?:\?[^"\s>]*)?',lambda m:'command.'+m[1]+'?v=R49',s)
 s=s.replace('<tbody>','<tbody><tr><td>R48</td><td>phoenix-R48</td><td>2026-10-19</td></tr><tr><td>R49</td><td>phoenix-R49</td><td>2026-10-19</td></tr>',1);p.write_text(s)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('assets');a=p.parse_args();build(a.root,a.assets)
