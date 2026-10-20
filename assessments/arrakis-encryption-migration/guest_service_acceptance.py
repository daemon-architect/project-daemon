"""Forge-local, read-only guest checks; no credentials, filenames or playback content output."""
import subprocess,json,time
PROBE=r'''import subprocess,json,os,urllib.request
p=subprocess.run(['systemctl','list-units','--type=service','--all','--no-legend','--no-pager'],capture_output=True,text=True)
services=[]
for line in p.stdout.splitlines():
 fields=line.lstrip('● ').split()
 if len(fields)>=4 and fields[0].lower().removeprefix('daemon-').removesuffix('.service') in ['plexmediaserver','sabnzbd','radarr','sonarr','prowlarr','seerr','nginx']:services.append({'unit':fields[0],'active':fields[2],'substate':fields[3]})
paths={x:os.path.isdir(x) for x in ['/srv/media','/srv/downloads']}
identity=None
if any('plexmediaserver' in x['unit'] and x['active']=='active' for x in services):
 try:
  with urllib.request.urlopen('http://127.0.0.1:32400/identity',timeout=10) as r:identity=r.status
 except Exception:identity='unavailable'
print(json.dumps({'services':services,'paths':paths,'plex_identity_http':identity}))
'''
results=[]
for vm,required in [(529,['plexmediaserver']),(531,['radarr','sonarr','prowlarr','seerr','nginx']),(532,['sabnzbd'])]:
 p=subprocess.run(['qm','guest','exec',str(vm),'--timeout','45','--','python3','-c',PROBE],capture_output=True,text=True,timeout=60)
 row={'vmid':vm,'available':False,'required_service_groups':required}
 try:
  response=json.loads(p.stdout);assert p.returncode==0 and response.get('exitcode')==0
  data=json.loads(response['out-data']);row.update(data,available=True)
  row['required_services_active']=all(any(token in x['unit'].lower() and x['active']=='active' for x in data['services']) for token in required)
 except Exception as e:row['error_type']=type(e).__name__
 results.append(row)
print(json.dumps({'observed_at':time.time(),'guests':results,'scope':'Guest service health and directory presence; not an authenticated browser or playback test'}))
