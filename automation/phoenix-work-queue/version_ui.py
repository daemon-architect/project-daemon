"""Build the explicit version UI in a staged Phoenix frontend directory."""
from pathlib import Path
VERSION='1.0.0'
def build(root):
 root=Path(root)
 p=root/'index.html';s=p.read_text();assert '<div class="mast-right">' in s
 s=s.replace('<div class="mast-right">','<div class="mast-right"><button id="release-open" aria-label="Phoenix version and release history">Version 1.0.0</button>',1)
 s=s.replace('2026.10.18.1-final','1.0.0').replace('update-arrakis-readable-20261018','1.0.0')
 s=s.replace('</body>','''<dialog id="release-history"><form method="dialog"><button aria-label="Close release history">Close ×</button></form><h2>Phoenix Version 1.0.0</h2><p>Current deployed release · Released 18 October 2026</p><p>Versions use major.minor.patch. Release dates are recorded separately.</p><h3>1.0.0 — Explicit version display</h3><p>Persistent header version and release history available from every workspace. Preserves the work queue, task editing and existing operational controls.</p><p><a href="https://github.com/daemon-architect/project-daemon/releases/tag/phoenix/1.0.0" target="_blank" rel="noopener noreferrer">View source release and verification ↗</a></p><h3>Previous baseline — 2026.10.18.1</h3><p>Initial dated baseline: operator work queue and deployment fingerprints. Retained for traceability.</p><p><a href="https://github.com/daemon-architect/project-daemon/releases/tag/phoenix/2026.10.18.1" target="_blank" rel="noopener noreferrer">Previous release ↗</a></p></dialog></body>''')
 p.write_text(s)
 p=root/'command.js';s=p.read_text().replace('Page source checks completed · Phoenix 2026.10.18.1','Page source checks completed · Version 1.0.0').replace("'<p class=\"count\">Phoenix '+esc(release.version)","'<p class=\"count\">Phoenix Version '+esc(release.version)")
 s+='''\nconst releaseDialog=document.querySelector('#release-history');
document.querySelector('#release-open').addEventListener('click',()=>releaseDialog.showModal());
releaseDialog.addEventListener('click',e=>{if(e.target===releaseDialog){const r=releaseDialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)releaseDialog.close();}});
''';p.write_text(s)
 p=root/'command.css';p.write_text(p.read_text()+'''\n#release-open{white-space:nowrap;font-size:12px;padding:6px 10px;color:#b9ddff;border:1px solid #426286;border-radius:6px;background:#142235}#release-history{max-width:min(640px,92vw);max-height:85vh;overflow:auto;background:#111b29;color:#e2ecf7;border:1px solid #426286;border-radius:12px;padding:24px}#release-history a{color:#a9d5ff}#release-history::backdrop{background:#0009}@media(max-width:600px){.mast-right{gap:5px;flex-wrap:wrap}#release-open{font-size:11px;padding:4px 6px}}
''')
