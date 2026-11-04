#!/usr/bin/env python3

import json
from daemon_bounded_state import recent_lines, recent_records, READ_STATUS
import os
import stat
from pathlib import Path
from exporter_config import load as load_profile
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parents[3]
BASE = None
PORT = None
BIND = None
MAX_JSON_BYTES = 1024*1024
JSON_STATUS = {}

def configure(profile=None):
    global BASE, PORT, BIND, MAX_JSON_BYTES, HEALTH, EVENTS, DECISIONS, AUTHORIZED, ACTIONS, GUARDED, FRESHNESS
    settings=load_profile(Path(profile) if profile else ROOT/'etc/daemon/control-metrics.json')
    BASE=settings['state_dir'];PORT=settings['port'];BIND=settings['bind_address'];MAX_JSON_BYTES=settings['max_json_bytes']
    HEALTH=f"{BASE}/health/health-current.json";EVENTS=f"{BASE}/events/events.jsonl";DECISIONS=f"{BASE}/decisions/decisions.jsonl";AUTHORIZED=f"{BASE}/authorized/authorized.jsonl";ACTIONS=f"{BASE}/actions/actions.jsonl";GUARDED=f"{BASE}/actions/guarded.jsonl";FRESHNESS=f"{BASE}/phoenix/coverage-freshness-current.json"
    return settings


def uint(value):
    return value if type(value) is int and 0<=value<=1000000000 else 0


def label(value):
    return ''.join(c if ord(c)>=32 else ' ' for c in value[:128]) if isinstance(value,str) else 'unknown'


def read_json(path,default=None):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as f:
            meta=os.fstat(f.fileno())
            if not stat.S_ISREG(meta.st_mode) or meta.st_size>MAX_JSON_BYTES:raise ValueError('Input outside exporter bound')
            raw=f.read(MAX_JSON_BYTES+1)
        if len(raw)>MAX_JSON_BYTES:raise ValueError('Input grew outside exporter bound')
        value=json.loads(raw)
        if not isinstance(value,dict):raise ValueError('Expected object summary')
        JSON_STATUS[path]=True
        return value
    except (OSError,ValueError,UnicodeError):
        JSON_STATUS[path]=False
        return default if default is not None else {}


def read_jsonl(path):
    return recent_records(path)


