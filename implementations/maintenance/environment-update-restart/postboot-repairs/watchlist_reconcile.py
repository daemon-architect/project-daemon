#!/usr/bin/python3
"""Cancel unfulfilled Plex-watchlist requests using supported APIs; never delete media files."""
import json, pathlib, sqlite3, urllib.request, urllib.parse, urllib.error, ssl, time, os, fcntl, sys, http.cookiejar
ROOT=pathlib.Path('/var/lib/daemon/watchlist-reconcile')
SETTINGS=pathlib.Path('/var/lib/media-automation/seerr/settings.json')
DB='/var/lib/media-automation/seerr/db/db.sqlite3'
"""Categorize an existing exception without recording its URL or message."""
import socket,ssl,urllib.error
def failure_category(error):
 reason=error.reason if isinstance(error,urllib.error.URLError) else error
 if isinstance(reason,ssl.SSLCertVerificationError):return 'tls_certificate_verification_failed'
 if isinstance(reason,ssl.SSLError):return 'tls_negotiation_failed'
 if isinstance(reason,socket.gaierror):return 'dns_resolution_failed'
 if isinstance(reason,(TimeoutError,socket.timeout)):return 'request_timed_out'
 if isinstance(reason,ConnectionRefusedError):return 'connection_refused'
 if isinstance(reason,PermissionError):return 'local_permission_denied'
 if isinstance(reason,OSError):return 'operating_system_network_error'
 return 'unclassified_error'

class SafetyError(Exception):pass
def tls_context():
 ctx=ssl.create_default_context();ctx.load_verify_locations(cafile='/etc/daemon-watchlist-reconcile/root-ca.crt');return ctx
def require(ok,msg):
 if not ok:raise SafetyError(msg)
def request(url,key=None,data=None,method=None,headers=None,opener=None):
 h=dict(headers or {})
 if key:h['X-Api-Key']=key
 body=None
 if data is not None:
  body=json.dumps(data).encode();h['Content-Type']='application/json'
 q=urllib.request.Request(url,data=body,headers=h,method=method)
 op=opener or urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()))
 with op.open(q,timeout=20) as r:
  raw=r.read();return json.loads(raw) if raw else None

def watchlist(token):
 base='https://discover.provider.plex.tv';headers={'X-Plex-Token':token,'Accept':'application/json'}
 found=set();seen=set();offset=0;total=None
 while True:
  url=base+'/library/sections/watchlist/all?'+urllib.parse.urlencode({'X-Plex-Container-Start':offset,'X-Plex-Container-Size':100,'includeGuids':1})
  v=request(url,headers=headers)['MediaContainer'];n=v.get('totalSize');items=v.get('Metadata',[])
  require(isinstance(n,int) and 0<=n<=10000 and isinstance(items,list),'Invalid watchlist response')
  require(total is None or total==n,'Watchlist changed during pagination');total=n
  require(v.get('offset',offset)==offset and v.get('size',len(items))==len(items),'Incomplete watchlist page')
  for x in items:
   rk=str(x.get('ratingKey',''));require(rk and rk not in seen,'Duplicate/missing watchlist item');seen.add(rk)
   require(x.get('type') in ['movie','show'],'Unknown watchlist media type')
   guids=x.get('Guid',[])
   if not any(g.get('id','').startswith('tmdb://') for g in guids):
    meta=request(base+'/library/metadata/'+urllib.parse.quote(rk,safe='')+'?includeGuids=1',headers=headers)['MediaContainer']
    detail=meta.get('Metadata',meta.get('Video',[]));require(len(detail)==1,'Unresolved watchlist metadata');guids=detail[0].get('Guid',[])
   ids=[g['id'].split('://',1)[1] for g in guids if g.get('id','').startswith('tmdb://')]
   require(len(ids)==1 and ids[0].isdigit(),'Unresolved watchlist TMDB identifier')
   found.add(('tv' if x['type']=='show' else 'movie',int(ids[0])))
  offset+=len(items)
  if offset==total:break
  require(items and offset<total,'Truncated watchlist')
 require(len(seen)==total,'Watchlist count mismatch')
 return found

