#!/usr/bin/env python3
from evidence_time import artifact_time,observation_stale

import json
import gzip
import hashlib
import os
import socket
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote
from infrastructure_inventory import inventory
import operations
import operation_audit
import guest_terminal
import guest_console
import subprocess
import ssl
import session_auth
from secure_transport import SecureServer

BASE = Path("/opt/daemon")
STATE = BASE / "state"
PHOENIX_STATE = STATE / "phoenix"

HOST = os.environ.get("PHOENIX_API_HOST", "127.0.0.1")
PORT = int(os.environ.get("PHOENIX_API_PORT", "9400"))

EXECUTION_ENABLED = False
DEPLOYMENT_MODE = os.environ.get('PHOENIX_DEPLOYMENT_MODE', 'full')
if DEPLOYMENT_MODE not in {'full','read_only'}: raise RuntimeError('Unsupported deployment mode')


def telemetry(relative, freshness_seconds=None):
    """Read an existing producer artifact and report its availability honestly."""
    path = STATE / relative
    metadata = {"path": relative, "available": False, "stale": None}
    try:
        if path.suffix in (".yml", ".yaml"):
            import yaml
            payload = yaml.safe_load(path.read_text())
            # Only infrastructure facts are exposed from configuration files.
            allowed = {"project", "domain", "management_network", "management_vlan",
                       "nodes", "hostname", "fqdn", "address", "role", "platform",
                       "ansible_version", "managed_at"}
            payload = {k: v for k, v in (payload or {}).items() if k in allowed}
            if isinstance(payload.get("nodes"), dict):
                payload["nodes"] = {
                    name: {k: v for k, v in entry.items()
                           if k in {"ip", "role", "platform", "management"}}
                    for name, entry in payload["nodes"].items() if isinstance(entry, dict)
                }
        else:
            payload = json.loads(path.read_text())
        if not isinstance(payload, dict):
            raise ValueError("Expected a structured telemetry object")
        metadata.update(artifact_time(payload,path.stat().st_mtime,datetime.now(timezone.utc).timestamp(),freshness_seconds))
        return payload, metadata
    except Exception:
        metadata["error"] = "Source unavailable or invalid"
        return {}, metadata


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def read_jsonl(path, limit=100):
    records = []

    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue

                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    except FileNotFoundError:
        return []

    return records[-limit:]


def safe_file(path, default=None):
    return path if path.exists() else default


def service_status():
    result = {}

    services = [
        "daemon-control-cycle.timer",
        "daemon-pki-state.timer",
        "daemon-pki-exporter.service",
    ]

    for service in services:
        # Deliberately do not execute systemctl from the API.
        result[service] = "managed"

    return result


def health():
    observed, source = telemetry("health/health-current.json", 900)
    overall = observed.get("overall", "unknown")
    return {
        "api": "healthy",
        "status": overall if source.get("available") and source.get("timestamp_basis")=="producer" and not source.get("stale") else ("degraded" if source.get("available") and source.get("timestamp_basis")=="producer" else "unknown"),
        "infrastructure": {
            k: v for k, v in observed.items()
            if k in {"overall", "generated_at", "healthy_count", "unhealthy_count", "healthy"}
        },
        "sources": {"infrastructure": source},
        "service": "phoenix-api",
        "timestamp": now(),
        "host": socket.gethostname(),
        "execution_enabled": EXECUTION_ENABLED,
        "execution_allowed": False,
    }


def world():
    hosts = [
        ("forge-01", "192.168.80.10", "infrastructure"),
        ("arrakis", "192.168.80.11", "storage"),
        ("argus-01", "192.168.80.12", "security"),
        ("daemon-ca-issuing", "192.168.80.20", "identity"),
        ("log-01", "192.168.80.21", "observability"),
        ("daemon-mon-01", "192.168.80.22", "observability"),
        ("daemon-ctrl-01", "192.168.80.23", "control"),
        ("cerberus", "192.168.80.1", "network"),
    ]

    nodes = []

    for name, address, role in hosts:
        nodes.append({
            "id": name,
            "name": name.upper(),
            "address": address,
            "role": role,
            "state": "unknown",
            "confidence": None,
        })

    # Current structured state.
    current, source = telemetry("state-machine/state-current.json", 900)

    if isinstance(current, dict) and source.get("available") and source.get("timestamp_basis")=="producer" and not source.get("stale"):
        candidates = current.get("nodes", current.get("hosts", current.get("states", current)))

        if isinstance(candidates, dict):
            for node in nodes:
                entry = candidates.get(node["id"])

                if isinstance(entry, dict):
                    node["state"] = (
                        entry.get("state")
                        or entry.get("health")
                        or "unknown"
                    )
                    node["health"] = entry.get("health", "unknown")
                    node["drift"] = entry.get("drift", "unknown")
                    node["observed_at"] = source.get("observed_at")
                    node["stale"] = source.get("stale")

    return {
        "model": "daemon.phoenix.world.v1",
        "timestamp": now(),
        "observed_at": source.get("observed_at"),
        "sources": {"state_machine": source},
        "model_confidence": "legacy_partial", "authoritative": False, "topology_scope": "Legacy partial compatibility model", "replacement": "/api/v1/environment",
        "nodes": nodes,
        "relationships": [
            {
                "source": "argus-01",
                "target": "forge-01",
                "type": "observes",
            },
            {
                "source": "argus-01",
                "target": "cerberus",
                "type": "observes",
            },
            {
                "source": "argus-01",
                "target": "daemon-ctrl-01",
                "type": "security-evidence",
            },
            {
                "source": "daemon-mon-01",
                "target": "argus-01",
                "type": "telemetry",
            },
            {
                "source": "argus-01",
                "target": "log-01",
                "type": "logging",
            },
            {
                "source": "forge-01",
                "target": "arrakis",
                "type": "storage",
            },
            {
                "source": "forge-01",
                "target": "daemon-ctrl-01",
                "type": "management",
            },
            {
                "source": "daemon-ctrl-01",
                "target": "daemon-ca-issuing",
                "type": "trust",
            },
            {
                "source": "daemon-ctrl-01",
                "target": "daemon-mon-01",
                "type": "telemetry",
            },
            {
                "source": "forge-01",
                "target": "log-01",
                "type": "logging",
            },
            {
                "source": "cerberus",
                "target": "daemon-ctrl-01",
                "type": "network",
            },
            {
                "source": "cerberus",
                "target": "forge-01",
                "type": "network",
            },
        ],
    }


