"""Allowlisted Enterprise runtime checks; no media titles, users or key values."""
import json,os,pathlib,re,subprocess,time,urllib.request,xml.etree.ElementTree as E

def cmd(a):return subprocess.run(a,capture_output=True,text=True,timeout=12)
def active(u):return cmd(['systemctl','is-active','--quiet',u]).returncode==0

def collect():
    out={'observed_at':time.time(),'kernel':os.uname().release,'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'sshd_valid':cmd(['/usr/sbin/sshd','-t']).returncode==0,'services':{},'applications':{},'boot_files':{}}
    for u in ['sshd','rsyslog','auditd','wazuh-agent','elastic-agent','qemu-guest-agent','nginx','plexmediaserver','radarr','sonarr','prowlarr','seerr','daemon-sabnzbd','daemon-proton-guard','daemon-usenet-guard','wazuh-manager','wazuh-indexer','wazuh-dashboard','filebeat']:
        if cmd(['systemctl','show',u,'-p','LoadState','--value']).stdout.strip()=='loaded':out['services'][u]=active(u)
    q=cmd(['grubby','--default-kernel']);out['selected_kernel']=pathlib.Path(q.stdout.strip()).name if q.returncode==0 else None
    for name in ['vmlinuz-'+INPUT['expected_kernel'],'initramfs-'+INPUT['expected_kernel']+'.img']:
        p=pathlib.Path('/boot')/name;out['boot_files'][name]=p.is_file() and p.stat().st_size>1024*1024
    out['modules_present']=(pathlib.Path('/usr/lib/modules')/INPUT['expected_kernel']/'modules.dep').exists()
    out['selinux_enforcing']=cmd(['getenforce']).stdout.strip()=='Enforcing'
    for name,api in [('radarr','v3'),('sonarr','v3'),('prowlarr','v1')]:
        candidates=[pathlib.Path('/var/lib')/name/'config.xml',pathlib.Path('/var/lib/daemon')/name/'config.xml']
        command=cmd(['systemctl','show',name,'-p','ExecStart','--value']).stdout
        match=re.search(r'-data=([^\s;}]+)',command)
        if match:candidates.append(pathlib.Path(match.group(1))/'config.xml')
        p=next((p for p in candidates if p.is_file()),None)
        if p is None:continue
        c=E.parse(p).getroot();port=c.findtext('Port');key=c.findtext('ApiKey');base=(c.findtext('UrlBase') or '').rstrip('/')
        try:
            req=urllib.request.Request('http://127.0.0.1:'+port+base+'/api/'+api+'/system/status',headers={'X-Api-Key':key})
            with urllib.request.urlopen(req,timeout=8) as r:d=json.load(r);out['applications'][name]={'http':r.status,'version':d.get('version')}
            if name in ['radarr','sonarr']:
                with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:'+port+base+'/api/'+api+'/command',headers={'X-Api-Key':key}),timeout=8) as r:d=json.load(r)
                out['applications'][name]['active_commands']=sum(str(x.get('status','')).lower() in ['queued','started'] for x in d)
        except Exception:out['applications'][name]={'available':False}
    if out['services'].get('plexmediaserver'):
        p=pathlib.Path('/var/lib/plexmediaserver/Library/Application Support/Plex Media Server/Preferences.xml');token=E.parse(p).getroot().get('PlexOnlineToken')
        with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:32400/status/sessions',headers={'X-Plex-Token':token}),timeout=8) as r:d=E.fromstring(r.read());out['applications']['plex']={'http':r.status,'active_sessions':int(d.get('size','0'))}
    jobs=json.loads(cmd(['systemctl','list-units','--all','--type=service','--output=json']).stdout)
    out['active_processing_jobs']=sum(x['sub'] in ['running','start'] and any(w in x['unit'] for w in ['import','library-safety','reconcile','auto-update','verification']) for x in jobs)
    return out
print(json.dumps(collect()))
