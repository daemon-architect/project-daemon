"""Read-only media evidence. No titles, paths, credentials or identities leave host."""
import datetime, hashlib, json, pathlib, sqlite3, sys, time

def stamp(s):
    try: return datetime.datetime.fromisoformat(str(s).replace('Z','+00:00')).replace(tzinfo=datetime.timezone.utc).timestamp()
    except (ValueError,TypeError): return None

def digest(s): return hashlib.sha256(str(s).encode()).hexdigest()
def db(p):
    c=sqlite3.connect('file:'+p+'?mode=ro',uri=True,timeout=2);c.row_factory=sqlite3.Row;return c

def download():
    c=db('/var/lib/sabnzbd/admin/history1.db')
    rows=[{'job':digest(r['nzo_id']),'completed':r['completed'],'added':r['time_added'],'status':r['status'],'bytes':r['downloaded'],'download_seconds':r['download_time'],'processing_seconds':r['postproc_time']} for r in c.execute('select nzo_id,completed,time_added,status,downloaded,download_time,postproc_time from history where completed>? order by completed desc limit 200',(time.time()-172800,))]
    # Only read selected config values; never serialize the config or errors.
    from configobj import ConfigObj
    import urllib.request,urllib.parse
    cfg=ConfigObj('/var/lib/sabnzbd/sabnzbd.ini')['misc']
    q=json.load(urllib.request.urlopen('http://DOWNLOAD_HOST_ADDRESS:8085/api?'+urllib.parse.urlencode({'mode':'queue','output':'json','apikey':cfg['api_key'],'limit':100}),timeout=4))['queue']
    slots=[{'job':digest(r['nzo_id']),'remaining_mb':float(r.get('mbleft',0)),'total_mb':float(r.get('mb',0))} for r in q.get('slots',[])[:100]]
    counters={p.name:int((p/'statistics/rx_bytes').read_text()) for p in pathlib.Path('/sys/class/net').iterdir() if (p/'device').exists()}
    return {'history':rows,'queue':{'state':q.get('status'),'bytes_per_second':float(q.get('kbpersec',0))*1024,'jobs':slots},'rx':sum(counters.values()),'boot':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def media():
    result=[];coverage={}
    try: seerr=db('/var/lib/media-automation/seerr/db/db.sqlite3')
    except Exception: seerr=None
    for app in ['radarr','sonarr']:
        try:
            c=db('/var/lib/media-automation/'+app+'/'+app+'.db')
            for r in c.execute("select * from History where Date>? and EventType in (1,3) order by Date desc limit 200",(datetime.datetime.fromtimestamp(time.time()-172800,datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),)):
                if not r['DownloadId']:continue
                d=json.loads(r['Data'] or '{}');x={'job':digest(r['DownloadId']),'app':app,'at':stamp(r['Date']),'event':'grab' if r['EventType']==1 else 'import','source':'RSS feed' if d.get('releaseSource')=='Rss' else 'Application request','client':'SABnzbd' if d.get('downloadClient')=='SABnzbd' else 'Other downloader'}
                if app=='radarr' and seerr:
                    m=c.execute('select mm.TmdbId from Movies m join MovieMetadata mm on mm.Id=m.MovieMetadataId where m.Id=?',(r['MovieId'],)).fetchone()
                    if m:
                        req=seerr.execute('select r.id,r.createdAt,r.isAutoRequest from media_request r join media m on m.id=r.mediaId where m.tmdbId=? and m.mediaType=? order by r.createdAt desc limit 1',(m[0],'movie')).fetchone()
                        if req and stamp(req['createdAt'])<=x['at']:
                            x['request']={'number':req['id'],'at':stamp(req['createdAt']),'origin':'Seerr automatic request (watchlist)' if req['isAutoRequest'] else 'Seerr request'}
                result.append(x)
            coverage[app]=True
        except Exception:coverage[app]=False
    return {'events':result,'coverage':coverage,'seerr_available':seerr is not None}
if __name__=='__main__':
    try:
        data=download() if sys.argv[1]=='download' else media()
        print(json.dumps({'available':True,'observed_at':time.time(),**data}))
    except Exception: print(json.dumps({'available':False,'observed_at':time.time(),'error':'Read-only application evidence unavailable'}))
