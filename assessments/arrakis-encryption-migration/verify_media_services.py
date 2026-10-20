"""Use protected inventory and established SSH transport for bounded service acceptance."""
import json,sys,ast,time
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
B=Path(__file__).parent
inventory=json.loads(Path(sys.argv[1]).read_text())
tree=ast.parse((B/'guest_service_acceptance.py').read_text());probe=next(n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='PROBE' for x in n.targets))
required={'plex':['plexmediaserver'],'media':['radarr','sonarr','prowlarr','seerr','nginx'],'download':['sabnzbd']}
results=[]
for name,groups in required.items():
 t.HOSTS[name]=inventory[name];d=t.host(name,probe,timeout=45)
 results.append({'role':name,'services':d['services'],'required_services_active':all(any(token in x['unit'].lower() and x['active']=='active' for x in d['services']) for token in groups),'plex_identity_http':d['plex_identity_http']})
out={'observed_at':time.time(),'transport':'existing SSH','guests':results,'all_required_services_active':all(x['required_services_active'] for x in results),'scope':'Service health; no user playback or authenticated-browser test'}
(B/'cutover-media-services.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