def situations():
    records = read_jsonl(
        PHOENIX_STATE / "events.jsonl",
        500
    )

    situations = []

    # Existing recovery proposal/state remains authoritative.
    recovery = read_json(
        STATE / "recovery-state" / "state-current.json",
        {}
    )

    if isinstance(recovery, dict):
        lifecycles = recovery.get("lifecycles", {})

        if isinstance(lifecycles, dict):
            for key, value in lifecycles.items():
                if not isinstance(value, dict):
                    continue

                situations.append({
                    "situation_id": key,
                    "title": value.get(
                        "title",
                        f"Recovery situation: {key}"
                    ),
                    "state": value.get(
                        "lifecycle",
                        value.get("state", "unknown")
                    ),
                    "confidence": value.get("confidence"),
                    "execution_allowed": bool(
                        value.get("execution_allowed", False)
                    ),
                    "source": "recovery-state",
                })

    # PKI state remains represented as a situation.
    pki = read_json(
        STATE / "pki-state.json",
        None
    )

    if isinstance(pki, dict):
        situations.append({
            "situation_id": "pki-daemon-ctrl-01",
            "title": "CTRL-01 machine certificate state",
            "host": pki.get("host", "daemon-ctrl-01"),
            "state": pki.get("state", "unknown"),
            "confidence": 1.0 if pki.get("valid") else 0.0,
            "execution_allowed": False,
            "source": "daemon-pki-state",
            "days_remaining": pki.get("days_remaining"),
            "reason": pki.get("reason"),
        })

    # Canonical PHOENIX events contribute active situations.
    latest = {}

    for event in records:
        host = event.get("host")
        event_type = event.get("event_type")

        if host and event_type:
            latest[(host, event_type)] = event

    for event in latest.values():
        status = event.get("status")

        if status not in {
            "observed",
            "correlated",
            "classified",
            "proposed",
            "observing",
        }:
            continue

        event_type = event.get("event_type", "unknown")

        if event_type == "cycle-start":
            continue

        data = event.get("data")
        if not isinstance(data, dict):
            data = {}

        situation = {
            "situation_id": f"event-{event.get('event_id')}",
            "title": event_type,
            "state": event.get(
                "to_state",
                event.get("state", status)
            ),
            "confidence": event.get("confidence"),
            "execution_allowed": False,
            "source": event.get("source"),
            "host": event.get("host"),
            "component": event.get("component"),
            "reason": event.get("reason"),
            "timestamp": event.get("timestamp"),
        }

        # Preserve analytical intelligence carried by the event.
        for key in (
            "classification",
            "attention",
            "conditions",
            "failed_components",
            "impact",
        ):
            if key in data:
                situation[key] = data[key]

        situation["evidence"] = {
            key: data[key]
            for key in (
                "conditions",
                "metrics",
                "failed_components",
            )
            if key in data
        }

        situation["provenance"] = {
            "event_id": event.get("event_id"),
            "correlation_id": event.get("correlation_id"),
            "source": event.get("source"),
            "event_type": event.get("event_type"),
        }

        situations.append(situation)

    # Deduplicate by situation ID.
    unique = {}

    for situation in situations:
        unique[situation["situation_id"]] = situation

    return {
        "model": "daemon.phoenix.situations.v1",
        "timestamp": now(),
        "active": list(unique.values()),
        "count": len(unique),
    }


def events():
    return {
        "model": "daemon.phoenix.events.v1",
        "timestamp": now(),
        "events": read_jsonl(
            PHOENIX_STATE / "events.jsonl",
            250
        ),
    }


def event_archive(offset=0, limit=25, ceiling=None):
    """Page the complete event journal against a stable append ceiling."""
    path = PHOENIX_STATE / "events.jsonl"
    records = read_jsonl(path, 2**63 - 1)
    current_total = len(records)
    ceiling = current_total if ceiling is None else min(ceiling, current_total)
    ordered = sorted(
        records[:ceiling],
        key=lambda item: str(item.get("timestamp") or ""),
        reverse=True,
    )
    return {
        "model": "daemon.phoenix.event-archive.v1",
        "timestamp": now(),
        "total": ceiling,
        "current_total": current_total,
        "ceiling": ceiling,
        "offset": offset,
        "limit": limit,
        "events": ordered[offset:offset + limit],
    }


def decisions():
    paths = [
        STATE / "pki-decision.json",
        STATE / "recovery-decisions.json",
        PHOENIX_STATE / "decisions.json",
    ]

    result = []

    for path in paths:
        data = read_json(path, None)

        if data is None:
            continue

        if isinstance(data, list):
            result.extend(data)
        else:
            result.append(data)

    return {
        "model": "daemon.phoenix.decisions.v1",
        "timestamp": now(),
        "decisions": result,
        "count": len(result),
    }




