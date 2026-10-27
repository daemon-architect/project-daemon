"""Render the public network overview. Labels follow the dated evidence in the guide."""
from pathlib import Path
from html import escape
r=Path(__file__).parent
out=r
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1120" viewBox="0 0 1800 1120" role="img" aria-labelledby="title desc">','<title id="title">Project DAEMON — Network &amp; Infrastructure</title>','<desc id="desc">Network overview with physical uplinks, VLANs, service placement and storage. Detailed connections and verification dates are in the companion guide.</desc>','<style>text{font-family:Arial,sans-serif;fill:#dfe8f0}.name{font-size:25px;font-weight:700}.body{font-size:19px}.small{font-size:17px;fill:#a7bacb}.section{font-size:19px;letter-spacing:2px;fill:#91a9bd}</style>','<rect width="1800" height="1120" fill="#0a1420"/>']
def t(x,y,a,c='body',fill=None):s.append(f'<text x="{x}" y="{y}" class="{c}"'+(f' style="fill:{fill}"' if fill else '')+'>'+escape(a)+'</text>')
def path(points,color='#60bcec',dash=False):s.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"'+(' stroke-dasharray="7 6"' if dash else '')+'/>')
def box(x,y,w,h,name,lines,color='#60bcec'):
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#112232" stroke="#294154"/>');s.append(f'<rect x="{x}" y="{y+14}" width="4" height="{h-28}" rx="2" fill="{color}"/>');t(x+20,y+34,name,'name',color)
 for i,a in enumerate(lines):t(x+20,y+65+i*26,a,'body')
t(40,53,'PROJECT DAEMON','name');t(40,90,'Network & Infrastructure','body');t(1350,53,'October 2026','small');t(1350,80,'Ports and evidence in the detail view','small')
# Network edge: distinct physical WAN and logical VPN access.
box(40,135,290,120,'Internet',['ISP connection','WAN → Cerberus igb0'])
box(490,135,620,120,'CERBERUS',['OPNsense · firewall, routing, DNS and DHCP','WireGuard: management access and Proton egress'])
box(1270,135,490,120,'Remote access / Proton',['WG1: management  ·  WG0: home clients','WG4: Proton outbound VPN'],'#b5a0ef')
path('330,195 490,195');t(380,181,'WAN','small');path('1110,195 1270,195','#b5a0ef',True);t(1140,181,'WireGuard','small')
path('800,255 800,310');t(820,282,'igb1 ↔ ether1 · tagged VLAN trunk','small')
box(40,310,1720,95,'RELAYX',['MikroTik CRS354  ·  VLAN switching  ·  separate Wi-Fi bridge  ·  TAP / mirror feed to Argus'])
# Label lanes do not cross text. Rate labels follow each physical link.
xs=[40,480,920,1360];centers=[240,680,1120,1560]
for c in centers:path(f'{c},405 {c},420');path(f'{c},476 {c},495')
for x,a,b in zip(xs,['10 Gb · SFP+4','2 × 1 Gb · ether41/42','10 Gb · SFP+3','4 × 1 Gb · ether35/36/39/40'],['VLAN trunk','LACP · VLAN 80','VLAN 80 storage','LACP · VLAN 80']):t(x+8,441,a);t(x+8,466,b,'small')
box(40,495,400,150,'FORGE-01',['Dell R630 · Proxmox VE','Phoenix, security and media guests','Range and Sandbox guests'])
box(480,495,400,150,'FORGE-02',['Dell R430 · Proxmox VE','Second compute host','Two active Ethernet members'])
box(920,495,400,150,'ARRAKIS',['Dell R730xd · TrueNAS','VM storage, media and backups','NFS / SMB'],'#8ad1a9')
box(1360,495,400,150,'CALADAN',['TrueNAS','Data, recovery and lab baselines','SMB / storage shares'],'#8ad1a9')
t(40,686,'NETWORKS','section');t(920,686,'Host and NAS storage traffic shares VLAN 80. LACP capacity is per bundle.','small')
# Group services by network; do not imply that every service is on both hosts.
for x,title,color,lines in [
(40,'Management · 80','#60bcec',['Phoenix · MON · LOG','Argus · Wazuh · CA','Forge hosts · NAS · Git']),
(390,'Services · 20','#60bcec',['Plex','Seerr · Radarr · Sonarr','Prowlarr']),
(740,'DMZ · 70','#edbb7d',['Download services','SABnzbd','Range web server']),
(1090,'Range · 60','#edbb7d',['Windows / AD · Linux','App · database · file servers','Scanners · sensors · BSD']),
(1440,'Sandbox · 160','#edbb7d',['Juice Shop · Metasploitable','Kali · Linux · lab Wazuh','Forge virtual bridge'])]:
 s.append(f'<rect x="{x}" y="708" width="320" height="158" rx="8" fill="#0f1e2b"/>');t(x+15,740,title,'body',color)
 for i,a in enumerate(lines):t(x+15,775+26*i,a,'small')
t(40,907,'SERVICES','section')
t(40,941,'Requests → automation → downloads → checks → library → Plex','body','#edbb7d')
t(40,972,'Seerr          Radarr / Sonarr       SABnzbd          Import and indexing','small')
t(1010,941,'Hosts / appliances → LOG → Argus','body','#e6a3b4')
t(1010,972,'TAP → Argus  ·  agents → Wazuh / Fleet  ·  metrics → Phoenix','small')
path('40,1000 1760,1000','#294154')
t(40,1034,'Physical links: solid blue   ·   VPN access: dashed purple   ·   Network headings show VLAN IDs','small')
t(40,1064,'Switch / host / router checks: 26 Oct. NAS connections: 24 Oct. Configuration snapshot; not live status.','small')
t(40,1093,'Single router and switch; no UPS recorded. Same-site backups. Kali has Range and Sandbox interfaces.','small')
s.append('</svg>');(out/'daemon-network-architecture.svg').write_text('\n'.join(s)+'\n')
