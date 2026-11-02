#!/usr/bin/python3
"""Actual native acceptance of an isolated, unconfigured provider; never runs live queries."""
import argparse,grp,hashlib,json,os,pathlib,subprocess,time
import install as kit

def main():
 p=argparse.ArgumentParser();p.add_argument('--exercise',action='store_true');p.add_argument('--not-before',type=float,default=0);a=p.parse_args();assert os.geteuid()==0 and not kit.CONFIG.exists();checks=[]
 def check(name,value):
  if not value:raise AssertionError(name)
  checks.append(name)
 for row in kit.payload():
  path=pathlib.Path(row['destination']);check('source-'+row['source'],path.is_file() and not path.is_symlink() and path.stat().st_uid==0 and hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'])
 check('deny-all-unconfigured-policy',kit.POLICY.read_text()==kit.DENY);check('root-only-config-directory',kit.CONFIG.parent.stat().st_uid==0 and kit.CONFIG.parent.stat().st_mode&0o777==0o700)
 check('root-owned-stable-consumer',kit.LEGACY.is_symlink() and kit.LEGACY.lstat().st_uid==0 and kit.LEGACY.resolve()==kit.STATE/'current.json');check('web-can-read',subprocess.run(['runuser','-u','phoenix-web','--','test','-r',str(kit.LEGACY)],capture_output=True).returncode==0);check('web-cannot-write',subprocess.run(['runuser','-u','phoenix-web','--','test','-w',str(kit.LEGACY)],capture_output=True).returncode!=0)
 if a.exercise:started=time.time();kit.run('systemctl','start',kit.UNIT.name)
 else:started=a.not_before
 value=json.loads((kit.STATE/'current.json').read_text());st=(kit.STATE/'current.json').stat();check('actual-unconfigured-attempt',value.get('available') is False and value.get('state')=='unconfigured' and value.get('observed_at') is None and value.get('attempted_at',0)>started and value.get('hosts')==[]);check('root-web-0640-derived-state',st.st_uid==0 and st.st_gid==grp.getgrnam('phoenix-web').gr_gid and st.st_mode&0o777==0o640)
 props=dict(x.split('=',1) for x in kit.run('systemctl','show',kit.UNIT.name,'-p','User','-p','Group','-p','Result','-p','ExecMainStatus','-p','CapabilityBoundingSet','-p','ReadWritePaths','-p','ProtectHome','-p','NoNewPrivileges').stdout.splitlines());check('native-role-and-write-boundary',props['User']=='root' and props['Group']=='phoenix-web' and props['ReadWritePaths']=='/var/lib/phoenix-delivery');check('native-sandbox-and-result',props['CapabilityBoundingSet']=='' and props['NoNewPrivileges']=='yes' and props['ProtectHome']=='read-only' and props['Result']=='success' and props['ExecMainStatus']=='0')
 check('timer-enabled-active',kit.run('systemctl','is-enabled',kit.TIMER.name).stdout.strip()=='enabled' and kit.run('systemctl','is-active',kit.TIMER.name).stdout.strip()=='active');future=kit.run('systemctl','show',kit.TIMER.name,'-p','NextElapseUSecMonotonic','--value').stdout.strip();check('native-future-deadline',future not in ['', '0','n/a','infinity'])
 print(json.dumps({'observed_at':time.time(),'passed':True,'checks':checks,'source_files':len(kit.payload()),'network_queries_or_source_markers':False,'configured':False,'available':False,'actual_attempted_at':value['attempted_at'],'not_before':started,'scope':'Actual native unconfigured provider and consumer acceptance. No production keys, positive delivery fixture, source query or authenticated upstream acceptance.'}))
if __name__=='__main__':main()