def security_impact():
    """
    Read-only ARGUS security-impact telemetry.
    """
    data = read_json(
        STATE / "argus" /
        "security-impact-current.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data["execution_enabled"] = False
    data["execution_allowed"] = False

    return data











def range_ground_truth():
    data = read_json(STATE / "range-ground-truth/current.json", {})
    return data if isinstance(data, dict) else {}


def security_sequence():
    data = read_json(STATE / "security-sequence.json", {})
    return data if isinstance(data, dict) else {}


def security_correlation():
    data = read_json(STATE / "security-correlation.json", {})
    return data if isinstance(data, dict) else {}


def security_evidence_explorer():
    data = read_json(STATE / "security-evidence-explorer.json", {})
    return data if isinstance(data, dict) else {}


def security_case_workspace():
    data = read_json(STATE / "security-case-workspace.json", {})
    return data if isinstance(data, dict) else {}


def security_provenance():
    data = read_json(STATE / "security-provenance.json", {})
    return data if isinstance(data, dict) else {}


def security_temporal_baseline():
    data = read_json(STATE / "security-temporal-baseline.json", {})
    return data if isinstance(data, dict) else {}


def security_intelligence_timeline():
    data = read_json(STATE / "security-intelligence-timeline.json", {})
    return data if isinstance(data, dict) else {}


def security_intelligence_delta():
    data = read_json(STATE / "security-intelligence-delta.json", {})
    return data if isinstance(data, dict) else {}


def security_operator_brief():
    data = read_json(STATE / "security-operator-brief.json", {})
    return data if isinstance(data, dict) else {}


def security_synthesis():
    """Read-only PHOENIX Security Intelligence synthesis."""

    data = read_json(
        STATE / "security-synthesis.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-synthesis.v1"
    )

    data.setdefault("pattern_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("patterns", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_proposal_authorization_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_attention():
    """Read-only PHOENIX Security Intelligence attention queue."""

    data = read_json(
        STATE / "security-attention.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-attention.v1"
    )

    data.setdefault("pattern_count", 0)
    data.setdefault("priority_count", 0)
    data.setdefault("review_count", 0)
    data.setdefault("watch_count", 0)
    data.setdefault("nominal_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("patterns", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_proposal_authorization_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_corroboration():
    """Read-only Security Intelligence evidence provenance."""

    data = read_json(
        STATE / "security-corroboration.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-corroboration.v1"
    )

    data.setdefault("pattern_count", 0)
    data.setdefault("corroborated_pattern_count", 0)
    data.setdefault("single_source_pattern_count", 0)
    data.setdefault("unknown_source_pattern_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("patterns", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_confidence():
    """Read-only Security Intelligence evidence confidence."""

    data = read_json(
        STATE / "security-confidence.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-confidence.v1"
    )
    data.setdefault("pattern_count", 0)
    data.setdefault("high_confidence_count", 0)
    data.setdefault("moderate_confidence_count", 0)
    data.setdefault("limited_confidence_count", 0)
    data.setdefault("low_confidence_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("patterns", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_pipeline_integrity():
    """Read-only PHOENIX Security Intelligence integrity plane."""

    data = read_json(
        STATE / "security-pipeline-integrity.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-pipeline-integrity.v1"
    )

    data.setdefault("status", "unknown")
    data.setdefault("healthy", False)
    data.setdefault("freshness_valid", False)
    data.setdefault("schema_valid", False)
    data.setdefault("consistency_valid", False)
    data.setdefault("problems", [])
    data.setdefault("components", {})
    data.setdefault("consistency_checks", {})

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_pattern_trends():
    """Read-only PHOENIX security trend intelligence."""
    data = read_json(
        STATE / "security-pattern-trends.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-pattern-trends.v1"
    )

    data.setdefault("snapshot_count", 0)
    data.setdefault("pattern_count", 0)
    data.setdefault("growing_pattern_count", 0)
    data.setdefault("new_pattern_count", 0)
    data.setdefault("stable_pattern_count", 0)
    data.setdefault("declining_pattern_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("trends", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_pattern_reasoning():
    """Read-only PHOENIX Pattern Intelligence reasoning plane."""
    data = read_json(
        STATE / "security-pattern-reasoning.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-pattern-reasoning.v1"
    )

    data.setdefault("summary", {
        "pattern_count": 0,
        "observation_pattern_count": 0,
        "incident_pattern_count": 0,
    })

    data.setdefault("attention", {
        "level": "nominal",
        "reason": "no-security-patterns",
        "incident_present": False,
        "observation_present": False,
    })

    data.setdefault("current_incident", None)
    data.setdefault("dominant_observation", None)
    data.setdefault("observations", [])
    data.setdefault("incidents", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_patterns():
    """
    Read-only cross-situation ARGUS pattern intelligence.

    Recurrence supplies analytical context only. It cannot create
    asset attribution, authorization, execution, or WORLD mutation.
    """
    data = read_json(
        STATE / "security-patterns.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-patterns.v1"
    )
    data.setdefault("source_detection_count", 0)
    data.setdefault("source_situation_count", 0)
    data.setdefault("pattern_count", 0)
    data.setdefault("observation_pattern_count", 0)
    data.setdefault("asset_backed_pattern_count", 0)
    data.setdefault("patterns", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_situations():
    """
    Read-only ARGUS-derived correlated security situations.

    Raw detections remain canonical evidence. Situations are
    analytical groupings and cannot authorize execution.
    """
    data = read_json(
        STATE / "security-situations.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data.setdefault(
        "schema",
        "daemon.security-situations.v1"
    )
    data.setdefault("source_detection_count", 0)
    data.setdefault("situation_count", 0)
    data.setdefault("asset_backed_situation_count", 0)
    data.setdefault("observation_situation_count", 0)
    data.setdefault("situations", [])

    data["authorization"] = {
        "execution_enabled": False,
        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "human_authorization_required": True,
    }

    return data


def security_proposals():
    """
    Read-only ARGUS-derived security response proposals.

    Proposals are analytical recommendations only.
    This endpoint cannot authorize or execute them.
    """
    data = read_json(
        STATE / "security-response-proposals.json",
        {}
    )

    if not isinstance(data, dict):
        data = {}

    data["execution_enabled"] = False
    data["execution_allowed"] = False
    data["human_authorization_required"] = True

    return data


def recovery():
    result = {
        "model": "daemon.phoenix.recovery.v1",
        "timestamp": now(),
        "execution_enabled": EXECUTION_ENABLED,
        "execution_allowed": False,
    }

    files = {
        "state": STATE / "recovery-state" / "state-current.json",
        "ledger": STATE / "recovery-ledger.jsonl",
        "proposals": STATE / "recovery-proposals.json",
    }

    for key, path in files.items():
        if path.suffix == ".jsonl":
            result[key] = read_jsonl(path, 250)
        else:
            result[key] = read_json(path, {})

    return result


def pki():
    return {
        "model": "daemon.phoenix.pki.v1",
        "timestamp": now(),
        "state": read_json(
            STATE / "pki-state.json",
            {}
        ),
        "event": read_json(
            STATE / "events" / "pki-certificate-state.json",
            {}
        ),
        "decision": read_json(
            STATE / "pki-decision.json",
            {}
        ),
        "proposal": read_json(
            STATE / "pki-proposal.json",
            {}
        ),
    }


def experiments():
    exp_root = STATE / "experiments"

    catalog = read_json(
        exp_root / "catalog.json",
        {"experiments": []}
    )

    scenario_catalog = read_json(
        exp_root / "scenarios" / "catalog.json",
        {"scenarios": []}
    )

    simulation = read_json(
        exp_root / "simulations" / "latest.json",
        {}
    )

    comparison = read_json(
        exp_root / "comparisons" / "latest.json",
        {}
    )

    history = read_json(
        exp_root / "history" / "latest.json",
        {}
    )

    findings = read_json(
        exp_root / "findings" / "latest.json",
        {}
    )

    intelligence = read_json(
        exp_root / "intelligence" / "latest.json",
        {}
    )

    model_learning = read_json(
        exp_root / "model-learning" / "latest.json",
        {}
    )

    knowledge_ledger = read_json(
        STATE / "knowledge-ledger" / "latest.json",
        {}
    )

    evidence_dynamics = read_json(
        STATE / "evidence-dynamics" / "latest.json",
        {}
    )

    decision_evidence = read_json(
        STATE / "decision-evidence" / "latest.json",
        {}
    )

    decision_outcomes = read_json(
        STATE / "decision-outcomes" / "latest.json",
        {}
    )

    unified_knowledge = read_json(
        STATE / "unified-knowledge" / "latest.json",
        {}
    )

    runs = []
    runs_dir = exp_root / "runs"

    if runs_dir.exists():
        for path in sorted(
            runs_dir.glob("RUN-*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:25]:
            item = read_json(path, {})
            if item:
                runs.append(item)

    return {
        "model": "daemon.phoenix.experiments.v1",
        "timestamp": now(),
        "execution_allowed": False,
        "execution_enabled": False,
        "catalog": catalog,
        "scenarios": scenario_catalog,
        "simulation": simulation,
        "comparison": comparison,
        "history": history,
        "findings": findings,
        "intelligence": intelligence,
        "model_learning": model_learning,
        "knowledge_ledger": knowledge_ledger,
        "evidence_dynamics": evidence_dynamics,
        "decision_evidence": decision_evidence,
        "decision_outcomes": decision_outcomes,
        "unified_knowledge": unified_knowledge,
        "runs": runs,
    }


def experiment_findings():
    findings = read_json(
        STATE / "experiments" / "findings" / "latest.json",
        {}
    )

    return {
        "model": "daemon.phoenix.experiment-findings.v1",
        "timestamp": now(),
        "execution_allowed": False,
        "execution_enabled": False,
        "findings": findings.get("findings", []),
    }


def state():
    result = {
        "model": "daemon.phoenix.state.v1",
        "timestamp": now(),
        "execution_allowed": False,
        "execution_enabled": False,
        "sources": {},
    }
    artifacts = {
        "control": ("control-plane.yml", None),
        "observed": ("state-machine/state-current.json", 900),
        "drift": ("drift/drift-current.json", 900),
        "desired": ("infrastructure.yml", None),
        "baseline": ("baselines/baseline-current.json", None),
        "baseline_drift": ("baseline-drift/baseline-drift-current.json", 900),
        "pki": ("pki-state.json", 900),
    }
    for key, (relative, freshness) in artifacts.items():
        result[key], result["sources"][key] = telemetry(relative, freshness)
    return result



def authorization_v2():
    """
    Read-only PHOENIX V2 authorization telemetry.

    This function exposes authorization state only.
    It cannot approve requests or authorize execution.
    """
    base = Path("/opt/daemon/state/authorization-v2")

    def load_json(path):
        if not path.exists():
            return None

        try:
            return json.loads(path.read_text())
        except Exception as exc:
            return {
                "error": "invalid-json",
                "file": str(path),
                "message": str(exc),
            }

    def load_directory(directory):
        records = []

        if not directory.exists():
            return records

        for item in sorted(directory.glob("*.json")):
            # Invalid self-test artifacts are intentionally excluded
            # from active authorization telemetry.
            if ".invalid-" in item.name:
                continue

            obj = load_json(item)

            if obj is not None:
                records.append(obj)

        return records

    manifest = load_json(base / "manifest.json") or {}
    requests = load_directory(base / "requests")
    approvals = load_directory(base / "approvals")
    receipts = load_directory(base / "receipts")

    audit_path = base / "audit" / "events-v2.jsonl"
    audit_records = []

    if audit_path.exists():
        for line in audit_path.read_text().splitlines():
            if not line.strip():
                continue
            try:
                audit_records.append(json.loads(line))
            except Exception:
                audit_records.append({
                    "error": "invalid-audit-record"
                })

    audit_summary = {
        "records": len(audit_records),
        "head_hash": (
            audit_records[-1].get("record_hash")
            if audit_records else None
        ),
        "tamper_evident": True,
        "cryptographically_signed": False,
    }

    pending = sum(
        1 for item in requests
        if item.get("status") == "pending-human-authorization"
    )

    approved = sum(
        1 for item in approvals
        if (
            item.get("status") == "approved"
            and item.get("human_authorized") is True
        )
    )

    return {
        "schema": "daemon.phoenix.authorization-api.v2",
        "mode": "read-only",
        "manifest": manifest,
        "counts": {
            "requests": len(requests),
            "pending_requests": pending,
            "approvals": len(approvals),
            "human_approvals": approved,
            "receipts": len(receipts),
        },
        "requests": requests,
        "approvals": approvals,
        "receipts": receipts,
        "audit_chain": audit_summary,

        "execution_allowed": False,
        "automatic_execution_allowed": False,
        "automatic_decision_change_allowed": False,
        "automatic_world_mutation_allowed": False,
        "automatic_hypothesis_promotion_allowed": False,
        "api_mutation_allowed": False,
        "human_authorization_required": True,

        "timestamp": now(),
    }


NEXT_UI_FILES = {
    '/next/assurance.js': ('assurance.js','text/javascript; charset=utf-8'),
    '/next/assurance.css': ('assurance.css','text/css; charset=utf-8'),
    '/next/investigation.js': ('investigation.js', 'text/javascript; charset=utf-8'),
    '/next/environment.js': ('environment.js', 'text/javascript; charset=utf-8'),
    '/next/environment.css': ('environment.css', 'text/css; charset=utf-8'),
    '/next/': ('index.html', 'text/html; charset=utf-8'),
    '/next/index.html': ('index.html', 'text/html; charset=utf-8'),
    '/next/command.css': ('command.css', 'text/css; charset=utf-8'),
    '/next/command.js': ('command.js', 'text/javascript; charset=utf-8'),
    '/next/api.js': ('api.js', 'text/javascript; charset=utf-8'),
}

class Handler(BaseHTTPRequestHandler):

    server_version = "PHOENIX-API/0.2"

    def request_origin(self):
        return ('https://' if isinstance(self.connection, ssl.SSLSocket) else 'http://') + self.headers.get('Host', '')

    def security_event(self, action, outcome, message):
        print(json.dumps({"timestamp":now(),"service":"Phoenix","event_action":action,"event_outcome":outcome,"source_ip":self.client_address[0],"username":"admin","message":message}),flush=True)

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        self.send_header('Referrer-Policy', 'no-referrer')
        super().end_headers()

    def access(self, mutation=False):
        path = urlparse(self.path).path
        secure = isinstance(self.connection, ssl.SSLSocket)
        internal = self.client_address[0] in ('127.0.0.1', '::1')
        try:
            host = urlparse('//'+self.headers.get('Host', '')).hostname
            allowed = {'192.168.80.23', '127.0.0.1', 'localhost', 'phoenix', 'phoenix.daemon.home.arpa', 'ctrl-01', 'ctrl-01.daemon.home.arpa', 'daemon-ctrl-01', 'daemon-ctrl-01.daemon.home.arpa'}
            if os.environ.get('PHOENIX_ALLOWED_HOSTS'):allowed={v.strip().lower() for v in os.environ['PHOENIX_ALLOWED_HOSTS'].split(',') if v.strip()}
            if host not in allowed: raise ValueError()
        except ValueError:
            self.send_json({'error':'Unrecognized Phoenix address'}, 421)
            return False
        if DEPLOYMENT_MODE == 'read_only' and (mutation and path not in ('/api/v1/login','/api/v1/logout') or path.startswith(('/api/v1/console/','/api/v1/terminal/')) or path in ('/api/v1/ssh-launcher','/console','/terminal')):
            self.send_json({'error':'Operations are disabled in this read-only deployment'},403)
            return False
        if not secure:
            if not mutation and internal and path.startswith('/api/') and not path.startswith('/api/v1/console/'):
                return True
            if mutation:
                self.send_json({'error':'HTTPS is required'}, 403)
            else:
                self.send_response(308)
                self.send_header('Location', 'https://'+self.headers.get('Host')+self.path)
                self.send_header('Content-Length', '0')
                self.end_headers()
            return False
        if mutation:
            if self.headers.get('X-Phoenix-Operation') != '1' or self.headers.get('Origin') not in (None, self.request_origin()):
                self.send_json({'error':'Invalid request origin'}, 403)
                return False
            if path in ('/api/v1/login','/api/v1/logout'):
                try:
                    if path.endswith('/logout'):
                        signed = session_auth.authenticated(self.headers)
                        cookie = session_auth.logout(self.headers)
                        if signed: self.security_event('logout','success','Phoenix operator admin signed out; this session is revoked.')
                    else:
                        size = int(self.headers.get('Content-Length', '0'))
                        if not 2 <= size <= 2048: raise ValueError('Invalid login size')
                        cookie = session_auth.login(json.loads(self.rfile.read(size)), self.client_address[0])
                        self.security_event('login','success','Phoenix operator admin signed in over HTTPS.')
                    self.send_json({'authenticated':path.endswith('/login'),'username':'admin' if path.endswith('/login') else None}, cookie=cookie)
                except PermissionError as exc:
                    self.security_event('login','failure','Phoenix sign-in rejected: incorrect credentials or login rate limit.')
                    self.send_json({'error':str(exc)}, 401)
                except (ValueError, TypeError) as exc:
                    self.send_json({'error':'Invalid login request'}, 400)
                return False
        elif path == '/api/v1/session':
            active = session_auth.authenticated(self.headers)
            self.send_json({'authenticated':active,'username':'admin' if active else None,'deployment_mode':DEPLOYMENT_MODE,'actions_enabled':DEPLOYMENT_MODE=='full'})
            return False
        public = not mutation and (path in ('/', '/index.html', '/next', '/legacy', '/legacy/', '/legacy.html') or path in NEXT_UI_FILES or path.startswith('/assets/'))
        if not public and not session_auth.authenticated(self.headers):
            if path in ('/console','/terminal','/legacy'):
                self.send_response(303)
                self.send_header('Location','/?return='+quote(self.path,safe=''))
                self.send_header('Content-Length','0')
                self.end_headers()
            else:
                self.send_json({'error':'Sign in to Phoenix to continue'}, 401)
            return False
        return True


    def log_message(self, fmt, *args):
        # Keep API traffic out of stderr/system logs unless explicitly needed.
        return

    def gzip_accepted(self):
        for item in self.headers.get('Accept-Encoding', '').lower().split(','):
            parts = [p.strip() for p in item.split(';')]
            if parts[0] != 'gzip':
                continue
            try:
                return all(float(p.split('=', 1)[1]) > 0 for p in parts[1:] if p.startswith('q='))
            except ValueError:
                return False
        return False

    def send_json(self, payload, status=200, cookie=None):
        body = json.dumps(payload, separators=(',', ':'), sort_keys=True, default=str).encode('utf-8')
        compressed = self.command == 'GET' and status == 200 and not cookie and len(body) >= 2048 and self.gzip_accepted()
        if compressed:
            body = gzip.compress(body, compresslevel=1, mtime=0)
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Vary', 'Accept-Encoding')
        if compressed:
            self.send_header('Content-Encoding', 'gzip')
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(body)

    def serve_ui(self):
        path = Path(os.environ.get("PHOENIX_UI_PATH", "/opt/daemon/phoenix/web/index.html"))

        try:
            body = path.read_bytes()
        except FileNotFoundError:
            self.send_json({
                "error": "ui_not_found",
                "timestamp": now()
            }, 404)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_next(self, path):
        if path == '/next':
            self.send_response(308)
            self.send_header('Location', '/next/')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return True
        entry = NEXT_UI_FILES.get(path)
        if entry is None:
            return False
        filename, content_type = entry
        try:
            body = (Path('/opt/daemon/phoenix-next/web') / filename).read_bytes()
        except OSError:
            self.send_json({'error': 'Replacement preview unavailable'}, 503)
            return True
        # Revalidate public code/style assets; never cache protected API data.
        cacheable = filename.endswith(('.js', '.css'))
        compressed = len(body) >= 2048 and self.gzip_accepted()
        etag = '"' + hashlib.sha256(body).hexdigest() + ('-gzip' if compressed else '-identity') + '"'
        if cacheable and self.headers.get('If-None-Match') == etag:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.send_header('Cache-Control', 'private, no-cache')
            self.send_header('Vary', 'Accept-Encoding')
            self.end_headers()
            return True
        if compressed:
            body = gzip.compress(body, compresslevel=1, mtime=0)
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'private, no-cache' if cacheable else 'no-store')
        self.send_header('Vary', 'Accept-Encoding')
        if cacheable:
            self.send_header('ETag', etag)
        if compressed:
            self.send_header('Content-Encoding', 'gzip')
        self.end_headers()
        self.wfile.write(body)
        return True

    def do_GET(self):
        if not self.access(): return
        import tools_api
        if tools_api.route(self): return
        import proton_api
        if proton_api.route(self): return
        import exercise_api
        if exercise_api.route(self): return
        import soc_api
        if soc_api.route(self): return
        if self.serve_next(urlparse(self.path).path): return
        if guest_console.route(self):
            return
        operation_path = urlparse(self.path).path
        if operation_path == '/api/v1/security/cases' or operation_path.startswith('/api/v1/security/cases/'):
            import environment_api
            try:
                ident = operation_path[len('/api/v1/security/cases/'):] if operation_path.startswith('/api/v1/security/cases/') else None
                self.send_json(environment_api.cases(ident))
            except ValueError:
                self.send_json({'error':'Invalid investigation identifier'},400)
            return
        if operation_path in ('/api/v1/functional-health','/api/v1/restore-assurance'):
            import time
            name='functional-health-current.json' if operation_path.endswith('functional-health') else 'restore-assurance-current.json'
            data=read_json(PHOENIX_STATE / name,{'available':False,'checks':[],'profiles':[]})
            data['stale']=observation_stale(data,360 if name.startswith('functional') else 180,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/environment':
            import environment_api
            self.send_json(environment_api.payload())
            return
        if operation_path == '/api/v1/events/archive':
            try:
                query = parse_qs(urlparse(self.path).query)
                offset = int(query.get('offset', ['0'])[0])
                limit = int(query.get('limit', ['25'])[0])
                ceiling_text = query.get('ceiling', [None])[0]
                ceiling = int(ceiling_text) if ceiling_text is not None else None
                if offset < 0 or offset > 1_000_000 or limit < 1 or limit > 100 or (ceiling is not None and (ceiling < 0 or ceiling > 1_000_000)):
                    raise ValueError('Invalid event archive page')
                self.send_json(event_archive(offset, limit, ceiling))
            except (ValueError, TypeError):
                self.send_json({'error': 'Invalid event archive page'}, 400)
            return
        if operation_path == '/api/v1/security/alert-detail':
            try:
                import alert_details
                self.send_json(alert_details.detail(parse_qs(urlparse(self.path).query).get('pattern_id',[''])[0]))
            except ValueError as exc:self.send_json({'error':str(exc)},400)
            return
        if operation_path in ('/api/v1/arrakis','/api/v1/security/deep-status'):
            import alert_details
            name='arrakis-current.json' if operation_path.endswith('arrakis') else 'argus-deep-current.json'
            data=read_json(PHOENIX_STATE / name, {'available':False})
            if name=='argus-deep-current.json':data={k:v for k,v in data.items() if k!='events'};data['coverage']=read_json(PHOENIX_STATE / 'feed-coverage-current.json', {'available':False})
            self.send_json(alert_details.redact(data))
            return
        if operation_path == '/api/v1/proton-egress':
            import time
            data=read_json(PHOENIX_STATE / 'proton-egress-current.json', {'status':'unavailable','proton_reachable':False,'media_acquisition':'paused'})
            data['stale'] = observation_stale(data,45,time.time())
            if data['stale']:
                data['status']='unavailable';data['proton_reachable']=False;data['media_acquisition']='paused'
            self.send_json(data)
            return
        if operation_path in ('/api/v1/cerberus','/api/v1/security/infrastructure'):
            import alert_details, time
            name='cerberus-current.json' if operation_path.endswith('cerberus') else 'infrastructure-security-current.json'
            data=read_json(PHOENIX_STATE / name, {'available':False})
            if name=='infrastructure-security-current.json':data['freshness_watchdog']=read_json(PHOENIX_STATE / 'coverage-freshness-current.json', {'available':False})
            data['stale'] = observation_stale(data,180,time.time())
            self.send_json(alert_details.redact(data))
            return
        if operation_path == '/api/v1/security/improvements':
            import alert_details
            self.send_json(alert_details.redact(read_json(PHOENIX_STATE / 'security-improvements-current.json', {'available': False})))
            return
        if operation_path == '/api/v1/media/pipeline':
            import time
            data = read_json(PHOENIX_STATE / 'media-pipeline-current.json', {'available':False})
            from site_bindings import media_payload
            data = media_payload(data)
            data['stale'] = observation_stale(data,300,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/media-automation':
            data = read_json(PHOENIX_STATE / 'media-automation-current.json', {'available': False})
            import time
            data['stale'] = observation_stale(data,600,time.time())
            self.send_json(data)
            return
        if operation_path in ('/api/v1/services', '/api/v1/plex/usage'):
            import time
            filename = 'services-current.json' if operation_path.endswith('services') else 'plex-usage-current.json'
            data = read_json(PHOENIX_STATE / filename, {'available': False})
            data['stale'] = observation_stale(data,600 if filename.startswith('services') else 120,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/caladan/network':
            import time
            data = read_json(PHOENIX_STATE / 'caladan-network-current.json', {'available': False})
            data['stale'] = observation_stale(data,180,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/shodan':
            import shodan_lookup
            self.send_json(shodan_lookup.status())
            return
        if operation_path == '/api/v1/bandwidth/activity':
            import time
            data = read_json(PHOENIX_STATE / 'bandwidth-activity-current.json', {'available': False})
            data['stale'] = observation_stale(data,180,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/bandwidth':
            import time
            data = read_json(PHOENIX_STATE / 'bandwidth-current.json', {'available': False})
            data['stale'] = observation_stale(data,180,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/plex':
            data = read_json(PHOENIX_STATE / 'plex-current.json', {'available': False})
            import time
            data['stale'] = observation_stale(data,600,time.time())
            self.send_json(data)
            return
        if operation_path == '/api/v1/scanner':
            import alert_details
            self.send_json(alert_details.redact(read_json(PHOENIX_STATE / 'scanner-current.json', {'available':False})))
            return
        if operation_path == '/api/v1/traffic':
            import traffic
            self.send_json(traffic.read())
            return
        if operation_path == '/api/v1/reminders':
            import reminders
            self.send_json(reminders.read())
            return
        if operation_path == '/api/v1/lab-security':
            import alert_details
            self.send_json(alert_details.redact(read_json(PHOENIX_STATE / 'lab-security-current.json', {'available': False, 'platform': {'status': 'unavailable'}, 'alerts': []})))
            return
        if operation_path == '/api/v1/enterprise-record':
            try:
                record = (BASE / 'docs/project-daemon/PROJECT-DAEMON-ENTERPRISE-RECORD.md').read_text()
            except OSError:
                self.send_json({'available': False, 'documents': {}, 'completed_records': 0})
                return
            self.send_json({'available': True, 'documents': {'enterprise_record': record}, 'completed_records': sum(line.startswith('### E') for line in record.splitlines())})
            return
        if operation_path == '/api/v1/project-record':
            docs = {}
            for key, filename in {'work_record': 'PROJECT-DAEMON-WORK-RECORD.md', 'replication': 'PROJECT-DAEMON-REPLICATION.md'}.items():
                try:
                    docs[key] = (BASE / 'docs/project-daemon' / filename).read_text()
                except OSError:
                    docs[key] = 'Documentation unavailable'
            self.send_json({'available': True, 'external_work_tab_updated': False, 'documents': docs})
            return
        if operation_path == '/api/v1/labs':
            data = read_json(PHOENIX_STATE / 'labs-current.json', {'available': False, 'guests': []})
            data['policy'] = read_json(PHOENIX_STATE / 'lab-policy.json', {'enabled': False})
            data['reconciliation'] = read_json(PHOENIX_STATE / 'lab-reconciliation.json', {})
            self.send_json(data)
            return
        if operation_path == '/api/v1/lab-recovery':
            import lab_recovery
            self.send_json(lab_recovery.read())
            return
        if operation_path == '/api/v1/operations':
            catalog=operations.catalog(DEPLOYMENT_MODE=='full')
            if DEPLOYMENT_MODE=='read_only':
                for action in catalog.get('actions',[]):action.update(available=False,unavailable_reason='Read-only deployment')
            self.send_json({**catalog, **operations.jobs()})
            return
        if operation_path in {'/assets/phoenix-hero-v3.png', '/assets/phoenix-emblem-v4.png'}:
            body = (Path('/opt/daemon/phoenix/web/assets') / operation_path.rsplit('/', 1)[-1]).read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'image/png')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'public, max-age=86400')
            self.end_headers()
            self.wfile.write(body)
            return
        if operation_path == '/api/v1/ssh-launcher':
            try:
                query = parse_qs(urlparse(self.path).query)
                vmid = int(query.get('vmid', ['0'])[0])
                platform = query.get('platform', [''])[0]
                body, filename = guest_terminal.launcher(vmid, platform)
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Disposition', 'attachment; filename="' + filename + '"')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)
            except (ValueError, OSError, subprocess.TimeoutExpired):
                self.send_json({'error': 'SSH launcher unavailable'}, 400)
            return
        if operation_path == '/terminal':
            body = Path('/opt/daemon/phoenix/web/terminal.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if operation_path in {'/legacy', '/legacy/', '/legacy.html'}:
            # Retired entry points retain browser fragments for the new router.
            self.send_response(308)
            self.send_header('Location', '/')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        # PHOENIX_PHASE4J_TRANSACTION_OBSERVABILITY
        if self.path.split('?',1)[0] in (
            '/api/v1/transaction-health',
            '/api/v1/operator-attention',
            '/api/v1/startup-reconciliation',
        ):
            _p4j_path = self.path.split('?',1)[0]
            _p4j_files = {
                '/api/v1/transaction-health': '/opt/daemon/state/phoenix-v2-phase4/transaction-health.json',
                '/api/v1/operator-attention': '/opt/daemon/state/phoenix-v2-phase4/operator-attention.json',
                '/api/v1/startup-reconciliation': '/opt/daemon/state/phoenix-v2-phase4/startup-reconciliation.json',
            }
            try:
                with open(_p4j_files[_p4j_path], 'rb') as _p4j_f:
                    _p4j_payload = _p4j_f.read()
                json.loads(_p4j_payload.decode('utf-8'))
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(_p4j_payload)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(_p4j_payload)
            except Exception:
                _p4j_payload = b'{"error":"observability-unavailable"}'
                self.send_response(503)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(_p4j_payload)))
                self.end_headers()
                self.wfile.write(_p4j_payload)
            return
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self.serve_ui()
            return

        routes = {
            "/api/v1/health": health,
            "/api/v1/world": world,
            "/api/v1/inventory": inventory,
            "/api/v1/situations": situations,
            "/api/v1/events": events,
            "/api/v1/decisions": decisions,
            "/api/v1/security/impact": security_impact,
            "/api/v1/security/situations": security_situations,
            "/api/v1/security/patterns": security_patterns,
            "/api/v1/security/pattern-reasoning": security_pattern_reasoning,
            "/api/v1/security/trends": security_pattern_trends,
            "/api/v1/security/integrity": security_pipeline_integrity,
            "/api/v1/security/confidence": security_confidence,
            "/api/v1/security/corroboration": security_corroboration,
            "/api/v1/security/attention": security_attention,
            "/api/v1/security/synthesis": security_synthesis,
        "/api/v1/security/brief": security_operator_brief,
        "/api/v1/security/delta": security_intelligence_delta,
        "/api/v1/security/timeline": security_intelligence_timeline,
        "/api/v1/security/baseline": security_temporal_baseline,
        "/api/v1/security/provenance": security_provenance,
        "/api/v1/security/cases": security_case_workspace,
        "/api/v1/security/evidence": security_evidence_explorer,
        "/api/v1/security/correlation": security_correlation,
        "/api/v1/security/sequence": security_sequence,
        "/api/v1/range/ground-truth": range_ground_truth,
            "/api/v1/security/proposals": security_proposals,
            "/api/v1/recovery": recovery,
            "/api/v1/pki": pki,
            "/api/v1/state": state,
            "/api/v1/experiments": experiments,
            "/api/v1/experiments/findings": experiment_findings,
            "/api/v1/authorization": authorization_v2,
        }

        handler = routes.get(path)

        if handler is None:
            self.send_json({
                "error": "not_found",
                "path": path,
                "timestamp": now(),
            }, 404)
            return

        try:
            self.send_json(handler())
        except Exception as exc:
            self.send_json({
                "error": "internal_error",
                "message": str(exc),
                "timestamp": now(),
            }, 500)

    def do_POST(self):
        if not self.access(mutation=True): return
        import tools_api
        if tools_api.route(self,post=True): return
        import proton_api
        if proton_api.route(self, post=True): return
        import exercise_api
        if exercise_api.route(self, post=True): return
        import soc_api
        if soc_api.route(self, post=True): return
        if urlparse(self.path).path == '/api/v1/media/staging-action':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 2 <= size <= 80: raise ValueError('Invalid staging request')
                payload = json.loads(self.rfile.read(size))
                if not isinstance(payload, dict) or set(payload) != {'action'} or payload['action'] not in ('cleanup', 'recover', 'verify'): raise ValueError('Invalid staging action')
                import staging_client
                result = staging_client.request(payload['action'])
                self.security_event('staging_'+payload['action'], 'accepted', 'Operator requested a fixed media staging worker.')
                self.send_json(result, 202)
            except (ValueError, TypeError):
                self.send_json({'error':'Invalid request, recent action, or worker already running.'}, 409)
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                self.send_json({'error':'Media staging worker is unavailable. Review host health.'}, 503)
            return
        if urlparse(self.path).path == '/api/v1/media/encrypted-cleanup':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size != 2 or self.rfile.read(size) != b'{}':
                    raise ValueError('Invalid cleanup request')
                import staging_client
                result = staging_client.request('encrypted')
                self.security_event('encrypted_archive_cleanup', 'accepted', 'Operator started the fixed downloader cleanup service.')
                self.send_json(result, 202)
            except (ValueError, TypeError) as exc:
                self.security_event('encrypted_archive_cleanup', 'rejected', 'Manual cleanup request failed validation or is already running.')
                self.send_json({'error': str(exc)}, 409)
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                self.security_event('encrypted_archive_cleanup', 'failure', 'Downloader cleanup service could not be started.')
                self.send_json({'error': 'Downloader cleanup service is unavailable. Review the service and try again.'}, 503)
            return
        if urlparse(self.path).path == '/api/v1/shodan/lookup':
            try:
                origin=self.headers.get('Origin')
                if self.headers.get('X-Phoenix-Operation')!='1' or (origin is not None and origin!=self.request_origin()):raise PermissionError('Invalid request origin')
                size=int(self.headers.get('Content-Length','0'))
                if not 1<=size<=256:raise ValueError('Invalid request size')
                payload=json.loads(self.rfile.read(size))
                if not isinstance(payload,dict) or not isinstance(payload.get('ip'),str):raise ValueError('Enter a public IP address.')
                import shodan_lookup
                self.send_json(shodan_lookup.lookup(payload['ip'].strip()))
            except PermissionError:self.send_json({'available':False,'error':'Invalid request origin'},403)
            except (ValueError,TypeError):self.send_json({'available':False,'error':'Enter a valid public unicast IP address.'})
            return
        if urlparse(self.path).path == "/api/v1/console/session":
            guest_console.create(self)
            return
        if urlparse(self.path).path == '/api/v1/traffic':
            try:
                origin=self.headers.get('Origin');expected=self.request_origin()
                if self.headers.get('X-Phoenix-Operation')!='1' or (origin is not None and origin!=expected):raise PermissionError('Invalid request origin')
                size=int(self.headers.get('Content-Length','0'))
                if size<1 or size>1024:raise ValueError('Invalid request size')
                import traffic
                self.send_json(traffic.submit(json.loads(self.rfile.read(size))),202)
            except PermissionError as exc:self.send_json({'error':str(exc)},403)
            except (ValueError,TypeError) as exc:self.send_json({'error':str(exc)},400)
            return
        if urlparse(self.path).path == '/api/v1/reminders':
            try:
                origin=self.headers.get('Origin');expected=self.request_origin()
                if self.headers.get('X-Phoenix-Operation')!='1' or (origin is not None and origin!=expected):raise PermissionError('Invalid request origin')
                size=int(self.headers.get('Content-Length','0'))
                if not 2<=size<=8192:raise ValueError('Invalid reminder size')
                import reminders
                payload=json.loads(self.rfile.read(size))
                if isinstance(payload,dict) and payload.get('action') in {'update','complete','reopen'} and not isinstance(payload.get('expected_updated_at'),str):
                    raise ValueError('Refresh the task before saving; its current version is required.')
                self.send_json(reminders.submit(payload),201)
            except PermissionError as exc:self.send_json({'error':str(exc)},403)
            except (ValueError,TypeError) as exc:self.send_json({'error':str(exc)},400)
            return
        if urlparse(self.path).path in {'/api/v1/terminal', '/api/v1/ssh-target'}:
            try:
                if self.headers.get('X-Phoenix-Operation') != '1' or self.headers.get('Origin', self.request_origin()) != self.request_origin():
                    raise PermissionError('Invalid request origin')
                size = int(self.headers.get('Content-Length', '0'))
                if not 2 <= size <= 8192: raise ValueError('Invalid terminal request size')
                payload = json.loads(self.rfile.read(size))
                self.send_json(guest_terminal.connection(payload) if urlparse(self.path).path.endswith('/ssh-target') else guest_terminal.request(payload))
            except PermissionError as exc:
                self.send_json({'error': str(exc)}, 403)
            except (ValueError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
                self.send_json({'error': 'Guest command unavailable' if not isinstance(exc, ValueError) else str(exc)}, 400)
            return
        if urlparse(self.path).path == '/api/v1/operations':
            attribution = operation_audit.context(self.client_address[0])
            payload = None
            def audit(outcome, job_id=None, reason=None):
                print(json.dumps(operation_audit.event(payload, attribution, outcome, operations.ACTIONS, job_id, reason)), flush=True)
            origin = self.headers.get('Origin')
            expected = self.request_origin()
            if self.headers.get('X-Phoenix-Operation') != '1' or (origin is not None and origin != expected):
                audit('rejected', reason='invalid_origin')
                self.send_json({'error': 'invalid_operation_origin'}, 403)
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size < 2 or size > 1024:
                    raise ValueError('Invalid operation payload size')
                payload = json.loads(self.rfile.read(size))
                job = operations.submit(payload, True, request_context=attribution)
                audit('accepted', job_id=job['id'])
                self.send_json(job, 202)
            except PermissionError as exc:
                audit('rejected', reason='authorization_denied')
                self.send_json({'error': str(exc)}, 403)
            except (ValueError, TypeError) as exc:
                audit('rejected', reason='validation_rejected')
                self.send_json({'error': str(exc)}, 400)
            return
        # Explicitly refuse mutations in API v0.1.
        self.send_json({
            "error": "execution_disabled",
            "message": "PHOENIX API v0.1 is read-only.",
            "execution_enabled": False,
            "execution_allowed": False,
            "timestamp": now(),
        }, 403)


def main():
    server = SecureServer((HOST, PORT), Handler)

    print(
        f"PHOENIX API listening on https://{HOST}:{PORT}",
        flush=True
    )

    server.serve_forever()


if __name__ == "__main__":
    main()
