#!/usr/bin/python3
"""Run locally on an already authorized TrueNAS shell; read-only allowlist."""
import json,platform,subprocess,time
r=json.loads(subprocess.check_output(['midclt','call','system.info'],text=True,timeout=20))
print(json.dumps({'observed_at':time.time(),'kernel':platform.release(),**{k:r.get(k) for k in ['version','system_product','model','cores','physical_cores','physmem']}}))
