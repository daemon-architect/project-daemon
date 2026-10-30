#!/usr/bin/env python3
"""Checkpointed overlay for an already provisioned Enterprise automation host.

Defaults to a plan. Does not start units, issue permits, restart applications,
remove old recovery writers or release maintenance holds.
"""
import argparse,ast,hashlib,json,os,pathlib,re,shutil,socket,stat,tempfile,time
BASE=pathlib.Path(__file__).resolve().parent
LIB='/usr/local/lib/daemon/'
COMMON={'ctrl':['automation_outcomes.py','monitoring_contracts.py','watchdog_supervision.py','update_hold_policy.py'],
        'mon':['grafana_renewal_health.py'],'forge':['hypervisor_health_policy.py']}
WORKERS={'ctrl':{'update_control.py':'/usr/local/sbin/daemon-internet-update-control','autonomy_observer.py':'/usr/local/sbin/daemon-autonomy-observer','coverage_freshness.py':'/usr/local/sbin/daemon-coverage-freshness','monitoring_metrics.py':'/opt/daemon/scripts/monitoring_metrics.py','maintain_templates.py':'/opt/daemon/phoenix-tools/maintain_templates.py','template_scope.py':LIB+'template_scope.py','phoenix-watchdog.sh':'/usr/local/bin/phoenix-watchdog.sh','core_reboot_evidence.py':'/usr/local/libexec/daemon_core_reboot_evidence.py','core_activation_probe.py':'/usr/local/libexec/core_activation_probe.py'},
'mon':{'grafana_cert_renew.py':'/usr/local/sbin/daemon-grafana-cert-renew'},'forge':{'hypervisor_update.py':'/usr/local/sbin/daemon-hypervisor-update'}}
DROPS={'ctrl':{'readiness-calendar.conf':'daemon-internet-update-control.timer.d/95-readiness-calendar.conf','guardian-supervision.conf':'phoenix-watchdog.service.d/80-guardian-supervision.conf','network-observer-deadline.conf':'phoenix-cerberus-observer.service.d/80-observation-deadline.conf','service-directory-calendar.conf':'daemon-service-directory.timer.d/95-freshness-schedule.conf'},'mon':{'grafana-readiness.conf':'daemon-grafana-cert-renew.service.d/80-readiness-deadline.conf'},'forge':{}}
REQUIRED={'ctrl':['/etc/daemon/internet-update-policy.json','/etc/daemon/autonomy-targets.json','/usr/local/lib/daemon/automation_probe.py','/usr/local/libexec/daemon_reboot_status.py','/usr/local/libexec/daemon_library_observer.py','/usr/local/sbin/daemon-service-directory','/opt/daemon/scripts/daemon-control-exporter.py'],
'mon':['/etc/grafana/daemon-pki/tls.crt','/etc/grafana/daemon-pki/tls.key','/etc/grafana/daemon-pki/root-ca.crt'],
'forge':['/etc/daemon/hypervisor-updates.json','/usr/local/lib/daemon/hypervisor-observe.py']}
def hostname(value):
 if not value or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?',value):raise ValueError('Supply verified certificate DNS names')
 return value

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--role',choices=COMMON,required=True);a.add_argument('--apply',action='store_true');a.add_argument('--ca-dns');a.add_argument('--grafana-dns');v=a.parse_args()
 for row in json.loads((BASE/'source-index.json').read_text()):
  p=BASE/row['file'];assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'Source manifest mismatch'
 assert all(pathlib.Path(p).is_file() for p in REQUIRED[v.role]),'Missing base implementation; follow the runbook'
 if v.role=='forge':
  cfg=json.loads(pathlib.Path(REQUIRED['forge'][0]).read_text());assert cfg['hostname']==socket.gethostname();assert isinstance(cfg.get('expected_nodes'),list) and socket.gethostname() in cfg['expected_nodes'],'Configure expected native membership first'
 mapping={**{n:LIB+n for n in COMMON[v.role]},**WORKERS[v.role]};changes=[]
 for source,dest in mapping.items():
  p=pathlib.Path(dest);assert not p.is_symlink(),'Refuse symlink destination'
  data=(BASE/'source'/source).read_text()
  if source=='grafana_cert_renew.py':
   data=data.replace('<ISSUING_CA_DNS>',hostname(v.ca_dns)).replace('<GRAFANA_CERTIFICATE_DNS>',hostname(v.grafana_dns))
  if source.endswith('.py'):ast.parse(data)
  # Workers are executable when invoked directly; import-only modules are 0644.
  mode=stat.S_IMODE(p.stat().st_mode) if p.exists() else (0o755 if dest.startswith('/usr/local/sbin/') or source.endswith('.sh') else 0o644)
  changes.append((p,data.encode(),mode))
 for source,dest in DROPS[v.role].items():changes.append((pathlib.Path('/etc/systemd/system')/dest,(BASE/'units'/source).read_bytes(),0o644))
 changes=[x for x in changes if not x[0].exists() or x[0].read_bytes()!=x[1]]
 print(json.dumps({'role':v.role,'apply':v.apply,'files_to_change':len(changes),'service_actions':False,'maintenance_holds_changed':False}))
 if not v.apply or not changes:return
 assert os.geteuid()==0,'Root required for apply'
 cp=pathlib.Path('/var/backups/daemon')/('collector-autonomy-'+str(time.time_ns()));cp.mkdir(parents=True,mode=0o700)
 manifest=[]
 for p,data,mode in changes:
  assert not p.is_symlink(),'Refuse symlink destination'
  if p.exists():
   assert p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'Unsafe destination ownership/mode'
   backup=cp/'files'/str(p).lstrip('/');backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,backup)
  manifest.append({'path':str(p),'existed':p.exists(),'sha256_after':hashlib.sha256(data).hexdigest(),'mode_after':oct(mode)})
 (cp/'manifest.json').write_text(json.dumps(manifest,indent=2))
 try:
  for p,data,mode in changes:
   p.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.NamedTemporaryFile(dir=p.parent,prefix='.'+p.name,delete=False) as f:
    f.write(data);tmp=pathlib.Path(f.name)
   tmp.chmod(mode);os.chown(tmp,0,0);os.replace(tmp,p)
 except Exception:
  raise RuntimeError('Overlay incomplete; use the protected checkpoint before starting any units') from None
 print(json.dumps({'checkpoint':str(cp),'next':'Review diff, daemon-reload, validate native units and use the ordered runbook; no service was started'}))
if __name__=='__main__':main()
