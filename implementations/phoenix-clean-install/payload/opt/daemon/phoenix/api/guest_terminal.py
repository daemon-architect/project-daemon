"""Forge guest command sessions. Commands never execute in the host shell."""
import base64,json,secrets,shlex,subprocess,threading,time,urllib.request,urllib.error
from infrastructure_inventory import inventory
import broker_auth
SESSIONS={}
LOCK=threading.Lock()
SLOTS=threading.BoundedSemaphore(4)
SSH=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','root@192.168.80.10']
def remote(argv, expected=None):
    data=json.dumps({'argv':argv,'expected_name':expected}).encode()
    q=urllib.request.Request('http://127.0.0.1:9401/guest',data=data,headers={'Content-Type':'application/json',**broker_auth.headers('terminal')})
    try:
        with urllib.request.urlopen(q,timeout=55) as r:result=json.load(r)
    except (urllib.error.HTTPError,urllib.error.URLError):raise ValueError('Guest agent is unavailable or the command request failed')
    return result
def target(vmid,expected):
    if type(vmid) is not int or not 100 <= vmid <= 999999:raise ValueError('Invalid guest')
    g=next((g for g in inventory().get('guests',[]) if g['vmid']==vmid),None)
    if not g or g.get('template') or g.get('type')!='qemu' or g.get('status')!='running' or g.get('name')!=expected:raise ValueError('Guest is stopped, unavailable, or its identity changed')
    live=remote(['pvesh','get','/cluster/resources','--type','vm','--output-format','json'])
    if not any(x.get('vmid')==vmid and x.get('name')==expected and x.get('type')=='qemu' and x.get('status')=='running' and not x.get('template') for x in live):raise ValueError('Live guest identity changed')
    return g
