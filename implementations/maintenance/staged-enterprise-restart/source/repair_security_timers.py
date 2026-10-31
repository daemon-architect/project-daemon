import hashlib,json,os,pathlib,shutil,subprocess,time
base=pathlib.Path("/var/backups/daemon/boot-readiness-20261031");base.mkdir(mode=0o700,parents=True,exist_ok=True);before=base/"before";after=base/"after";before.mkdir(mode=0o700,exist_ok=True);after.mkdir(mode=0o700,exist_ok=True)
names=["daemon-argus-attention","daemon-security-intelligence-delta","daemon-security-intelligence-timeline","daemon-security-operator-brief","daemon-security-situation-aggregator","daemon-security-synthesis","daemon-security-temporal-baseline"];changes=[]
for name in names:
 p=pathlib.Path("/etc/systemd/system")/(name+".timer");old=p.read_text();period="00,30" if name=="daemon-security-situation-aggregator" else "00";new="\n".join("OnCalendar=*-*-* *:*:"+period if line.startswith("OnUnitActiveSec=") else line for line in old.splitlines())+"\n";assert new!=old and "OnUnitActiveSec=" not in new;checkpoint=before/p.name;assert not checkpoint.exists() or checkpoint.read_text()==old;shutil.copy2(p,checkpoint);candidate=after/p.name;candidate.write_text(new);candidate.chmod(0o644)
 q=subprocess.run(["systemd-analyze","calendar","*-*-* *:*:"+period],capture_output=True,text=True,timeout=10);assert q.returncode==0,"Invalid calendar";changes.append((p,candidate,period))
q=subprocess.run(["systemd-analyze","verify",*[str(x[1]) for x in changes]],capture_output=True,text=True,timeout=30);assert q.returncode==0,"Timer verification failed"
try:
 for p,candidate,period in changes:
  tmp=p.with_suffix(".pending");tmp.write_bytes(candidate.read_bytes());tmp.chmod(0o644);tmp.replace(p)
 subprocess.run(["systemctl","daemon-reload"],check=True,capture_output=True,timeout=15)
 subprocess.run(["systemctl","restart",*[name+".timer" for name in names]],check=True,capture_output=True,timeout=30)
 props={}
 for name in names:
  q=subprocess.run(["systemctl","show",name+".timer","-p","ActiveState","-p","NextElapseUSecRealtime","-p","TimersCalendar","-p","SubState"],capture_output=True,text=True,timeout=10);props[name]=dict(x.split("=",1) for x in q.stdout.splitlines() if "=" in x);assert props[name]["ActiveState"]=="active" and "OnCalendar=" in props[name].get("TimersCalendar",""),"Calendar not scheduled"
except Exception:
 for p,candidate,period in changes:shutil.copy2(before/p.name,p)
 subprocess.run(["systemctl","daemon-reload"],capture_output=True,timeout=15);subprocess.run(["systemctl","restart",*[name+".timer" for name in names]],capture_output=True,timeout=30);raise
print(json.dumps({"changed":[{"unit":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"calendar":"*-*-* *:*:"+period} for p,candidate,period in changes],"next_deadlines":props,"checkpoint":str(base),"observed_at":time.time()}))