def dbrows():
 c=sqlite3.connect('file:'+DB+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
 try:
  users=[dict(r) for r in c.execute("select id,plexToken from user where plexToken is not null and plexToken!=''")]
  rows=[dict(r) for r in c.execute('select r.id,r.status,r.createdAt,r.type,r.isAutoRequest,r.is4k,r.requestedById,r.mediaId,m.tmdbId,m.tvdbId,m.status mediaStatus,m.status4k,m.externalServiceId,m.externalServiceId4k,m.serviceId,m.serviceId4k from media_request r join media m on m.id=r.mediaId')]
  return users,rows
 finally:c.close()

def eligibility(r,rows,lists):
 if not r['isAutoRequest'] or r['status'] not in [1,2,5]:return 'not_unfinished_automatic_request'
 if r['is4k']:return 'separate_4k_request_preserved'
 if r['mediaStatus'] in [4,5]:return 'media_available_or_partially_available'
 key=(r['type'],r['tmdbId'])
 if r['requestedById'] not in lists:return 'watchlist_owner_unavailable'
 if any(key in items for items in lists.values()):return 'still_on_a_watchlist'
 if any(x['id']!=r['id'] and x['mediaId']==r['mediaId'] and x['status']!=3 and (not x['isAutoRequest'] or x['requestedById']!=r['requestedById']) for x in rows):return 'another_user_or_manual_request'
 return None

class Arr:
 def __init__(self,app,cfg):
  require(cfg['hostname'] in ['127.0.0.1','localhost'],'Unexpected media backend host')
  self.app=app;self.cfg=cfg;self.base='http://127.0.0.1:'+str(cfg['port'])+'/'+app+'/api/v3';self.key=cfg['apiKey'];self.kind='movie' if app=='radarr' else 'series'
 def call(self,path,**kw):return request(self.base+path,key=self.key,**kw)
 def target(self,r):
  require(not r['is4k'],'Unsupported 4K target')
  if r['status']==5:raise SafetyError('Failed request requires review before backend removal')
  ident=r['externalServiceId'];require(ident is not None,'Missing external service mapping')
  item=self.call('/'+self.kind+'/'+str(ident));field='tmdbId' if self.app=='radarr' else 'tvdbId';require(item.get(field)==r[field],'Media identity mismatch')
  require(not item.get('hasFile') and item.get('statistics',{}).get('episodeFileCount',0)==0,'Completed files present')
  if self.app=='sonarr':require(not self.call('/episodefile?seriesId='+str(ident)),'Completed episodes present')
  # Retain items established before the automatic request: ownership cannot be proven.
  import datetime
  added=datetime.datetime.fromisoformat(item['added'].replace('Z','+00:00')).timestamp()
  created=datetime.datetime.fromisoformat(r['createdAt']).replace(tzinfo=datetime.timezone.utc).timestamp()
  require(added>=created-120,'Backend item predates automatic request')
  q=self.call('/queue?page=1&pageSize=1000&includeUnknownMovieItems=true&includeUnknownSeriesItems=true')
  require(isinstance(q.get('records'),list) and q['totalRecords']<=len(q['records']),'Incomplete download queue')
  jobs=[x for x in q['records'] if x.get(self.kind+'Id')==ident]
  for j in jobs:
   require(j.get('status','').lower() in ['downloading','paused','queued','delay'],'Download already complete or state uncertain')
   require(float(j.get('sizeleft',j.get('sizeLeft',0)))>0,'Download already complete')
  return item,jobs

def cancel_job(arr,j):
 clients=arr.call('/downloadclient');matches=[c for c in clients if c.get('name')==j.get('downloadClient')]
 if not matches and j.get('downloadClientId') is not None:matches=[c for c in clients if c['id']==j['downloadClientId']]
 require(len(matches)==1,'Ambiguous download client');client=matches[0];f={x['name']:x.get('value') for x in client['fields']}
 require(f.get('useSsl') and f.get('host')=='media-download-01.daemon.home.arpa','Unexpected downloader target')
 base='https://'+f['host']+':'+str(f['port'])+(f.get('urlBase') or '').rstrip('/');did=j.get('downloadId');require(isinstance(did,str) and did,'Missing download identifier')
 jar=http.cookiejar.CookieJar();op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()),urllib.request.HTTPCookieProcessor(jar))
 def form(path,fields):
  q=urllib.request.Request(base+path,data=urllib.parse.urlencode(fields).encode(),headers={'Referer':base+'/'})
  with op.open(q,timeout=20) as r:
   raw=r.read()
   try:return json.loads(raw)
   except ValueError:return raw.decode()
 if client['implementation']=='Sabnzbd':
  def sab(**kw):return form('/api',{'apikey':f['apiKey'],'output':'json',**kw})
  q=sab(mode='queue',start=0,limit=10000)['queue'];slots=q['slots'];require(int(q.get('noofslots',len(slots)))<=len(slots),'Incomplete SAB queue')
  jobs=[x for x in slots if x.get('nzo_id')==did];require(len(jobs)==1 and float(jobs[0].get('mbleft',0))>0,'SAB job complete or unavailable')
  require(sab(mode='queue',name='pause',value=did).get('status') is True,'SAB pause failed')
  q=sab(mode='queue',start=0,limit=10000)['queue'];jobs=[x for x in q['slots'] if x.get('nzo_id')==did]
  require(len(jobs)==1 and float(jobs[0].get('mbleft',0))>0 and jobs[0].get('status')=='Paused','SAB job could not be safely paused')
  require(sab(mode='queue',name='delete',value=did,del_files=0).get('status') is True,'SAB cancellation failed')
 elif client['implementation']=='QBittorrent':
  require(form('/api/v2/auth/login',{'username':f['username'],'password':f['password']})=='Ok.','Torrent client login failed')
  def info():
   x=form('/api/v2/torrents/info',{'hashes':did});require(isinstance(x,list) and len(x)==1,'Torrent unavailable');require(x[0]['progress']<1 and x[0].get('amount_left',0)>0,'Torrent complete');return x[0]
  info();form('/api/v2/torrents/stop',{'hashes':did});x=info();require(x['state'] in ['stoppedDL','pausedDL'],'Torrent not stopped');form('/api/v2/torrents/delete',{'hashes':did,'deleteFiles':'false'})
 else:raise SafetyError('Unsupported download client')
 # Drop only the tracker queue entry; downloader removal above explicitly retains files.
 arr.call('/queue/'+str(j['id'])+'?removeFromClient=false&blocklist=false&skipRedownload=true',method='DELETE')


