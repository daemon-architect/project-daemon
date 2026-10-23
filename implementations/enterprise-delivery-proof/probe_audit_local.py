import pathlib,subprocess,json,time,socket
child="""import pathlib,subprocess,json,os,time
pathlib.Path('/proc/self/loginuid').write_text('1000');started=time.time()
p=subprocess.Popen(['/usr/bin/kmod','--version'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);pid=p.pid;rc=p.wait()
print(json.dumps({'pid':pid,'started_at':started,'command_succeeded':rc==0,'hostname':__import__('socket').gethostname()}))
"""
p=subprocess.run(['python3','-c',child],capture_output=True,text=True,check=True,timeout=15);r=json.loads(p.stdout);time.sleep(1)
f=pathlib.Path('/var/log/audit/audit.log')
with f.open('rb') as s:s.seek(max(0,f.stat().st_size-2*1024*1024));lines=s.read().decode(errors='replace').splitlines()
r['local_event']=any(' pid='+str(r['pid'])+' ' in l and 'key="kernel_modules"' in l for l in lines)
st=subprocess.check_output(['auditctl','-s'],text=True);r['audit_lost']=int(next(l.split()[1] for l in st.splitlines() if l.startswith('lost ')));r['audit_backlog']=int(next(l.split()[1] for l in st.splitlines() if l.startswith('backlog ')))
print(json.dumps(r))
