#!/usr/bin/env python3

import hashlib
import json
import os,tempfile

import fcntl
from contextlib import contextmanager
@contextmanager
def journal_lock():
    with open('/opt/daemon/state/.event-journal.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield

import subprocess
import shlex
from datetime import datetime, timezone
from pathlib import Path

ARGUS = "root@<ARGUS_ADDRESS>"
REMOTE = "/opt/daemon/argus/events/detections.jsonl"

STATE = Path(
    "/opt/daemon/state/argus/detection-bridge-state.json"
)

CURRENT = Path(
    "/opt/daemon/state/argus/detection-bridge-current.json"
)

FABRIC = Path(
    "/opt/daemon/state/events/events.jsonl"
)

MAX_SEEN = 20000


def now():
    return datetime.now(timezone.utc).isoformat()


def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def atomic(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as out:
            os.fchmod(out.fileno(),0o600);json.dump(obj,out,indent=2,sort_keys=True);out.write('\n');out.flush();os.fsync(out.fileno())
        os.replace(name,path);d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        try:os.unlink(name)
        except FileNotFoundError:pass


FETCH_STATUS={}
REMOTE_READER=r"""import pathlib,json,sys,os
v=json.load(sys.stdin);p=pathlib.Path('/opt/daemon/argus/events/detections.jsonl');limit=2*1024*1024
with p.open('rb') as f:
 st=os.fstat(f.fileno());identity=str(st.st_dev)+':'+str(st.st_ino);size=st.st_size
 valid=v.get('identity')==identity and isinstance(v.get('cursor'),int) and 0<=v['cursor']<=size
 initial=v.get('identity') is None;offset=v['cursor'] if valid else max(0,size-limit) if initial else 0
 f.seek(offset);data=f.read(min(limit,max(0,size-offset)));end=offset+len(data)
 if initial and offset:
  first=data.find(b'\n');data=data[first+1:] if first>=0 else b''
 last=data.rfind(b'\n');complete=data[:last+1] if last>=0 else b'';cursor=end-(len(data)-len(complete))
 rows=[]
 for line in complete.splitlines():
  try:
   d=json.loads(line)
   if isinstance(d,dict):rows.append(d)
  except ValueError:pass
print(json.dumps({'events':rows,'source_cursor':cursor,'source_identity':identity,'source_bytes':size,'pending_bytes':max(0,size-cursor),'scope':'Incremental bounded canonical-detection bridge; original Security Onion records retained','initial_recent_window':initial and offset>0}))
"""
def fetch(state):
    global FETCH_STATUS
    p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5',ARGUS,'python3 -c '+shlex.quote(REMOTE_READER)],input=json.dumps({'identity':state.get('source_identity'),'cursor':state.get('source_cursor')}),capture_output=True,text=True,timeout=15)
    if p.returncode:raise RuntimeError('ARGUS incremental fetch unavailable')
    data=json.loads(p.stdout);FETCH_STATUS={k:v for k,v in data.items() if k!='events'}
    return data['events']


def canonicalize(src):
    data = src.get("data") or {}

    assets = data.get("implicated_assets") or []
    assets = [
        x for x in assets
        if isinstance(x, str) and x.strip()
    ]

    evidence = data.get("evidence") or {}

    source_id = src.get("event_id")

    if not source_id:
        raw = (
            str(evidence.get("index", "")) + ":" +
            str(evidence.get("document_id", ""))
        )

        source_id = (
            "argus-" +
            hashlib.sha256(raw.encode()).hexdigest()[:24]
        )

    # Important:
    # Preserve explicit asset information only.
    # Never infer an asset from rule text, category, or arbitrary
    # source/destination addresses here. ARGUS already performed
    # authoritative asset resolution.

    event = {
        "event_id": source_id,
        "event_type": "argus-security-detection",
        "timestamp": src.get("timestamp") or now(),

        "source": "argus-01",
        "producer": "daemon-argus-detection-bridge",

        "severity": src.get("severity", "unknown"),
        "confidence": src.get("confidence"),

        "status": "observed",
        "state": "detection",

        "reason": (
            src.get("reason")
            or "ARGUS security detection"
        ),

        "implicated_assets": assets,

        "evidence": {
            "authority": "argus-01",
            "backend": evidence.get(
                "backend",
                "security-onion-elasticsearch"
            ),
            "index": evidence.get("index"),
            "document_id": evidence.get("document_id"),
            "reference": evidence.get("reference"),
        },

        "security": {
            "sensor": data.get("sensor"),
            "module": data.get("module"),
            "dataset": data.get("dataset"),
            "rule": data.get("rule"),
            "network": data.get("network"),
            "asset_resolution": data.get(
                "asset_resolution",
                []
            ),
        },

        "authorization": {
            "execution_enabled": False,
            "execution_allowed": False,
            "automatic_execution_allowed": False,
            "automatic_decision_change_allowed": False,
            "automatic_world_mutation_allowed": False,
            "human_authorization_required": True,
        },
    }

    # Compatibility with PHOENIX security-impact resolver:
    # it consumes only explicit asset-bearing fields.
    #
    # Assetless detections intentionally have no target_host,
    # affected_assets, targets, or asset fields.

    return event


def main():
    STATE.parent.mkdir(parents=True, exist_ok=True)
    FABRIC.parent.mkdir(parents=True, exist_ok=True)
    FABRIC.touch(exist_ok=True)

    state = load(
        STATE,
        {
            "schema":
                "daemon.phoenix.argus-detection-bridge-state.v1",
            "seen": [],
        }
    )

    seen_order=list(dict.fromkeys(state.get("seen",[])))
    seen=set(seen_order)

    remote = fetch(state)

    appended = 0
    asset_events = 0
    observations = 0
    latest = []

    with journal_lock(), FABRIC.open("a") as out:
        for src in remote:
            source_id = src.get("event_id")

            if not source_id:
                continue

            if source_id in seen:
                continue

            event = canonicalize(src)

            out.write(
                json.dumps(event, sort_keys=True) + "\n"
            )

            seen.add(source_id)
            seen_order.append(source_id)
            appended += 1

            if event["implicated_assets"]:
                asset_events += 1
            else:
                observations += 1

            latest.append(event)

        out.flush();os.fsync(out.fileno())

    seen_list=seen_order

    if len(seen_list) > MAX_SEEN:
        seen_list = seen_list[-MAX_SEEN:]

    state = {
        "schema":
            "daemon.phoenix.argus-detection-bridge-state.v1",

        "updated_at": now(),

        "collection": FETCH_STATUS,
        "source_cursor": FETCH_STATUS.get("source_cursor"),
        "source_identity": FETCH_STATUS.get("source_identity"),
        "remote_events": len(remote),
        "appended_this_run": appended,
        "asset_events_this_run": asset_events,
        "observation_events_this_run": observations,

        "seen_count": len(seen_list),
        "seen": seen_list,

        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "human_authorization_required": True,
    }

    atomic(STATE, state)

    current = {
        "schema":
            "daemon.phoenix.argus-detection-bridge-current.v1",

        "updated_at": now(),

        "collection": FETCH_STATUS,
        "source_cursor": FETCH_STATUS.get("source_cursor"),
        "source_identity": FETCH_STATUS.get("source_identity"),
        "remote_events": len(remote),
        "appended": appended,
        "asset_events": asset_events,
        "observations": observations,

        "latest": latest[-25:],

        "execution_enabled": False,
        "execution_allowed": False,
        "human_authorization_required": True,
    }

    atomic(CURRENT, current)

    print(json.dumps({
        "status": "ok",
        "remote_events": len(remote),
        "appended": appended,
        "asset_events": asset_events,
        "observations": observations,
        "seen": len(seen_list),
        "execution_allowed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
