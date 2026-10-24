#!/usr/bin/python3
"""Ask Plex to refresh existing video libraries, without editing their configuration."""
import json,urllib.request,xml.etree.ElementTree as E
p=E.parse('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml').getroot();token=p.get('PlexOnlineToken')
def get(path):
 with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:32400'+path,headers={'X-Plex-Token':token}),timeout=15) as r:return r.read()
sections=E.fromstring(get('/library/sections'));n=0
for x in sections.findall('Directory'):
 if x.get('type') in ('movie','show') and x.get('refreshing')=='0':
  key=x.get('key');assert key.isdigit();get('/library/sections/'+key+'/refresh');n+=1
print(json.dumps({'scans_requested':n}))
