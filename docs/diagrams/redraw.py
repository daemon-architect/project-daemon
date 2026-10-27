"""Reproduce the public SVG from reviewed, address-free topology labels. No network access."""
from pathlib import Path
from html import escape
r=Path(__file__).parent
out=r
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1940" viewBox="0 0 1800 1940" role="img" aria-labelledby="title desc">', '<title id="title">Project DAEMON: physical network, VLANs and communication paths</title>', '<desc id="desc">Dated evidence map. Physical links are distinct from VLAN membership and logical service dependencies. Link rates are not throughput benchmarks. No public addresses or secrets.</desc>', '<style>text{font-family:Arial,sans-serif;fill:#e5edf5}.muted{fill:#aabed0}.small{font-size:17px}.body{font-size:19px}.title{font-size:25px;font-weight:700}.section{font-size:21px;font-weight:700;fill:#8adbd5}</style>', '<rect width="1800" height="1940" fill="#0b1522"/>']
def text(x,y,t,cls='body',color=None):s.append(f'<text x="{x}" y="{y}" class="{cls}"'+(f' style="fill:{color}"' if color else '')+'>'+escape(t)+'</text>')
def line(points,color='#56bdf4',dash=False):s.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"'+(' stroke-dasharray="8 7"' if dash else '')+'/>')
def box(x,y,w,h,title,lines,color='#56bdf4'):
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#132536" stroke="{color}" stroke-width="1.5"/>');text(x+18,y+31,title,'title' if w>335 else 'section',color)
 for i,t in enumerate(lines):text(x+18,y+61+i*25,t,'small')
