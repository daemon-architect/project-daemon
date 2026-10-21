import sys,json,pathlib,hashlib
sys.path.insert(0,'/home/operator/daemon-ops');import tls_logging as t
P=pathlib.Path(__file__).parent
t.HOSTS.update(download='DOWNLOAD_HOST_ADDRESS',media='MEDIA_HOST_ADDRESS')
for name in ['download','media']:
 r=t.host(name,r'''import sys,json,pathlib,os
s=json.load(sys.stdin)['source'];compile(s,'probe','exec');p=pathlib.Path('/usr/local/lib/daemon-bandwidth-probe.py');assert not p.exists() or p.read_text()==s,'Probe changed; review before replacing'
p.write_text(s);p.chmod(0o600);print(json.dumps({'installed':True}))
''',{'source':(P/'probe.py').read_text()})
 print(json.dumps({'host':name,**r}))
js=(P/'before-command.js').read_text();assert js.count('+bandwidthView()+availabilityBoard()')==1
js=js.replace('+bandwidthView()+availabilityBoard()','+bandwidthView()+bandwidthActivityView()+availabilityBoard()')
js=js.replace("command:['improvements','protonEgress','bandwidth',","command:['improvements','protonEgress','bandwidth','bandwidthActivity',")
js+='\n'+(P/'view.js').read_text()
api=(P/'before-api.js').read_text().replace('bandwidth:"bandwidth",','bandwidth:"bandwidth",bandwidthActivity:"bandwidth/activity",')
server=(P/'before-server.py').read_text();needle="        if operation_path == '/api/v1/bandwidth':"
assert server.count(needle)==1
server=server.replace(needle,"""        if operation_path == '/api/v1/bandwidth/activity':
            import time
            data = read_json(PHOENIX_STATE / 'bandwidth-activity-current.json', {'available': False})
            data['stale'] = not data.get('observed_at') or time.time() - data['observed_at'] > 180
            self.send_json(data)
            return
"""+needle)
html=(P/'before-index.html').read_text()
import re
for n in ['command.js','command.css','api.js']:
 html=re.sub(r'('+re.escape(n)+r')(?:\?[^"\s]*)?',r'\1?v=bandwidth-activity-20261020',html)
# command.js imports api.js: explicitly bust that module cache as well.
js=re.sub(r'([\"\x27])\./api\.js(?:\?[^\"\x27]*)?([\"\x27])',r'\1./api.js?v=bandwidth-activity-20261020\2',js)
files={'command.js':js,'command.css':(P/'before-command.css').read_text()+'\n'+(P/'style.css').read_text(),'api.js':api,'index.html':html}
for n,s in files.items():(P/n).write_text(s)
(P/'server.py').write_text(server)
r=t.host('ctrl',r"""import pathlib,json,sys,hashlib,subprocess,time,shutil,os,ssl,urllib.request
v=json.load(sys.stdin);base=pathlib.Path('/opt/daemon/phoenix-next');old=(base/'web').resolve();server=pathlib.Path('/opt/daemon/phoenix/api/server.py')
for n,h in v['expected'].items():
 p=server if n=='server.py' else old/n
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h,'Live source changed'
compile(v['server'],'server','exec');compile(v['collector'],'collector','exec')
backup=pathlib.Path('/var/lib/daemon/bandwidth-activity-checkpoints')/str(time.time_ns());backup.mkdir(parents=True,mode=0o700);shutil.copy2(server,backup/'server.py');(backup/'previous-web').write_text(str(old))
release=base/'releases'/('bandwidth-activity-'+str(time.time_ns()));shutil.copytree(old,release,symlinks=True)
for n,s in v['files'].items():(release/n).write_text(s)
for n in ['command.js','api.js']:
 p=subprocess.run(['node','--input-type=module','--check'],input=v['files'][n],capture_output=True,text=True);assert p.returncode==0,'JavaScript syntax failed'
collector=pathlib.Path('/opt/daemon/phoenix/execution/bandwidth_activity.py');collector.write_text(v['collector']);collector.chmod(0o600)
cfg=pathlib.Path('/etc/daemon/bandwidth-activity.json');cfg.write_text(json.dumps({'download_host':'DOWNLOAD_HOST_ADDRESS','media_host':'MEDIA_HOST_ADDRESS','threshold_bps':300000000}));cfg.chmod(0o600)
unit='''[Unit]
Description=Read-only Phoenix bandwidth activity correlation
After=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/daemon/phoenix/execution/bandwidth_activity.py
TimeoutStartSec=35
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=/opt/daemon/state/phoenix
UMask=0077
'''
timer='''[Unit]
Description=Correlate Phoenix bandwidth every minute
[Timer]
OnBootSec=45
OnUnitActiveSec=60
AccuracySec=3
[Install]
WantedBy=timers.target
'''
for n,s in [('daemon-bandwidth-activity.service',unit),('daemon-bandwidth-activity.timer',timer)]:pathlib.Path('/etc/systemd/system',n).write_text(s)
subprocess.run(['systemctl','daemon-reload'],check=True,capture_output=True)
subprocess.run(['systemctl','start','daemon-bandwidth-activity.service'],check=True,capture_output=True,timeout=40)
d=json.loads(pathlib.Path('/opt/daemon/state/phoenix/bandwidth-activity-current.json').read_text());assert d['sources']['download'] and d['sources']['media'],'Probe unavailable'
def switch(dest):
 p=base/'web.bandwidth-pending';p.unlink(missing_ok=True);p.symlink_to(dest);os.replace(p,base/'web')
try:
 server.write_text(v['server']);subprocess.run(['systemctl','restart','phoenix-api'],check=True,capture_output=True,timeout=25);switch(release)
 ctx=ssl.create_default_context(cafile='/etc/daemon/pki/phoenix/root-ca.crt')
 for attempt in range(15):
  try:
   with urllib.request.urlopen('https://PHOENIX_HOST_ADDRESS:9400/next/command.js',context=ctx,timeout=3) as q:assert q.read().decode()==v['files']['command.js']
   break
  except Exception:
   if attempt==14:raise
   time.sleep(1)
 subprocess.run(['systemctl','enable','--now','daemon-bandwidth-activity.timer'],check=True,capture_output=True)
except Exception:
 switch(old);shutil.copy2(backup/'server.py',server);subprocess.run(['systemctl','restart','phoenix-api'],capture_output=True);raise
print(json.dumps({'deployed':True,'rollback':str(backup),'release':str(release),'events':len(d['events']),'matched':sum(bool(x['matches']) for x in d['events']),'sources':d['sources'],'trusted_https_verified':True}))
""",{'expected':{n:hashlib.sha256((P/('before-'+n)).read_bytes()).hexdigest() for n in ['command.js','command.css','api.js','index.html','server.py']},'files':files,'server':server,'collector':(P/'activity.py').read_text()},timeout=100)
(P/'deployment.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
