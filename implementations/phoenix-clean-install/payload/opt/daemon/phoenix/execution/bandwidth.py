"""Derive bounded WAN observations; never bridge counter resets or collection gaps."""
import json,time,pathlib,os
ROOT=pathlib.Path('/opt/daemon/state/phoenix')
def derive(samples,now):
 intervals=[]
 for a,b in zip(samples,samples[1:]):
  dt=b['at']-a['at'];rx=b['rx']-a['rx'];tx=b['tx']-a['tx']
  valid=0<dt<=180 and a['boot']==b['boot'] and a['interface']==b['interface'] and rx>=0 and tx>=0
  if valid:intervals.append({'start':a['at'],'at':b['at'],'seconds':dt,'download_bytes':rx,'upload_bytes':tx,'download_bps':rx*8/dt,'upload_bps':tx*8/dt})
 latest=intervals[-1] if intervals and samples and intervals[-1]['at']==samples[-1]['at'] else None
 totals={}
 for seconds in [3600,86400]:
  rows=[x for x in intervals if x['start']>=now-seconds]
  totals[str(seconds)]={'download_bytes':sum(x['download_bytes'] for x in rows),'upload_bytes':sum(x['upload_bytes'] for x in rows),'covered_seconds':sum(x['seconds'] for x in rows),'window_seconds':seconds}
 return {'latest':latest,'totals':totals,'series':[x for x in intervals if x['at']>=now-3600],'recording_since':samples[0]['at'] if samples else None}
def write(name,data):
 p=ROOT/name;t=p.with_suffix('.tmp');t.write_text(json.dumps(data));t.chmod(0o640);os.replace(t,p)
def collect():
 now=time.time();source=json.loads((ROOT/'cerberus-current.json').read_text());wan=source.get('wan_counters',{})
 try:samples=json.loads((ROOT/'bandwidth-history.json').read_text())
 except (OSError,ValueError):samples=[]
 samples=[x for x in samples if x['at']>=now-90000]
 valid=source.get('available') and wan.get('available') and 0<=now-source.get('observed_at',0)<=180
 if valid:
  sample={'at':source['observed_at'],'rx':wan['download_bytes'],'tx':wan['upload_bytes'],'boot':wan['boot_id'],'interface':wan['interface']}
  if not samples or sample['at']>samples[-1]['at']:samples.append(sample)
 d=derive(samples,now);d.update(available=bool(valid),observed_at=source.get('observed_at'),attempted_at=now,interface=wan.get('interface'),source='Cerberus WAN physical-interface counters',scope='Internet edge; all routed environments',retention_hours=25)
 d['reason']='Minute-average WAN traffic. Recorded totals exclude missing intervals and counter resets; partial coverage is shown. Not an ISP billing meter or speed test.'
 if not valid:d['latest']=None
 write('bandwidth-history.json',samples);write('bandwidth-current.json',d)
if __name__=='__main__':collect()
