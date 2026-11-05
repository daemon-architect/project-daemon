#!/usr/bin/python3
"""Bundle the component in existing allowed assets; no new web route/listener."""
import pathlib,re,os,shutil,time,json,hashlib
ROOT=pathlib.Path(__file__).resolve().parent

def transform(js,css,html):
 assert 'const anomalyUI=' not in js and js.count('+healthPanel+wdHTML+')==1,'Unexpected/current component; rebase explicitly'
 assert "const PHOENIX_UI_VERSION='R69.15';" in js,'Unsupported release; rebase instead of downgrading'
 module=(ROOT/'anomaly.js').read_text().replace('export function ','function ')
 js='const anomalyUI=(()=>{\n'+module+'\nreturn {anomalySection,installAnomalyControls};})();\n'+js
 js=js.replace('+healthPanel+wdHTML+',"+healthPanel+anomalyUI.anomalySection(d.anomaly_detection,fresh,{esc,status,clock})+wdHTML+")
 js=re.sub(r"const PHOENIX_UI_VERSION='R[0-9.]+';", "const PHOENIX_UI_VERSION='R69.16';",js)
 js+='\nanomalyUI.installAnomalyControls(()=>state.cache.wazuh?.anomaly_detection,{esc,status,clock,table});\n'
 html=re.sub(r'(<button id="release-open"[^>]*>)Version R[0-9.]+',r'\g<1>Version R69.16',html);html=re.sub(r'<h2>Phoenix Version R[0-9.]+</h2>','<h2>Phoenix Version R69.16</h2>',html)
 html=re.sub(r'(/next/command\.(?:js|css)\?v=)[^"\s>]+',r'\g<1>anomaly-evidence-R69.16',html)
 return {'command.js':js,'command.css':css+'\n'+(ROOT/'anomaly.css').read_text(),'index.html':html}

def main():
 assert os.geteuid()==0;p=pathlib.Path('/opt/daemon/phoenix-next/web');files=transform(*[(p/n).read_text() for n in ['command.js','command.css','index.html']]);cp=pathlib.Path('/var/backups/daemon')/('anomaly-ui-'+str(time.time_ns()));cp.mkdir(mode=0o700)
 for n,s in files.items():
  q=p/n;shutil.copy2(q,cp/n);st=q.stat();tmp=q.with_suffix('.pending');tmp.write_text(s);tmp.chmod(st.st_mode&0o777);os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(q)
 print(json.dumps({'checkpoint':str(cp),'version':'R69.16','services_restarted':False,'hashes':{n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in files}}))
if __name__=='__main__':main()