def section(y,n,t):text(35,y,n+'  /  '+t,'section')
text(35,45,'PROJECT DAEMON','section');text(35,86,'How the lab connects — and what crosses each boundary','title')
text(35,117,'Public evidence map • 26 October 2026 • physical topology + VLAN membership + service dependencies','small')
section(160,'01','EDGE AND ACCESS')
box(35,185,330,135,'Clients / Internet',['Wi-Fi: separate bridge','Operator: WG1 management','Home clients: WG0'], '#b7a4ff')
box(505,185,640,135,'CERBERUS · OPNsense',['igb0: WAN  •  igb1: 802.1Q trunk','Routing / firewall / DNS / DHCP / WireGuard','Provider egress: wg4  •  management: wg1'], '#56bdf4')
box(1285,185,480,135,'Proton provider VPN',['WireGuard outbound tunnel','Ordinary Internet: fallback policy','Acquisition: held on tunnel failure'], '#b7a4ff')
line('365,250 505,250','#b7a4ff',True);text(379,238,'Access','small')
line('1145,250 1285,250','#b7a4ff',True);text(1166,238,'wg4','small')
line('825,320 825,385');text(844,345,'Tagged VLANs 10 / 20 / 30 / 40 / 50 / 60 / 70 / 80','small');text(844,371,'igb1 ↔ ether1 • physical port mapping from project records','small')
box(35,385,1730,100,'RELAYX · MikroTik CRS354',['VLAN-BRIDGE: production switching  |  WIFI-BRIDGE: ether2 / ether3  |  TAP-BRIDGE: ether46 input  |  mirror: SFP+1 → Forge capture'])
# Physical uplinks; each has its own lane and endpoint identity.
xs=[35,475,915,1355];centers=[240,680,1120,1560]
for c in centers:line(f'{c},485 {c},555')
for x in xs:s.append(f'<rect x="{x+5}" y="493" width="400" height="53" fill="#0b1522"/>')
for x,t in zip(xs,['SFP+4 · 10 Gb · tagged','ether41/42 · 2 × 1 Gb LACP','SFP+3 · 10 Gb · tagged','ether35/36/39/40 · LACP']):text(x+10,518,t,'small')
for x,t in zip(xs,['VLANs 10–80 in switch table','VLAN 80 tagged','VLAN 80 storage attachment','4 × 1 Gb · VLAN 80 tagged']):text(x+10,543,t,'small')
box(35,555,410,155,'FORGE-01 · Dell R630',['Proxmox VE / guest compute','nic5 → vmbr0 → vmbr0.80','nic1 → vmbr1: capture only','vmbr2: virtual Sandbox segment'])
box(475,555,410,155,'FORGE-02 · Dell R430',['Proxmox VE / second compute node','eno1 + eno2 → bond0 → vmbr0','vmbr0.80: management','Two active 1 Gb members observed'])
box(915,555,410,155,'ARRAKIS · Dell R730xd',['TrueNAS / shared storage','eno1 → vlan80','NFS: VM / ISO / backup roles','SMB: selected media shares'],'#7cdba2')
box(1355,555,410,155,'CALADAN · TrueNAS',['eno1/2/3/4 → bond0 → VLAN 80','802.3ad aggregation / link resilience','Recovery, baselines and data shares','LACP ≠ 4 Gb per single transfer'],'#7cdba2')
text(35,740,'Solid blue = physical transport. LACP rates are aggregate capacity; speeds do not establish application throughput. NAS endpoint evidence: 24 Oct.','small')
section(785,'02','LOGICAL NETWORKS — MEMBERSHIP IS NOT AN ALLOW-ALL RULE')
box(35,810,335,220,'VLAN 80 · Management',['CTRL / Phoenix • MON • LOG','Issuing CA • ops • Git','Argus management • Wazuh','Forge hosts • NAS services','Range controller attachment','Enterprise is a role, not a VLAN'])
box(385,810,335,220,'VLAN 20 · Services',['PLEX-01: playback / indexing','MEDIA-OPS-01:','Seerr • Radarr • Sonarr','Prowlarr • request workflows','Cross-zone calls: routed','Local same-VLAN: switched'])
box(735,810,335,220,'VLAN 70 · DMZ',['MEDIA-DOWNLOAD-01','SABnzbd / acquisition','RANGE-DMZ-WEB01','Scoped service access','Separate acquisition egress','VM attachment ≠ running state'],'#ffc783')
box(1085,810,335,220,'VLAN 60 · Range',['AD DCs • Windows workstations','App / DB / file / Linux systems','Scanner • sensor • BSD guests','Kali exercise interface','On-demand exercise workloads','Lab Wazuh is a separate role'],'#ffc783')
box(1435,810,330,220,'VLAN 160 · Sandbox',['Forge virtual bridge vmbr2','Juice Shop • Metasploitable','Linux targets • red-team guest','Lab Wazuh • Kali interface','No VLAN 160 in RelayX table','Dual-homing needs separate review'],'#ffc783')
text(35,1060,'Also configured: VLANs 10 / 30 / 40 / 50 (roles not revalidated here); VLAN 88 on ether48. Unused ports and templates are not active services.','small')
section(1105,'03','COMMUNICATION IDENTITY — LOGICAL FLOWS, NOT EXTRA CABLES')
rows=[
('Storage','Forge hosts ↔ Arrakis / Caladan','NFS or SMB/CIFS over VLAN 80; same subnet paths switch locally, without a router hop.','#7cdba2'),
('Operator','Client → WireGuard / permitted HTTPS → Phoenix','Phoenix collects evidence and queues guarded operations; SSH/API workers act on named targets.','#b7a4ff'),
('Media control','Seerr → Radarr / Sonarr ↔ Prowlarr → SABnzbd','Application APIs; VLAN 20 ↔ VLAN 70 crosses the routed policy boundary.','#ffc783'),
('Media data','Download staging → inspection → import → Plex','Host filesystem / virtiofs and NAS mounts are distinct from application API calls.','#ffc783'),
('Logs','Appliances / hosts → LOG → Security Onion','Authenticated syslog/TLS where enrolled; appliance logs do not imply Fleet agent enrollment.','#ff9db4'),
('Endpoint','Enterprise agents → Wazuh / Elastic Fleet','Host events and inventory; separate from passive network capture and its coverage limits.','#ff9db4'),
('Capture','TAP / mirror → RelayX SFP+1 → Forge vmbr1 → Argus','Packet observation path; does not route production traffic or guarantee every packet is captured.','#ff9db4'),
('Metrics / trust','MON / collectors → Phoenix; services ↔ issuing CA','Metrics/API observation and certificate renewal; trust is scoped, not blanket network encryption.','#8adbd5')]
for i,(a,b,c,col) in enumerate(rows):
 y=1130+i*56;s.append(f'<rect x="35" y="{y}" width="1730" height="51" rx="6" fill="'+('#132536' if i%2==0 else '#102030')+'"/>');text(48,y+22,a,'small',col);text(220,y+22,b,'body');text(220,y+44,c,'small')
section(1610,'04','EVIDENCE AND LIMITS')
text(35,1640,'Live switch / hypervisor / router metadata checked 26 Oct. NAS mapping and storage routes retain their 24 Oct evidence dates.','small')
text(35,1668,'No new failover, firewall acceptance or throughput test. Shared VLAN 80 storage and dual-homed Kali remain explicit boundaries to assess.','small')
text(35,1696,'Addresses and secrets omitted. Companion guide provides sources, protocol distinctions, unresolved questions and reproducible SVG source.','small')
section(1740,'05','FAILURE DOMAINS AND PUBLICATION STATUS')
box(35,1765,850,140,'Shared dependencies remain',[
 'One Cerberus and one RelayX: routing / switching failure domains.',
 'LACP protects member links, not loss of the switch. No UPS recorded.',
 'NAS recovery copies remain in the same site; off-site recovery is not accepted.'
], '#ffc783')
box(915,1765,850,140,'Reviewed snapshot — not live status',[
 'AI-assisted diagram code; labels checked against collected system evidence.',
 'Regeneration is scripted; discovery and publication are not scheduled here.',
 'Service, security and recovery acceptance must be checked separately.'
], '#8adbd5')
s.append('</svg>');(out/'daemon-network-architecture.svg').write_text('\n'.join(s)+'\n')
