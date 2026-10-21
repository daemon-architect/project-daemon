"""Bounded WAN event correlation. A matched workflow does not prove WAN attribution."""
import concurrent.futures, hashlib, json, os, pathlib, subprocess, time, pwd
ROOT=pathlib.Path('/opt/daemon/state/phoenix')

def read(p,default):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return default

def windows(series,threshold=300_000_000):
    out=[]
    for row in sorted(series,key=lambda x:x['at']):
        if max(row['download_bps'],row['upload_bps'])<threshold or row['seconds']<30:continue
        if out and row['start']-out[-1]['end']<=90:
            e=out[-1];e['end']=row['at'];e['download_bytes']+=row['download_bytes'];e['upload_bytes']+=row['upload_bytes'];e['peak_bps']=max(e['peak_bps'],row['download_bps'],row['upload_bps'])
        else:out.append({'id':'wan-'+str(int(row['start'])),'start':row['start'],'end':row['at'],'download_bytes':row['download_bytes'],'upload_bytes':row['upload_bytes'],'peak_bps':max(row['download_bps'],row['upload_bps'])})
    return out

def correlate(event,download,media):
    e=dict(event);matches=[]
    for h in download.get('history',[]):
        # Completion is after postprocessing. Queue-added time alone is not download-start proof.
        end=h['completed']-h.get('processing_seconds',0)
        start=end-h.get('download_seconds',0)-120
        if end<e['start'] or start>e['end']:continue
        links=[x for x in media.get('events',[]) if x['job']==h['job']]
        if not links:continue
        grabs=[x for x in links if x['event']=='grab'];imports=[x for x in links if x['event']=='import']
        req=next((x['request'] for x in links if x.get('request')),None)
        matches.append({'job':h['job'],'application':links[0]['app'],'bytes':h['bytes'],'download_status':h['status'],'completed':h['completed'],'imported_at':max((x['at'] for x in imports),default=None),'request':req,'grabbed_at':min((x['at'] for x in grabs),default=None),'trigger':grabs[0]['source'] if grabs else 'Not retained','workflow_verified':True})
    e['matches']=matches[:20]
    # No exact flow-byte attribution is currently available through this feed.
    e['attribution']='Likely media download' if matches and e['download_bytes']>e['upload_bytes'] else 'Unexplained'
    e['evidence']='Matched application job identifiers and overlapping download interval; total WAN traffic can include other devices.' if matches else 'No matching completed media job in the collected evidence. This is not proof of malicious activity.'
    return e

def probe(address,mode):
    exe='/opt/daemon/sabnzbd/venv/bin/python' if mode=='download' else '/usr/bin/python3'
    try:
        p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=4','root@'+address,exe+' /usr/local/lib/daemon-bandwidth-probe.py '+mode],capture_output=True,text=True,timeout=12)
        if p.returncode or len(p.stdout)>256000:raise ValueError()
        return json.loads(p.stdout)
    except Exception:return {'available':False,'observed_at':time.time(),'error':'Read-only application evidence unavailable'}

def main():
    now=time.time();cfg=read(pathlib.Path('/etc/daemon/bandwidth-activity.json'),{})
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(probe,cfg['download_host'],'download');b=pool.submit(probe,cfg['media_host'],'media');download,media=a.result(),b.result()
    bw=read(ROOT/'bandwidth-current.json',{});old=read(ROOT/'bandwidth-activity-current.json',{})
    # Existing 25-hour WAN history is used for stable episode identities beyond the chart window.
    import sys
    sys.path.insert(0,'/opt/daemon/phoenix/execution');from bandwidth import derive
    series=derive(read(ROOT/'bandwidth-history.json',[]),now)['series']
    # derive exposes last hour; retain older episode results rather than fabricating fresh evidence.
    events={x['id']:x for x in old.get('events',[]) if x['end']>now-7*86400}
    for event in windows(series,cfg.get('threshold_bps',300000000)):
        prior=next((x for x in events.values() if x['start']<=event['start']<=x['end']),None)
        if prior and prior['start']<event['start']:continue
        result=correlate(event,download,media)
        if not (download.get('available') and media.get('available')) and event['id'] in events:
            result=events[event['id']]
        events[result['id']]=result
    data={'available':bool(bw.get('available') and 0<=now-bw.get('observed_at',0)<=180),'observed_at':now,'wan_observed_at':bw.get('observed_at'),'sources':{'download':download.get('available',False),'media':media.get('available',False),'coverage':media.get('coverage',{})},'queue':download.get('queue',{}),'events':sorted(events.values(),key=lambda x:x['start'],reverse=True)[:100],'threshold_bps':cfg.get('threshold_bps',300000000),'poll_seconds':60,'retention_days':7,'limit':'Media workflow attribution only. Other clients, updates, backups and encrypted flows require additional evidence. WAN measurements are minute averages; no automatic blocking.'}
    data['unexplained_count']=sum(x['attribution']=='Unexplained' for x in data['events'] if x['end']>now-86400)
    p=ROOT/'bandwidth-activity-current.json';tmp=p.with_suffix('.new');tmp.write_text(json.dumps(data));tmp.chmod(0o640);os.chown(tmp,0,pwd.getpwnam('phoenix-web').pw_gid);os.replace(tmp,p)
if __name__=='__main__':main()
