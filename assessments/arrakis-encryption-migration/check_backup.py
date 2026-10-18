"""Read-only allowlisted progress for all migration tasks; no completion inference."""
import json,sys
from pathlib import Path
sys.path.insert(0,'/home/operator/daemon-ops/caladan-migration');import access
r=access.run("import sys,json;sys.path.insert(0,'/home/truenas_admin');import migration_status;print(json.dumps(migration_status.collect()))")
Path(__file__).with_name('production-progress.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
