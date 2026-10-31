import hashlib,json,pathlib,subprocess,time
base=pathlib.Path("/etc/systemd/system/wazuh-manager.service.d");base.mkdir(mode=0o755,exist_ok=True);p=base/"daemon-boot-recovery.conf";assert not p.exists();text="[Unit]\nStartLimitIntervalSec=15min\nStartLimitBurst=3\n\n[Service]\nTimeoutStartSec=180s\nTimeoutStopSec=120s\nRestart=on-failure\nRestartSec=30s\n";p.write_text(text);p.chmod(0o644);q=subprocess.run(["systemd-analyze","verify","wazuh-manager.service"],capture_output=True,text=True,timeout=20);assert q.returncode==0,"Unit verification failed";subprocess.run(["systemctl","daemon-reload"],check=True,capture_output=True,timeout=15)
subprocess.run(["/var/ossec/bin/wazuh-control","stop"],check=True,capture_output=True,timeout=120)
subprocess.run(["systemctl","reset-failed","wazuh-manager.service"],check=True,capture_output=True,timeout=10)
subprocess.run(["systemctl","start","--no-block","wazuh-manager.service"],check=True,capture_output=True,timeout=10)
print(json.dumps({"repair_started":True,"startup_budget_seconds":180,"retry_limit_per_15_minutes":3,"dropin_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"observed_at":time.time()}))
