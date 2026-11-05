"""Read-only check of replaced file-backed mappings for one verified Proxmox guest."""
import argparse,json,os,pathlib,re,stat,time
class Stop(ValueError):pass

def classify(text):
 if not isinstance(text,str) or len(text)>4*1024**2:raise Stop('mapping_bound')
 out={'distribution_code':0,'anonymous_device':0,'other_file_backed':0}
 for line in text.splitlines():
  p=line.split(None,5)
  if len(p)<5 or not re.fullmatch('[0-9a-f]+-[0-9a-f]+',p[0]):raise Stop('mapping_schema')
  if len(p)!=6 or not p[5].endswith(' (deleted)'):continue
  name=p[5]
  if name.startswith(('/dev/zero','/dev/shm/','/SYSV','/memfd:','memfd:')):out['anonymous_device']+=1
  elif name.startswith(('/usr/','/lib/','/opt/')):out['distribution_code']+=1
  elif name.startswith('/'):out['other_file_backed']+=1
 return out

def collect(vmid):
 if type(vmid)is not int or not 100<=vmid<=999999999:raise Stop('guest_id')
 p=pathlib.Path('/run/qemu-server')/(str(vmid)+'.pid');s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022 or s.st_size>64:raise Stop('unsafe_pid_file')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd) as f:pidtext=f.read(65).strip()
 if not pidtext.isdigit() or not 1<int(pidtext)<=4194304:raise Stop('pid_value')
 proc=pathlib.Path('/proc')/pidtext;cmd=(proc/'cmdline').read_bytes()
 if len(cmd)>262144:raise Stop('command_bound')
 args=cmd.split(b'\0')
 if b'-id' not in args or args[args.index(b'-id')+1]!=str(vmid).encode():raise Stop('guest_identity')
 before=(proc/'stat').read_text().rsplit(')',1)[1].split()[19]
 with (proc/'maps').open() as f:maps=f.read(4*1024**2+1)
 counts=classify(maps);after=(proc/'stat').read_text().rsplit(')',1)[1].split()[19]
 if before!=after or p.read_text().strip()!=pidtext:raise Stop('process_changed')
 seconds=int(before)/os.sysconf('SC_CLK_TCK');boot=time.time()-float(pathlib.Path('/proc/uptime').read_text().split()[0]);attention=counts['distribution_code']+counts['other_file_backed']
 return {'observed_at':time.time(),'state':'review_required' if attention else 'no_replaced_code_mappings','process_started_at':boot+seconds,'replaced_mapping_categories':counts,'replaced_file_backed_mappings':attention,'production_changed':False,'limit':'Current process mapping evidence only; not a clean boot, patch-level or whole-environment recovery assertion.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--vm-id',required=True,type=int);a=p.parse_args()
 try:r=collect(a.vm_id);print(json.dumps(r));return 0 if not r['replaced_file_backed_mappings'] else 2
 except Exception as e:print(json.dumps({'state':'unavailable','reason':str(e) if isinstance(e,Stop) else 'native_evidence_unavailable'}));return 2
if __name__=='__main__':raise SystemExit(main())
