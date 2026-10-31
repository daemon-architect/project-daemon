"""Extracted deployed contract bodies; site addresses replaced by explicit placeholders.
Test input, not a complete server or standalone service. See source-index.json.
"""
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
        ("forge-01", "ADDRESS_PLACEHOLDER_2", "infrastructure"),
        ("arrakis", "ADDRESS_PLACEHOLDER_3", "storage"),
        ("argus-01", "ADDRESS_PLACEHOLDER_4", "security"),
        ("daemon-ca-issuing", "ADDRESS_PLACEHOLDER_5", "identity"),
        ("log-01", "ADDRESS_PLACEHOLDER_6", "observability"),
        ("daemon-mon-01", "ADDRESS_PLACEHOLDER_7", "observability"),
        ("daemon-ctrl-01", "ADDRESS_PLACEHOLDER_8", "control"),
        ("cerberus", "ADDRESS_PLACEHOLDER_1", "network"),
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