def request(payload):
    if not isinstance(payload,dict) or set(payload)-{'vmid','name','command','session'}:raise ValueError('Invalid terminal request')
    if not SLOTS.acquire(blocking=False):raise ValueError('Terminal requests busy; retry shortly')
    try:
        now=time.time()
        with LOCK:
            for k in list(SESSIONS):
                if SESSIONS[k]['expires']<now:SESSIONS.pop(k,None)
        if payload.get('session'):
            with LOCK:s=SESSIONS.get(payload['session'])
            if not s or s['vmid']!=payload.get('vmid') or s['name']!=payload.get('name'):raise ValueError('Command session expired')
            target(s['vmid'],s['name'])
            result=remote(['qm','guest','exec-status',str(s['vmid']),str(s['pid'])],s['name']);token=payload['session']
        else:
            command=payload.get('command')
            if not isinstance(command,str) or not 1 <= len(command) <= 4096 or '\x00' in command:raise ValueError('Use a command of 1–4096 characters')
            g=target(payload.get('vmid'),payload.get('name'))
            if str(g.get('config',{}).get('ostype','')).startswith('win'):
                script="$ProgressPreference='SilentlyContinue';"+command
                argv=['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(script.encode('utf-16le')).decode()]
            else:argv=['/bin/bash','-lc',command]
            result=remote(['qm','guest','exec',str(g['vmid']),'--timeout','1','--']+argv,g['name']);token=secrets.token_hex(24)
            if result.get('pid'):
                with LOCK:SESSIONS[token]={'pid':result['pid'],'vmid':g['vmid'],'name':g['name'],'expires':now+1800}
        if not result.get('exited'):return {'running':True,'session':token}
        with LOCK:SESSIONS.pop(token,None)
        return {'running':False,'exitcode':result.get('exitcode'), 'stdout':result.get('out-data','')[:262144],'stderr':result.get('err-data','')[:262144],'truncated':bool(result.get('out-truncated') or result.get('err-truncated'))}
    finally:SLOTS.release()

def connection(payload):
    import ipaddress,socket
    if not isinstance(payload,dict) or set(payload)-{'vmid','name'}:raise ValueError('Invalid connection request')
    g=target(payload.get('vmid'),payload.get('name'))
    try:interfaces=remote(['qm','guest','cmd',str(g['vmid']),'network-get-interfaces'],g['name'])
    except ValueError:
        if g['vmid'] not in (681,682):raise
        interfaces=[]
    preferred='net1' if g['vmid']==103 and 'bridge=vmbr0' in g.get('config',{}).get('net1','') else 'net0'
    net0=str(g.get('config',{}).get(preferred,'')).split(',')[0]
    mac=net0.split('=',1)[-1].lower()
    ips=[]
    for iface in interfaces:
        for item in iface.get('ip-addresses',[]):
            try:
                ip=ipaddress.ip_address(item['ip-address'])
                if ip.version==4 and ip.is_private and not ip.is_loopback and not ip.is_link_local:
                    priority=0 if iface.get('hardware-address','').lower()==mac else 1
                    ips.append((priority,0 if str(ip).startswith('192.168.') else 1,str(ip)))
            except (ValueError,KeyError):pass
    address_source='guest-agent observation'
    if not ips and g['vmid'] in (681,682):
        expected_name,expected_ip,expected_mac={681:('RANGE-SRV-OPENBSD01','192.168.60.30','BC:24:11:60:06:81'),682:('RANGE-SRV-FREEBSD01','192.168.60.31','BC:24:11:60:06:82')}[g['vmid']]
        nic=g.get('config',{}).get('net0','')
        if g['name']==expected_name and expected_mac in nic and 'bridge=vmbr0' in nic and 'tag=60' in nic and g.get('config',{}).get('ipconfig0')=='ip='+expected_ip+'/24,gw=192.168.60.1':
            ips=[(0,0,expected_ip)];address_source='configured static Lab address'
    if not ips:raise ValueError('Guest has no observed usable IPv4 address')
    address=sorted(ips)[0][2]
    windows=str(g.get('config',{}).get('ostype','')).startswith('win')
    username='Administrator' if windows else {103:'zs2',522:'zs2',523:'zs2',530:'debian',540:'operator',681:'zs2',682:'zs2'}.get(g['vmid'],'root')
    isolated='bridge=vmbr2' in str(g.get('config',{}).get('net0','')) and preferred=='net0'
    try:
        if isolated:raise OSError('Host-only guest')
        with socket.create_connection((address,22),timeout=2):available=True
    except OSError:available=False
    return {'address':address,'address_source':address_source,'username':username,'ssh_available':available,'isolated':isolated,'uri':f'ssh://{username}@{address}','command':f'ssh {username}@{address}'}

def launcher(vmid,platform):
    import plistlib
    g=next((g for g in inventory().get('guests',[]) if g['vmid']==vmid),None)
    if not g:raise ValueError('Guest unavailable')
    info=connection({'vmid':vmid,'name':g['name']})
    if info.get('isolated'):raise ValueError('Host-only sandbox guests require Forge Console or Phoenix command window')
    command=info['command']
    if platform=='windows':
        data='@echo off\r\nstart "Phoenix SSH" powershell.exe -NoLogo -NoExit -Command "'+command+'"\r\n'
        return data.encode(),f'Phoenix-SSH-{vmid}.cmd'
    if platform=='mac':
        profile={'CommandString':command,'RunCommandAsShell':True,'name':f'Phoenix {vmid}','type':'Window Settings'}
        return plistlib.dumps({'Window Settings':{f'Phoenix {vmid}':profile},'Default Window Settings':f'Phoenix {vmid}','Startup Window Settings':f'Phoenix {vmid}'}),f'Phoenix-SSH-{vmid}.terminal'
    if platform=='linux':
        data='[Desktop Entry]\nType=Application\nName=Phoenix SSH '+str(vmid)+'\nExec='+command+'\nTerminal=true\nIcon=utilities-terminal\n'
        return data.encode(),f'Phoenix-SSH-{vmid}.desktop'
    raise ValueError('Unsupported launcher platform')