def esc(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def metric(name, value, labels=None):
    if labels:
        label_text = ",".join(f'{k}="{esc(v)}"' for k, v in labels.items())
        return f"{name}{{{label_text}}} {value}"
    return f"{name} {value}"


def valid_health(value):
    if not isinstance(value,dict):return False
    good=value.get('healthy');bad=value.get('unhealthy')
    return (isinstance(good,list) and isinstance(bad,list) and len(good)<=2000 and len(bad)<=2000
            and all(isinstance(x,str) and len(x)<=128 for x in good)
            and all(isinstance(x,dict) and isinstance(x.get('host'),str) and len(x['host'])<=128 for x in bad)
            and type(value.get('healthy_count')) is int and value['healthy_count']==len(good)
            and type(value.get('unhealthy_count')) is int and value['unhealthy_count']==len(bad)
            and value.get('overall') in ['healthy','degraded','unhealthy'])


def generate_metrics():
    if BASE is None:raise RuntimeError("Configure exporter before collecting")
    JSON_STATUS.clear()
    health = read_json(HEALTH)
    if not valid_health(health):JSON_STATUS[HEALTH]=False;health={}
    events = read_jsonl(EVENTS)
    decisions = read_jsonl(DECISIONS)
    authorized = read_jsonl(AUTHORIZED)
    actions = read_jsonl(ACTIONS)
    guarded = read_jsonl(GUARDED)

    lines = [
        "# HELP daemon_control_health Overall PHOENIX health state.",
        "# TYPE daemon_control_health gauge",
        metric("daemon_control_health", 1 if health.get("overall") == "healthy" else 0),

        "# HELP daemon_control_hosts_healthy Number of healthy managed hosts.",
        "# TYPE daemon_control_hosts_healthy gauge",
        metric("daemon_control_hosts_healthy", uint(health.get("healthy_count", 0))),

        "# HELP daemon_control_hosts_unhealthy Number of unhealthy managed hosts.",
        "# TYPE daemon_control_hosts_unhealthy gauge",
        metric("daemon_control_hosts_unhealthy", uint(health.get("unhealthy_count", 0))),
    ]

    raw_healthy=health.get("healthy",[])
    raw_unhealthy=health.get("unhealthy",[])
    healthy={label(x) for x in raw_healthy[:2000] if isinstance(x,str)} if isinstance(raw_healthy,list) else set()
    raw_unhealthy=raw_unhealthy[:2000] if isinstance(raw_unhealthy,list) else []
    unhealthy = {
        label(x["host"])
        for x in raw_unhealthy
        if isinstance(x, dict) and isinstance(x.get("host"),str)
    }

    hosts = sorted(healthy | unhealthy)

    lines += [
        "# HELP daemon_control_host_health Health of each managed host.",
        "# TYPE daemon_control_host_health gauge",
    ]

    for host in hosts:
        lines.append(
            metric(
                "daemon_control_host_health",
                1 if host in healthy else 0,
                {"host": host},
            )
        )

    history_status=READ_STATUS.get(EVENTS,{})
    lines.extend(['# HELP daemon_control_event_history_bytes Original event history size in bytes.', '# TYPE daemon_control_event_history_bytes gauge',metric('daemon_control_event_history_bytes',history_status.get('source_bytes',0)), '# HELP daemon_control_event_window_truncated Recent analytics window omits older records.', '# TYPE daemon_control_event_window_truncated gauge',metric('daemon_control_event_window_truncated',int(history_status.get('byte_window_truncated',False) or history_status.get('record_window_truncated',False)))])
    event_types = Counter(label(x.get("type", "unknown")) for x in events)
    event_severity = Counter(label(x.get("severity", "unknown")) for x in events)

    lines += [
        "# HELP daemon_control_events_total Events in the bounded recent history window; original history retained.",
        "# TYPE daemon_control_events_total gauge",
        metric("daemon_control_events_total", len(events)),

        "# HELP daemon_control_events_by_type Recent-window events grouped by type.",
        "# TYPE daemon_control_events_by_type gauge",
    ]

    for key, value in sorted(event_types.items()):
        lines.append(
            metric("daemon_control_events_by_type", value, {"type": key})
        )

    lines += [
        "# HELP daemon_control_events_by_severity Recent-window events grouped by severity.",
        "# TYPE daemon_control_events_by_severity gauge",
    ]

    for key, value in sorted(event_severity.items()):
        lines.append(
            metric("daemon_control_events_by_severity", value, {"severity": key})
        )

    decision_actions = Counter(
        label(x.get("action", "unknown")) for x in decisions
    )

    lines += [
        "# HELP daemon_control_decisions_total Total recorded decisions.",
        "# TYPE daemon_control_decisions_total gauge",
        metric("daemon_control_decisions_total", len(decisions)),

        "# HELP daemon_control_decisions_by_action Decisions grouped by action.",
        "# TYPE daemon_control_decisions_by_action gauge",
    ]

    for key, value in sorted(decision_actions.items()):
        lines.append(
            metric("daemon_control_decisions_by_action", value, {"action": key})
        )

    authorization_actions = Counter(
        label(x.get("action", "unknown")) for x in authorized
    )

    lines += [
        "# HELP daemon_control_authorizations_total Total authorization records.",
        "# TYPE daemon_control_authorizations_total gauge",
        metric("daemon_control_authorizations_total", len(authorized)),

        "# HELP daemon_control_authorizations_by_action Authorization records grouped by action.",
        "# TYPE daemon_control_authorizations_by_action gauge",
    ]

    for key, value in sorted(authorization_actions.items()):
        lines.append(
            metric(
                "daemon_control_authorizations_by_action",
                value,
                {"action": key},
            )
        )

    action_status = Counter(
        label(x.get("status", "unknown")) for x in actions
    )

    lines += [
        "# HELP daemon_control_actions_total Total action-resolution records.",
        "# TYPE daemon_control_actions_total gauge",
        metric("daemon_control_actions_total", len(actions)),

        "# HELP daemon_control_actions_by_status Action records grouped by status.",
        "# TYPE daemon_control_actions_by_status gauge",
    ]

    for key, value in sorted(action_status.items()):
        lines.append(
            metric("daemon_control_actions_by_status", value, {"status": key})
        )

    guarded_status = Counter(
        label(x.get("status", "unknown")) for x in guarded
    )

    lines += [
        "# HELP daemon_control_guarded_actions_total Total guarded actions.",
        "# TYPE daemon_control_guarded_actions_total gauge",
        metric("daemon_control_guarded_actions_total", len(guarded)),

        "# HELP daemon_control_guarded_actions_by_status Guarded actions grouped by status.",
        "# TYPE daemon_control_guarded_actions_by_status gauge",
    ]

    for key, value in sorted(guarded_status.items()):
        lines.append(
            metric(
                "daemon_control_guarded_actions_by_status",
                value,
                {"status": key},
            )
        )

    # The legacy unguarded execution path is disabled. Guarded brokers have
    # separate authority/receipts; this gauge does not describe those brokers.
    lines += [
        "# HELP daemon_control_execution_enabled Whether the legacy unguarded execution path is enabled.",
        "# TYPE daemon_control_execution_enabled gauge",
        metric("daemon_control_execution_enabled", 0),

        "# HELP daemon_control_exporter_up Exporter health.",
        "# TYPE daemon_control_exporter_up gauge",
        metric("daemon_control_exporter_up", 1),
    ]

    from monitoring_metrics import metrics as monitoring_metrics
    lines.extend(monitoring_metrics(read_json(FRESHNESS)))
    for name,path in [("health",HEALTH),("freshness",FRESHNESS)]:
        lines.append(metric("daemon_control_summary_input_available",int(JSON_STATUS.get(path,False)),{"input":name}))
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_response(404)
            self.end_headers()
            return

        try:body = generate_metrics().encode()
        except Exception:
            self.send_response(503);self.end_headers();return

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


class BoundedServer(HTTPServer):
    def get_request(self):
        sock,address=super().get_request();sock.settimeout(5);return sock,address

if __name__ == "__main__":
    configure()
    BoundedServer((BIND, PORT), Handler).serve_forever()
