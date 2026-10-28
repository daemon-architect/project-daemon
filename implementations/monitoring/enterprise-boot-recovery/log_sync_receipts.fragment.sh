# Receipt-only extension. Existing archive identity and copy command stay authoritative.
ARCHIVE_STEP=checking
ARCHIVE_SOURCE_VERIFIED=0
archive_receipt() {
  /usr/bin/python3 - "$1" "$2" "$ARCHIVE_SOURCE_VERIFIED" "$ARCHIVE_STEP" <<'PY'
import json,os,pathlib,sys,time
state,exit_status,verified,step=sys.argv[1:]
b=pathlib.Path('/var/lib/daemon/log-archive-sync');b.mkdir(parents=True,exist_ok=True,mode=0o755)
p=b/'current.json'
try:old=json.loads(p.read_text())
except FileNotFoundError:old={}
now=time.time();last=now if state=='healthy' else old.get('last_completion_at')
messages={'copying':'Copying local logs to the verified Arrakis archive.','healthy':'Archive copy completed successfully; local logs are retained.','waiting_storage':'Expected archive storage is unavailable; local log collection continues.','failed':'Archive synchronization failed; local logs are retained and the next schedule retries.'}
v={'available':True,'observed_at':now,'state':state,'message':messages[state],'exit_status':int(exit_status),'source_verified':verified=='1','step':step,'last_completion_at':last,'cadence_seconds':900}
q=p.with_suffix('.tmp');q.write_text(json.dumps(v,indent=2));q.chmod(0o644);q.replace(p)
PY
}
archive_finished() {
  result=$?
  trap - EXIT
  if [[ "$result" -eq 0 ]]; then
    archive_receipt healthy "$result"
  elif [[ "$ARCHIVE_SOURCE_VERIFIED" -eq 0 ]]; then
    archive_receipt waiting_storage "$result"
  else
    archive_receipt failed "$result"
  fi
  exit "$result"
}
trap archive_finished EXIT
