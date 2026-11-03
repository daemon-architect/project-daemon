"""Read-only current configuration evidence; never approves historical changes."""
import datetime,hashlib,json,math,os,pathlib,re,stat,subprocess,time
class Review(ValueError):pass

def run(args,timeout=20):return subprocess.run(args,capture_output=True,text=True,timeout=timeout,env={**os.environ,'LC_ALL':'C'})
def safe_file(path,limit=262144):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or st.st_size>limit:raise Review('unsafe_configuration_file')
  raw=f.read(limit+1);after=os.fstat(f.fileno())
 identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 if len(raw)>limit or identity(st)!=identity(after) or identity(after)!=identity(path.lstat()):raise Review('configuration_changed')
 return raw

def unit_names(rows,inspect=os.lstat):
 names=set();files=[]
 if not isinstance(rows,list) or len(rows)>20000:raise Review('unit_inventory_invalid')
 for row in rows:
  name=row.get('path','')
  if not isinstance(name,str) or not name.startswith('/etc/systemd/system/'):continue
  parts=name.removeprefix('/etc/systemd/system/').split('/')
  if any(p in ['', '.', '..'] for p in parts):raise Review('unit_path_invalid')
  if len(parts)==1 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@:-]*\.(?:service|timer)',parts[0]):unit=parts[0]
  elif len(parts)==2 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@:-]*\.(?:service|timer)\.d',parts[0]) and parts[1].endswith('.conf'):unit=parts[0][:-2]
  else:continue
  try:s=inspect(name)
  except FileNotFoundError:continue # Historical removals are not installed units.
  if not stat.S_ISREG(s.st_mode):raise Review('unit_type_invalid')
  if s.st_uid!=0 or s.st_mode&0o022:raise Review('unsafe_unit_permissions')
  files.append(name);names.add(unit)
 if not names or len(names)>200:raise Review('unit_inventory_unavailable')
 return sorted(names),sorted(set(files))

def local_unit_rows(root=pathlib.Path('/etc/systemd/system')):
 rows=[]
 for p in root.iterdir():
  st=p.lstat()
  if stat.S_ISREG(st.st_mode) and p.suffix in ['.service','.timer']:rows.append({'path':str(p)})
  elif stat.S_ISDIR(st.st_mode) and p.name.endswith(('.service.d','.timer.d')):
   for child in p.glob('*.conf'):
    if stat.S_ISREG(child.lstat().st_mode):rows.append({'path':str(child)})
 if len(rows)>2000:raise Review('local_unit_inventory_excess')
 return rows

def check_units(rows,runner=run):
 current=rows+local_unit_rows();names,files=unit_names(current);reloads=0;before={p:hashlib.sha256(safe_file(pathlib.Path(p))).hexdigest() for p in files}
 for unit in names:
  q=runner(['systemctl','show',unit,'-p','LoadState','-p','NeedDaemonReload'],timeout=5);props=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x)
  if q.returncode or props.get('LoadState')!='loaded' or props.get('NeedDaemonReload') not in ['yes','no']:raise Review('unit_load_unavailable')
  reloads+=props['NeedDaemonReload']=='yes'
 if reloads:raise Review('manager_definition_stale')
 q=runner(['systemd-analyze','verify','--man=no',*names],timeout=30)
 if q.returncode or q.stdout.strip() or q.stderr.strip():raise Review('unit_definition_review')
 # Re-inspect permissions after verification; a concurrent source change needs a new check.
 if unit_names(rows+local_unit_rows())!=(names,files) or any(hashlib.sha256(safe_file(pathlib.Path(p))).hexdigest()!=h for p,h in before.items()):raise Review('unit_inventory_changed')
 return {'state':'passed','observed_at':time.time(),'unit_definitions':len(names),'local_fragments':len(files),'manager_reload_required':False}

def parse_freshclam(text):
 values={}
 for line in text.splitlines():
  line=line.strip()
  if not line or line.startswith('#'):continue
  fields=line.split()
  if len(fields)!=2 or fields[0] not in ['DatabaseMirror','Checks'] or fields[0] in values:raise Review('unreviewed_antivirus_configuration')
  values[fields[0]]=fields[1]
 if set(values)!= {'DatabaseMirror','Checks'} or values['DatabaseMirror']!='database.clamav.net' or not re.fullmatch('[0-9]{1,2}',values['Checks']) or not 1<=int(values['Checks'])<=24:raise Review('antivirus_configuration_invalid')
 return int(values['Checks'])