def main():
 os.umask(0o077);ROOT.mkdir(parents=True,exist_ok=True);lock=(ROOT/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 apply='--apply' in sys.argv;now=time.time();statepath=ROOT/'state.json';state=json.loads(statepath.read_text()) if statepath.exists() else {'pending':{}};out={'observed_at':now,'mode':'apply' if apply else 'observe','cancelled':[],'held':[],'status':'healthy'}
 def save():
  tmp=ROOT/'current.tmp';tmp.write_text(json.dumps(out,indent=2));tmp.replace(ROOT/'current.json');tmp=ROOT/'state.tmp';tmp.write_text(json.dumps(state));tmp.replace(statepath)
 try:
  settings=json.loads(SETTINGS.read_text());key=settings['main']['apiKey'];users,rows=dbrows();require(users,'No Plex watchlist accounts');lists={u['id']:watchlist(u['plexToken']) for u in users};out['watchlist_items']={str(k):len(v) for k,v in lists.items()};pending={};candidates=[]
  for r in rows:
   reason=eligibility(r,rows,lists)
   if reason:continue
   rid=str(r['id']);p=state['pending'].get(rid,{'first':now,'checks':0});p['checks']+=1;pending[rid]=p;candidates.append(r)
  state['pending']=pending;out['absent_candidates']=len(candidates)
  for r in candidates[:10]:
   rid=str(r['id']);p=pending[rid]
   if not apply or p['checks']<2 or now-p['first']<180:
    out['held'].append({'request_id':r['id'],'reason':'awaiting_two_checks_and_three_minutes'});continue
   try:
    _,fresh=dbrows();latest=next((x for x in fresh if x['id']==r['id']),None);require(latest and not eligibility(latest,fresh,lists),'Request changed');r=latest
    app='radarr' if r['type']=='movie' else 'sonarr';servers=[x for x in settings[app] if x['id']==r['serviceId'] and not x.get('is4k')]
    if p.get('backend_removed'):arr=None
    elif r['externalServiceId'] is None:
     # Only remove an unmapped/failed request if no backend contains that title.
     for cfg in settings[app]:
      a=Arr(app,cfg);field='tmdbId' if app=='radarr' else 'tvdbId'
      require(r[field] is not None,'Missing identity for orphan check')
      require(not any(x.get(field)==r[field] for x in a.call('/'+a.kind)),'Unmapped request has backend media; preserve')
     arr=None
    else:
     require(len(servers)==1,'Unknown backend mapping');arr=Arr(app,servers[0]);item,jobs=arr.target(r)
     # Stop future searches first. Preserve data even if a concurrent transfer finishes.
     item['monitored']=False
     if app=='sonarr':
      for season in item.get('seasons',[]):season['monitored']=False
     arr.call('/'+arr.kind+'/'+str(item['id']),data=item,method='PUT')
     for j in jobs:cancel_job(arr,j)
     arr.target(r) # Recheck completed-file protection immediately before removing the empty record.
     arr.call('/'+arr.kind+'/'+str(item['id'])+'?deleteFiles=false&addImportExclusion=false',method='DELETE')
     p['backend_removed']=True;p['title']=item.get('title')
     for other in candidates:
      if other['mediaId']==r['mediaId'] and str(other['id']) in pending:
       pending[str(other['id'])]['backend_removed']=True;pending[str(other['id'])]['title']=item.get('title')
     save()
    request('http://127.0.0.1:5055/api/v1/request/'+rid,key=key,method='DELETE')
    out['cancelled'].append({'request_id':r['id'],'title':p.get('title'),'media_type':r['type'],'tmdb_id':r['tmdbId'],'reason':'removed_from_all_watchlists','files_deleted':False});pending.pop(rid,None)
   except Exception as e:
    out['held'].append({'request_id':r['id'],'reason':str(e) if isinstance(e,SafetyError) else type(e).__name__});out['status']='attention'
  state['last_success']=now;save()
 except Exception as e:
  state['pending']={};out['status']='error';out['error']=str(e) if isinstance(e,SafetyError) else type(e).__name__;out['failure_category']=failure_category(e);save()
 audit=ROOT/'audit.jsonl'
 if audit.exists() and audit.stat().st_size>2*1024*1024:
  for n in [2,1]:
   old=ROOT/('audit.jsonl.'+str(n));new=ROOT/('audit.jsonl.'+str(n+1))
   if old.exists():old.replace(new)
  audit.replace(ROOT/'audit.jsonl.1')
 with audit.open('a') as f:f.write(json.dumps(out)+'\n')
 # Journal contains bounded operational summaries, never URLs, credentials or tokens.
 print(json.dumps(out));return 1 if out['status']=='error' else 0
if __name__=='__main__':sys.exit(main())
