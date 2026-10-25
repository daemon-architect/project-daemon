import sys,json,pathlib
sys.path.insert(0,'r430-proxmox');from integrate import host,node
notes={
'forge-01':'''## DAEMON cluster — current integration (2026-10-25)

**Management:** https://forge-01.daemon.home.arpa:8006/ — either Forge endpoint manages both cluster members. Enterprise CA HTTPS identity; trust the DAEMON root CA on administrative clients.

**Cluster:** DAEMON; Forge-01 and Forge-02; independent QUORUM-01 witness on Arrakis. Three votes, quorum two. Automatic guest HA is not enabled. Arrakis storage remains a separate availability dependency.

**Security and upkeep:** Wazuh, Elastic Agent, TLS logging and collection recovery active. Signed Debian/Proxmox no-subscription metadata refreshed; no pending package upgrades. Kernel 7.0.14-25 installed; 7.0.14-22 still running pending a planned guest-aware reboot. Password SSH disabled. Subscription login popup customization preserves the subscription API and stops applying if upstream code changes.

**Historical cleanup:** prior controller-replacement sync failure superseded by accepted production cutover, recovery verification and candidate retirement. Failure reset; evidence retained; obsolete copy not rerun.

**Remaining gates:** witness security enrollment/independent backup; guarded Proxmox updates; guest placement/VLAN/shared writable-storage acceptance; isolated failure and restore tests. Cluster membership is not proof of automatic VM failover.
''',
'forge-02':'''## DAEMON cluster — current integration (2026-10-25)

**Management:** https://forge-02.daemon.home.arpa:8006/ — either Forge endpoint manages both cluster members. Enterprise CA HTTPS identity with daily renewal timer.

**Cluster:** DAEMON; Forge-01 and Forge-02; independent QUORUM-01 witness on Arrakis. Three votes, quorum two. No guests placed here yet; automatic guest HA disabled.

**Network/storage:** management on bonded 1 Gb interfaces; failed 10 Gb adapter remains disabled. PERC RAID5 verified Optimal; battery-protected controller WriteBack retained, disk caches disabled. Local LVM is node-local. Arrakis ISO-FORGE02 and BACKUP-RECOVERY are read-only. Writable VM storage not attached pending coordinated placement acceptance.

**Security and upkeep:** Wazuh, Elastic Agent, TLS logging, certificate renewal and collection recovery active. Daily encrypted configuration backup with five-copy retention and integrity verification; not a full host-restore test. Signed no-subscription repository current; kernel 7.0.14-25 active. Password SSH and X11 forwarding disabled. Subscription login popup customization retains accurate subscription status.

**Remaining gates:** witness security enrollment/independent backup; guarded Proxmox updates; guest VLAN/placement and shared writable-storage acceptance; per-guest backup policies when guests are added. Cluster membership is not automatic VM failover.
'''}
code=r'''import pathlib,json,sys,subprocess,time,os
v=json.load(sys.stdin);name=v['name'];path='/nodes/'+name+'/config';d=json.loads(subprocess.check_output(['pvesh','get',path,'--output-format','json'],text=True));old=d.get('description','');p=pathlib.Path('/root/daemon-integration-checkpoints')/str(time.time_ns());p.mkdir(parents=True,mode=0o700);(p/'node-config.json').write_text(json.dumps(d));(p/'node-config.json').chmod(0o600)
a='<!-- DAEMON CLUSTER CURRENT BEGIN -->';b='<!-- DAEMON CLUSTER CURRENT END -->'
if a in old:assert b in old;old=old[:old.index(a)]+old[old.index(b)+len(b):]
new=old.rstrip()+'\n\n'+a+'\n'+v['notes']+'\n'+b+'\n';args=['pvesh','set',path,'--description',new]
if d.get('digest'):args+=['--digest',d['digest']]
subprocess.run(args,check=True,capture_output=True);after=json.loads(subprocess.check_output(['pvesh','get',path,'--output-format','json'],text=True));assert after['description']==new
print(json.dumps({'node':name,'notes_updated':True,'existing_notes_preserved':True}))'''
results=[]
for name,fn in [('forge-01',lambda c,d:host('forge',c,d)),('forge-02',node)]:results.append(fn(code,{'name':name,'notes':notes[name]}))
pathlib.Path('r430-proxmox/notes-verification.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
