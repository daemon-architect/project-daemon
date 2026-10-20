from pathlib import Path
p=Path(__file__).parent
s=(p/'environment.js.before').read_text()
old="const cadence=p.id.startsWith('boundary-')?900:null;";assert old in s
s=s.replace(old,"const cadence=p.id==='operator'?152:p.id.startsWith('boundary-')?900:null;")
old="controlsScope==='all'||controlsScope==='enterprise'||controlsScope==='dmz'";assert old in s
s=s.replace(old,"p.id==='operator'||controlsScope==='all'||controlsScope==='enterprise'||controlsScope==='dmz'")
s=s.replace("'Listener checks only; full client path unverified'","'Shared management access · listeners checked every 2m plus collector scheduling; Mac/WG1 leg not directly tested'")
s=s.replace("p.id==='operator'?'Partial verification: management listeners respond from CTRL; the complete Mac/WG1 path has not been tested.'","p.id==='operator'?'Partial verification: management listeners respond from CTRL; the complete Mac/WG1 path has not been tested.'")
(p/'environment.js').write_text(s)
s=(p/'command.js.before').read_text().replace('./environment.js?v=R53','./environment.js?v=R54').replace('Version R53','Version R54');(p/'command.js').write_text(s)
s=(p/'index.html.before').read_text().replace('Version R53','Version R54').replace('/tag/phoenix/R53','/tag/phoenix/R54').replace('?v=R53','?v=R54');s=s.replace('<tbody>','<tbody><tr><td>R54</td><td>phoenix-R54</td><td>2026-10-19</td></tr>',1);(p/'index.html').write_text(s)
