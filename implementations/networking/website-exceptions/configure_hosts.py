#!/usr/local/bin/python3
"""Append approved hosts to an existing scoped HTTPS policy; no firewall reload."""
import argparse,ast,fcntl,hashlib,ipaddress,json,os,pathlib,re,shutil,stat,subprocess,tempfile,time,xml.etree.ElementTree as E
import dns.resolver
WORKER=pathlib.Path('/usr/local/sbin/daemon-website-exceptions-refresh')
ROOT=pathlib.Path('/var/db/daemon-wifi-website-exceptions')
TABLE='WIFI_WEBSITE_EXCEPTIONS'

def host(value):
 if not isinstance(value,str) or len(value)>253 or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+',value):raise ValueError('One exact approved DNS hostname required')
 try:ipaddress.ip_address(value)
 except ValueError:return value.lower()
 raise ValueError('An IP is not a hostname')

def add_hosts(source, additions):
 tree=ast.parse(source);node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HOSTS' for t in n.targets));old=ast.literal_eval(node.value);assert isinstance(old,tuple) and old;values=tuple(dict.fromkeys([*(host(n) for n in old),*(host(n) for n in additions)]));assert len(values)<=32;lines=source.splitlines(keepends=True);start=sum(len(s) for s in lines[:node.value.lineno-1])+node.value.col_offset;end=sum(len(s) for s in lines[:node.value.end_lineno-1])+node.value.end_col_offset;new=source[:start]+repr(values)+source[end:];compile(new,str(WORKER),'exec');return new,len(values)

def acquire(lock):
 deadline=time.monotonic()+100
 while True:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);return
  except BlockingIOError:
   if time.monotonic()>=deadline:raise TimeoutError('Existing website refresh did not finish')
   time.sleep(.2)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--hosts-file',type=pathlib.Path,required=True);parser.add_argument('--expected-current-sha256',required=True);args=parser.parse_args();assert os.geteuid()==0;meta=args.hosts_file.lstat();assert stat.S_ISREG(meta.st_mode) and meta.st_uid==0 and not meta.st_mode&0o077 and meta.st_size<16384;additions=json.loads(args.hosts_file.read_text());assert isinstance(additions,list) and 0<len(additions)<=16;additions=[host(x) for x in additions];meta=WORKER.lstat();assert stat.S_ISREG(meta.st_mode) and meta.st_uid==0 and not meta.st_mode&0o022;old=WORKER.read_text();assert hashlib.sha256(old.encode()).hexdigest()==args.expected_current_sha256;source,count=add_hosts(old,additions);configuration=pathlib.Path('/conf/config.xml');before_config=hashlib.sha256(configuration.read_bytes()).hexdigest();xml=E.parse(configuration).getroot();rule=next(r for r in xml.findall('OPNsense/Firewall/Filter/rules/rule') if r.findtext('destination_net')==TABLE);expected={'enabled':'1','interface':'opt1','source_net':'opt1','ipprotocol':'inet','destination_port':'443','protocol':'TCP/UDP','gateway':'1_ISP','sequence':'648'};assert all(rule.findtext(k)==v for k,v in expected.items());before_rules=subprocess.check_output(['/sbin/pfctl','-sr'],text=True,stderr=subprocess.PIPE);selected=[s for s in before_rules.splitlines() if rule.get('uuid') in s or rule.findtext('description') in s];assert selected and all('route-to' in s for s in selected);resolver=dns.resolver.Resolver();resolver.lifetime=3;answers=set()
 for name in additions:
  values={str(x) for x in resolver.resolve(name,'A')};assert values and all(ipaddress.ip_address(v).is_global for v in values);answers.update(values)
 checkpoint=pathlib.Path('/conf/daemon-checkpoints')/('website-host-addition-'+str(time.time_ns()));checkpoint.mkdir(mode=0o700);shutil.copy2(WORKER,checkpoint/'worker.py')
 for name in ['cache.json','addresses','status.json']:
  if (ROOT/name).exists():shutil.copy2(ROOT/name,checkpoint/name)
 with (ROOT/'lock').open('a') as lock:
  acquire(lock);assert hashlib.sha256(WORKER.read_bytes()).hexdigest()==args.expected_current_sha256;fd,temp=tempfile.mkstemp(prefix='.approved-hosts-',dir=WORKER.parent)
  with os.fdopen(fd,'w') as stream:stream.write(source);stream.flush();os.fsync(stream.fileno())
  os.chmod(temp,meta.st_mode&0o777);os.chown(temp,meta.st_uid,meta.st_gid);os.replace(temp,WORKER)
 try:
  result=subprocess.run([str(WORKER)],capture_output=True,text=True,check=True,timeout=90);status=json.loads(result.stdout);assert status['fresh_dns'] and not status['dns_errors'];entries={x.strip() for x in subprocess.check_output(['/sbin/pfctl','-t',TABLE,'-T','show'],text=True,stderr=subprocess.PIPE).splitlines() if x.strip()};assert answers<=entries;assert hashlib.sha256(configuration.read_bytes()).hexdigest()==before_config and subprocess.check_output(['/sbin/pfctl','-sr'],text=True,stderr=subprocess.PIPE)==before_rules
 except Exception:
  with (ROOT/'lock').open('a') as lock:
   acquire(lock);assert hashlib.sha256(WORKER.read_bytes()).hexdigest()==hashlib.sha256(source.encode()).hexdigest(),'Concurrent source change; manual rollback required';shutil.copy2(checkpoint/'worker.py',WORKER)
   for name in ['cache.json','addresses','status.json']:
    if (checkpoint/name).exists():shutil.copy2(checkpoint/name,ROOT/name)
   if (checkpoint/'addresses').exists():shutil.copyfile(checkpoint/'addresses',pathlib.Path('/var/db/aliastables')/(TABLE+'.txt'));subprocess.run(['/sbin/pfctl','-t',TABLE,'-T','replace','-f',str(checkpoint/'addresses')],check=True,capture_output=True)
  raise
 print(json.dumps({'updated':True,'approved_host_count':count,'current_answers_covered':True,'configuration_and_active_rules_unchanged':True,'native_refresh_observed_at':status['observed_at'],'checkpoint':checkpoint.name,'client_login_tested':False}))
if __name__=='__main__':main()
