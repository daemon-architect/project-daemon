#!/usr/bin/env python3

import hashlib
import os,tempfile,sys
sys.path.insert(0,"/usr/local/lib/daemon")
from argus_paging import recent_hits
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/opt/daemon/argus")
STATE_DIR = BASE / "state"
OUT_DIR = BASE / "events"
CFG_DIR = BASE / "config"

CURSOR = STATE_DIR / "detection-normalizer-state.json"
CURRENT = STATE_DIR / "detection-current.json"
EVENTS = OUT_DIR / "detections.jsonl"
ASSET_FILE = CFG_DIR / "assets.json"

STREAMS = [
    "logs-suricata.alerts-so",
    "logs-detections.alerts-so",
]

QUERY_SIZE = 1000
MAX_SEEN = 50000


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


QUERY_STATS={}
def atomic_json(path,obj):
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

def request(path,method,body):
    args=['/usr/sbin/so-elasticsearch-query',path.lstrip('/'),'-X',method]
    if body is not None:args+=['-d',json.dumps(body)]
    p=subprocess.run(args,capture_output=True,text=True,timeout=12)
    if p.returncode:raise RuntimeError('Native detection query transport failed')
    value=json.loads(p.stdout)
    if not isinstance(value,dict) or value.get('error'):raise RuntimeError('Native detection query rejected')
    return value

def query(index):
    hits,stats=recent_hits(index,request,page_size=QUERY_SIZE)
    QUERY_STATS[index]=stats
    return hits


def nested(obj, *keys):
    cur = obj
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def severity(src):
    label = nested(src, "event", "severity_label")
    numeric = nested(src, "event", "severity")

    if isinstance(label, str) and label:
        return label.lower()

    try:
        n = int(numeric)
    except Exception:
        return "unknown"

    if n >= 4:
        return "critical"
    if n >= 3:
        return "high"
    if n >= 2:
        return "medium"
    return "low"


def confidence(src):
    value = first(nested(src, "rule", "metadata", "confidence"))

    if isinstance(value, str):
        v = value.lower()
        if v == "high":
            return 0.90
        if v == "medium":
            return 0.70
        if v == "low":
            return 0.40

    return 0.50


def resolve_assets(src, assets):
    resolved = []

    # Conservative V1:
    # only exact source/destination IP matches against the
    # authoritative DAEMON asset map.

    for side in ("source", "destination"):
        ip = nested(src, side, "ip")
        if isinstance(ip, str) and ip in assets:
            resolved.append({
                "asset": assets[ip],
                "ip": ip,
                "relationship": side
            })

    # Deduplicate by asset/IP.
    result = []
    seen = set()

    for item in resolved:
        key = (item["asset"], item["ip"])
        if key not in seen:
            seen.add(key)
            result.append(item)

    return result


def normalize(hit, assets):
    src = hit.get("_source", {})

    index = hit.get("_index")
    doc_id = hit.get("_id")
    timestamp = src.get("@timestamp")

    module = nested(src, "event", "module")
    dataset = nested(src, "event", "dataset")

    rule_name = nested(src, "rule", "name")
    rule_uuid = (
        nested(src, "rule", "uuid")
        or nested(src, "rule", "signature")
    )

    source_ip = nested(src, "source", "ip")
    source_port = nested(src, "source", "port")
    destination_ip = nested(src, "destination", "ip")
    destination_port = nested(src, "destination", "port")

    vlan = nested(src, "network", "vlan", "id")
    community_id = nested(src, "network", "community_id")
    observer = nested(src, "observer", "name")

    resolved = resolve_assets(src, assets)
    implicated = [x["asset"] for x in resolved]

    evidence_key = f"{index}:{doc_id}"
    event_id = "argus-" + hashlib.sha256(
        evidence_key.encode()
    ).hexdigest()[:24]

    return {
        "event_id": event_id,
        "event_type": "argus-security-detection",
        "timestamp": timestamp or utcnow(),
        "source": "argus-detection",
        "host": observer or "argus-01",

        "severity": severity(src),
        "confidence": confidence(src),

        "status": "observed",
        "state": "detection",

        "reason": rule_name or "Security Onion detection",

        "data": {
            "schema": "daemon.argus.detection.v1",

            "sensor": observer or "argus-01",
            "module": module,
            "dataset": dataset,

            "rule": {
                "name": rule_name,
                "uuid": rule_uuid,
                "category": nested(src, "rule", "category"),
                "ruleset": nested(src, "rule", "ruleset"),
                "product": nested(src, "rule", "product"),
                "service": nested(src, "rule", "service"),
                "action": nested(src, "rule", "action"),
            },

            "network": {
                "source_ip": source_ip,
                "source_port": source_port,
                "destination_ip": destination_ip,
                "destination_port": destination_port,
                "community_id": community_id,
                "vlan": vlan,
            },

            "asset_resolution": resolved,
            "implicated_assets": implicated,

            "evidence": {
                "backend": "security-onion-elasticsearch",
                "index": index,
                "document_id": doc_id,
                "reference": evidence_key,
            },

            "execution_enabled": False,
            "execution_allowed": False,
            "automatic_execution_allowed": False,
            "human_authorization_required": True,
        }
    }


def main():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    assets = load_json(ASSET_FILE, {})
    state = load_json(CURSOR, {
        "schema": "daemon.argus.detection-normalizer-state.v1",
        "seen": []
    })

    seen_order=list(dict.fromkeys(state.get("seen", [])))
    seen=set(seen_order)
    emitted = []
    queried = 0

    for stream in STREAMS:
        hits = query(stream)
        queried += len(hits)

        for hit in hits:
            key = f"{hit.get('_index')}:{hit.get('_id')}"

            if key in seen:
                continue

            seen.add(key)
            seen_order.append(key)

            event = normalize(hit, assets)
            emitted.append(event)

    with EVENTS.open('a') as out:
        for event in emitted:out.write(json.dumps(event,sort_keys=True)+'\n')
        out.flush();os.fsync(out.fileno())
    complete=all(x['complete'] for x in QUERY_STATS.values())

    # Bounded dedup memory.
    seen_list = seen_order
    if len(seen_list) > MAX_SEEN:
        seen_list = seen_list[-MAX_SEEN:]

    state = {
        "schema": "daemon.argus.detection-normalizer-state.v1",
        "updated_at": utcnow(),
        "streams": STREAMS,
        "queried": queried,
        "query_coverage":QUERY_STATS,
        "coverage_complete":complete,
        "emitted_this_run": len(emitted),
        "seen_count": len(seen_list),
        "seen": seen_list,
        "execution_enabled": False,
        "execution_allowed": False,
    }

    atomic_json(CURSOR, state)

    current = {
        "schema": "daemon.argus.detection-current.v1",
        "updated_at": utcnow(),
        "count": len(emitted),
        "query_coverage":QUERY_STATS,
        "coverage_complete":complete,
        "detections": emitted[-25:],
        "execution_enabled": False,
        "execution_allowed": False,
        "human_authorization_required": True,
    }

    atomic_json(CURRENT, current)

    print(json.dumps({
        "status": "ok",
        "queried": queried,
        "query_coverage":QUERY_STATS,
        "coverage_complete":complete,
        "emitted": len(emitted),
        "seen": len(seen_list),
        "output": str(EVENTS),
        "execution_allowed": False
    }, indent=2))

    if not complete:raise SystemExit(2)

if __name__ == "__main__":
    main()
