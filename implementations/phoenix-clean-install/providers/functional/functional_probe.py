"""Local read-only application API checks. Credentials stay in the application's files."""
import configparser,json,pathlib,re,ssl,subprocess,time,urllib.error,urllib.parse,urllib.request,xml.etree.ElementTree as ET

def fetch(url,headers=None):
 request=urllib.request.Request(url,headers=headers or {})
 context=ssl.create_default_context(cafile='/etc/daemon/logging-tls/root-ca.crt') if url.startswith('https://') else None
 with urllib.request.urlopen(request,timeout=8,context=context) as response:
  body=response.read(256*1024+1)
  if len(body)>256*1024:raise ValueError('response_limit')
  return response.status,body

def check(identifier,name,fn):
 began=time.monotonic()
 try:
  facts=fn();return {'id':identifier,'name':name,'state':'pass','detail':'Read-only application response verified.','duration_ms':round((time.monotonic()-began)*1000),'facts':facts}
 except urllib.error.HTTPError as error:return {'id':identifier,'name':name,'state':'fail','detail':'Application rejected the read-only API request.','http_status':error.code,'duration_ms':round((time.monotonic()-began)*1000)}
 except urllib.error.URLError as error:return {'id':identifier,'name':name,'state':'unavailable','detail':'Application connection or certificate verification failed.','error_type':type(error).__name__,'cause_type':type(error.reason).__name__,'duration_ms':round((time.monotonic()-began)*1000)}
 except Exception as error:return {'id':identifier,'name':name,'state':'unavailable','detail':'Read-only API or protected local configuration unavailable.','error_type':type(error).__name__,'duration_ms':round((time.monotonic()-began)*1000)}

def arr(name,reader=fetch,base=pathlib.Path('/var/lib/media-automation')):
 root=ET.fromstring((base/name/'config.xml').read_bytes());key=root.findtext('ApiKey');port=int(root.findtext('Port'));prefix=root.findtext('UrlBase') or '';assert key and 0<port<65536 and re.fullmatch(r'(/[A-Za-z0-9_/-]*)?',prefix)
 version='v1' if name=='prowlarr' else 'v3';status,body=reader('http://127.0.0.1:'+str(port)+prefix+'/api/'+version+'/system/status',{'X-Api-Key':key});value=json.loads(body);assert status==200 and isinstance(value.get('version'),str) and str(value.get('appName','')).lower()==name
 return {'api_http':status,'version':value['version'],'application_identity_verified':True}

def seerr(reader=fetch):
 status,body=reader('http://127.0.0.1:5055/api/v1/status');value=json.loads(body);assert status==200 and isinstance(value.get('version'),str);return {'api_http':status,'version':value['version']}

def plex(reader=fetch,preferences=pathlib.Path('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml')):
 status,body=reader('http://127.0.0.1:32400/identity');root=ET.fromstring(body);assert status==200 and root.tag=='MediaContainer' and root.get('version');key=ET.fromstring(preferences.read_bytes()).get('PlexOnlineToken');assert key
 status,catalog=reader('http://127.0.0.1:32400/library/sections',{'X-Plex-Token':key});assert status==200 and ET.fromstring(catalog).tag=='MediaContainer'
 return {'identity_http':200,'authenticated_catalog_http':status,'version':root.get('version'),'catalog_readable':True}

def sab(reader=fetch,paths=None,api_url='https://media-download-01.daemon.home.arpa:8443/api'):
 paths=paths or ['/var/lib/sabnzbd/sabnzbd.ini','/var/lib/sabnzbd/config.ini','/opt/daemon/sabnzbd/sabnzbd.ini','/etc/sabnzbd/sabnzbd.ini'];path=next(pathlib.Path(p) for p in paths if pathlib.Path(p).is_file());cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.read_string('[root]\n'+path.read_text());port=int(cfg['misc']['port']);key=cfg['misc']['api_key'].strip().strip(chr(34));assert key and 0<port<65536
 url=api_url+'?'+urllib.parse.urlencode({'mode':'version','output':'json','apikey':key});status,body=reader(url);value=json.loads(body);assert status==200 and isinstance(value.get('version'),str)
 url=api_url+'?'+urllib.parse.urlencode({'mode':'queue','output':'json','apikey':key,'limit':0});status,body=reader(url);queue=json.loads(body).get('queue');assert status==200 and isinstance(queue,dict) and isinstance(queue.get('status'),str)
 return {'api_http':status,'version':value['version'],'queue_api_readable':True,'queue_state':queue['status']}

def main(role):
 calls={'media_ops':[('seerr','Seerr API',seerr),('sonarr','Sonarr authenticated API',lambda:arr('sonarr')),('radarr','Radarr authenticated API',lambda:arr('radarr')),('prowlarr','Prowlarr authenticated API',lambda:arr('prowlarr'))],'plex':[('plex','Plex identity and authenticated catalogue',plex)],'download':[('sabnzbd','SABnzbd authenticated API',sab)]};assert role in calls
 rows=[check(*item) for item in calls[role]];return {'available':True,'observed_at':time.time(),'issues':[],'state':'healthy' if all(r['state']=='pass' for r in rows) else 'attention','checks':rows,'scope':'Read-only local application API checks; no requests submitted, queue changed, downloads initiated, library names returned or playback claimed.'}
if __name__=='__main__':
 import sys
 print(json.dumps(main(sys.argv[1])))