def check_antivirus(runner=run):
 checks=parse_freshclam(safe_file(pathlib.Path('/etc/freshclam.conf')).decode('utf-8','strict'));q=runner(['systemctl','show','clamav-freshclam.service','-p','LoadState','-p','ActiveState','-p','UnitFileState'],timeout=10);props=dict(x.split('=',1) for x in q.stdout.splitlines() if '=' in x)
 if q.returncode or props.get('LoadState')!='loaded' or props.get('ActiveState')!='active' or props.get('UnitFileState')!='enabled':raise Review('antivirus_update_owner_unavailable')
 q=runner(['clamscan','--version'],timeout=10)
 try:age=(datetime.datetime.now()-datetime.datetime.strptime(q.stdout.strip().split('/')[2],'%a %b %d %H:%M:%S %Y')).total_seconds()
 except (IndexError,ValueError):raise Review('antivirus_definition_age_unknown') from None
 if q.returncode or not 0<=age<=48*3600:raise Review('antivirus_definitions_stale_or_future')
 return {'state':'passed','observed_at':time.time(),'checks_per_day':checks,'signature_age_seconds':round(age),'update_daemon_active_enabled':True,'official_mirror':True}

def account_permissions(inspect=os.lstat,attributes=lambda p:os.listxattr(p,follow_symlinks=False)):
 checked=0
 for name in ['passwd','group','shadow','gshadow','subuid','subgid']:
  p='/etc/'+name
  try:s=inspect(p)
  except FileNotFoundError:
   if name in ['subuid','subgid']:continue
   raise Review('account_metadata_missing') from None
  secret=name in ['shadow','gshadow']
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_gid!=0 or s.st_nlink!=1 or s.st_mode&0o022 or secret and s.st_mode&0o077 or 'system.posix_acl_access' in attributes(p):raise Review('account_file_permissions_review')
  checked+=1
 return {'state':'passed','observed_at':time.time(),'protected_account_files':checked,'credential_values_read':False}

def parse_grub(text,exists,inspect):
 env={}
 for line in text.splitlines():
  if not line:continue
  key,sep,value=line.partition('=')
  if not sep or key in env or key not in ['saved_entry','boot_success','boot_indeterminate','menu_auto_hide','boot_counter','kernelopts']:raise Review('boot_environment_schema_changed')
  env[key]=value
 entry=env.get('saved_entry','')
 if not re.fullmatch('[A-Za-z0-9_.-]{1,200}',entry) or env.get('boot_success') not in ['0','1'] or len(env.get('boot_indeterminate',''))>16:raise Review('boot_environment_incomplete')
 p=pathlib.Path('/boot/loader/entries')/(entry+'.conf')
 if not exists(p):raise Review('saved_boot_entry_missing')
 s=inspect(p)
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise Review('saved_boot_entry_unsafe')
 return {'boot_success_marker':int(env['boot_success']),'boot_indeterminate_present':'boot_indeterminate' in env,'saved_entry_present':True}

def check_boot(runner=run):
 q=runner(['grub2-editenv','list'],timeout=10)
 if q.returncode or len(q.stdout)>16384:raise Review('boot_environment_unreadable')
 result=parse_grub(q.stdout,lambda p:p.exists(),lambda p:p.lstat())
 return {'state':'passed','observed_at':time.time(),**result,'boot_configuration_changed':False}

def collect(rows):
 out={'schema_version':1,'observed_at':time.time(),'historical_changes_approved':False,'baseline_accepted':False}
 for name,fn in [('units',lambda:check_units(rows)),('antivirus',check_antivirus),('account_permissions',account_permissions),('boot_metadata',check_boot)]:
  try:out[name]=fn()
  except Exception as e:out[name]={'state':'review_required','reason':str(e) if isinstance(e,Review) else 'native_check_unavailable','observed_at':time.time()}
 out['state']='passed' if all(out[k]['state']=='passed' for k in ['units','antivirus','account_permissions','boot_metadata']) else 'review_required';return out
