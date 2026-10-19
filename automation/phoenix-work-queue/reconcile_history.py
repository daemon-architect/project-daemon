"""Reconcile retained Phoenix artifacts; sequence is not a claim about all historical deployments."""
import pathlib,json,re,hashlib,time,datetime

def inventory(base):
 base=pathlib.Path(base);rows=[]
 for p in (base/'releases').iterdir():
  if not p.is_dir():continue
  m=re.search(r'(\d{10,19})$',p.name)
  if m:
   raw=m.group(1);stamp=int(raw)/(1e9 if len(raw)==19 else 1)
   evidence='Build timestamp embedded in retained directory name'
  else:
   mp=pathlib.Path('/var/lib/daemon/phoenix-release-manifests')/(p.name.removeprefix('phoenix-')+'.json')
   if not mp.exists():raise ValueError('Release lacks timestamp evidence')
   stamp=json.loads(mp.read_text())['generated_at'];evidence='Recorded release manifest timestamp'
  rows.append({'artifact':p.name,'timestamp':stamp,'recorded_at_utc':datetime.datetime.fromtimestamp(stamp,datetime.timezone.utc).isoformat(),'timestamp_evidence':evidence,'index_sha256':hashlib.sha256((p/'index.html').read_bytes()).hexdigest() if (p/'index.html').exists() else None,'status':'Retained historical artifact; present-day functionality not retested'})
 rows.sort(key=lambda x:(x['timestamp'],x['artifact']))
 for i,row in enumerate(rows,1):row['revision']='R'+str(i)
 return rows

def render(root,rows,version):
 import html
 root=pathlib.Path(root);p=root/'index.html';s=p.read_text().replace('Version 1.0.0','Version '+version).replace('?v=1.0.0','?v='+version)
 start=s.index('<dialog id="release-history">');end=s.index('</dialog>',start)+len('</dialog>')
 entries=''.join('<tr><td>'+html.escape(x['revision'])+'</td><td>'+html.escape(x['artifact'])+'</td><td>'+html.escape(x['recorded_at_utc'][:10])+'</td></tr>' for x in reversed(rows))
 panel='<dialog id="release-history"><form method="dialog"><button aria-label="Close release history">Close ×</button></form><h2>Phoenix Version '+version+'</h2><p>Reconciled retained-release sequence · Current deployment</p><p>This sequence indexes retained build artifacts, including previews. It is not a semantic version or a count of every past deployment. Historical timestamps come from build names or release manifests.</p><p>The previous 1.0.0 label was assigned without reconciling history and is superseded. Its Git tag remains for auditability.</p><p><a href="https://github.com/daemon-architect/project-daemon/releases/tag/phoenix/'+version+'" target="_blank" rel="noopener noreferrer">Current release and verification ↗</a></p><h3>Retained release ledger</h3><p>Earlier artifacts have not been re-tested as current rollback candidates.</p><table><thead><tr><th>Revision</th><th>Build</th><th>Recorded date</th></tr></thead><tbody>'+entries+'</tbody></table></dialog>'
 p.write_text(s[:start]+panel+s[end:]);p=root/'command.js';p.write_text(p.read_text().replace('Version 1.0.0','Version '+version));p=root/'command.css';p.write_text(p.read_text()+'\n#release-history{max-width:min(980px,94vw)}#release-history td{overflow-wrap:anywhere;white-space:normal;padding:8px}#release-history table{width:100%;table-layout:fixed}#release-history th:first-child{width:70px}#release-history th:last-child{width:110px}\n')
