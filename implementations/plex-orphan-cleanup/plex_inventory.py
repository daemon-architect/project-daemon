#!/usr/bin/python3
"""Complete local Plex inventory. Secret remains local; output is private control data."""
import json,os,pathlib,time,urllib.request,xml.etree.ElementTree as ET,sys
ROOT=pathlib.Path('/srv/plex/media')
def main():
 token=ET.parse('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml').getroot().get('PlexOnlineToken');assert token,'Plex authentication unavailable'
 def api(path):
  with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:32400'+path,headers={'X-Plex-Token':token}),timeout=15) as r:return ET.fromstring(r.read())
 assert os.path.ismount(ROOT),'Media mount unavailable'
 sections=api('/library/sections');chosen=[x for x in sections.findall('Directory') if x.get('type') in ('movie','show')]
 assert chosen and all(x.get('refreshing')=='0' for x in chosen),'Library scan incomplete'
 assert int(api('/status/sessions').get('size','-1'))==0,'Playback active'
 result={'observed_at':time.time(),'complete':True,'sections':[],'indexed':[]}
 for section in chosen:
  key=section.get('key');assert key.isdigit();paths=[]
  for loc in section.findall('Location'):
   p=pathlib.Path(loc.get('path',''));assert p.is_absolute() and p.is_relative_to(ROOT) and p!=ROOT and p.resolve()==p and p.is_dir(),'Library location unavailable'
   paths.append(str(p.relative_to(ROOT)))
  assert paths,'Library has no locations';start=0;total=None;files=[]
  while True:
   page=api('/library/sections/'+key+'/all?type='+('4' if section.get('type')=='show' else '1')+'&X-Plex-Container-Start='+str(start)+'&X-Plex-Container-Size=500')
   n=int(page.get('size','-1'));count=int(page.get('totalSize','-1'));offset=int(page.get('offset','-1'));items=page.findall('Video')
   assert 0<=count<=50000 and n==len(items) and offset==start,'Incomplete pagination'
   if total is None:
    assert count>0,'Empty video library cannot authorize orphan deletion';total=count
   assert total==count,'Library changed during inventory'
   for part in page.iter('Part'):
    p=pathlib.Path(part.get('file',''));assert p.is_absolute() and p.is_relative_to(ROOT),'Unexpected library path';files.append(str(p.relative_to(ROOT)))
   start+=n
   if start==total:break
   assert n>0 and start<total,'Incomplete inventory'
  result['sections'].append({'key':key,'roots':paths,'scanned_at':int(section.get('scannedAt','0'))});result['indexed']+=files
 again=api('/library/sections');lookup={x.get('key'):x for x in again.findall('Directory')}
 for s in result['sections']:assert lookup[s['key']].get('refreshing')=='0' and int(lookup[s['key']].get('scannedAt','0'))==s['scanned_at'],'Scan changed during inventory'
 result['indexed']=sorted(set(result['indexed']));result['observed_at']=time.time();print(json.dumps(result))
if __name__=='__main__':main()
