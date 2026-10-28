#!/usr/bin/python3
"""Build installer input from these reviewed local files, never secret inputs."""
import argparse,json,pathlib,sys
p=argparse.ArgumentParser();p.add_argument('component',choices=['boot','log','probe','ui']);p.add_argument('--before-sha256');a=p.parse_args();b=pathlib.Path(__file__).resolve().parent
read=lambda name:(b/name).read_text()
if a.component=='boot':v={'source':read('enterprise_boot_recovery.py'),'service':read('daemon-media-boot-recovery.service'),'timer':read('daemon-media-boot-recovery.timer')}
elif a.component=='log':v={'fragment':read('log_sync_receipts.fragment.sh'),'override':read('log-sync-calendar.conf')}
elif a.component=='probe':
 if not a.before_sha256:p.error('Probe installation requires the reviewed current source SHA-256')
 v={'source':read('automation_probe.py'),'before_sha256':a.before_sha256}
else:v={'javascript':read('native-recovery-panel.js'),'css':read('native-recovery-panel.css')}
json.dump(v,sys.stdout)
