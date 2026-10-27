# Verified Enterprise log delivery

System context: [log](../../docs/infrastructure/log.md) · [wazuh](../../docs/infrastructure/wazuh.md) · [argus](../../docs/infrastructure/argus.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Deployed October 23, 2026. The operator can distinguish a configured, running
agent from a test message that actually arrived in Security Onion. Existing
Phoenix **Security → Coverage → Evidence & gaps** shows the delivery result,
verification time, freshness policy and the limits of that evidence. The
existing coverage view consumes the expanded receipt; no new frontend release
or application restart was required.

## Accepted capabilities

- Three media guests now audit privilege transitions and kernel-module activity.
  Each harmless `kmod --version` probe produced a local audit event, Wazuh
  rule 120561 alert and indexed event. Manager-recorded latency was
  0.119–1.860 seconds; audit loss and backlog were zero at observation. A later
  post-check again found zero loss/backlog and all six named media application
  services active (`media-postcheck.json`).
- Sixteen Enterprise sources passed a one-time syslog-to-Security-Onion test
  with matching source identity. This includes the firewall, switch, two NAS
  systems, hypervisor, controller and application/security guests.
- Ten managed Linux systems submit one local test message every fifteen
  minutes using their existing five-minute coverage guard. The controller
  verifies arrival through its existing authorized management path. Successful
  evidence expires after thirty minutes. Native scheduled acceptance is dated
  in `scheduled-verification.json`; deployment checks are separate.
- Missing, stale, partially queried or incorrectly attributed evidence is not
  healthy. Cached success preserves the real verification time. A delivery
  failure never triggers a restart or changes the bounded agent-repair policy.

## Implementation

| Source | Purpose |
| --- | --- |
| `agent_guard.py` | Existing bounded Wazuh recovery plus a rate-limited local syslog canary; no network access added to its systemd sandbox. |
| `aggregate.py` | Collect ten native receipts, verify fresh markers, retain separate collection/delivery states and write Phoenix's protected state. |
| `delivery_query.py` | Run on Security Onion through existing SSH; one bounded read-only query against three relevant log streams. Return classified proof, never raw log messages. |
| `upgrade_guard_local.py` / `upgrade_collector_local.py` | Exact-fingerprint upgrade, validation, checkpoint and failure rollback used for this rollout. |
| `install_host.py` | Existing fresh-host guard installer; requires a previously enrolled Wazuh agent. Not a replacement OS/agent installer. |
| `audit_privilege.py` / `probe_audit_local.py` | Reviewed audit installation and harmless end-to-end probe. |
| `test_guard.py` / `test_delivery.py` | Recovery limits, source identity, partial failures, stale evidence, cache age and changed-marker acceptance. |

The guard still permits only three approved recovery attempts per day, at least
thirty minutes apart, and respects maintenance/masked-service overrides. Its
`AF_UNIX` restriction and `IPAddressDeny=any` remain intact. Existing Wazuh
configuration, firewall, routing, credentials and appliance services were not
changed for delivery automation. No new daemon or Python dependency was added.

## Evidence boundaries

The sixteen-source test proves arrival of a particular harmless event and its
source identity. Git and operations hosts were observed through the host-log
path; this does not assert a separately tested direct syslog/TLS path for them.
Appliances have one-time acceptance here, not new recurring probe installation.
The ten-host recurring probe tests an auth/syslog route, not every application,
DNS, connection, detection or encrypted transport. The Wazuh audit proof is a
different test and must not be inferred from the Security Onion syslog test.

The first search used unindexed `event.original`, causing partial queries. The
corrected implementation uses searchable `message` and only the relevant
streams. Security Onion's cluster was green; the query failure was not an
ingestion-outage diagnosis. Source event timestamps may have second precision,
so no transport-latency claim is derived from those timestamps.

See [operation, rebuild prerequisites and rollback](RUNBOOK.md). Earlier
seven-host audit acceptance remains dated in
[the initial component](../privilege-module-audit/README.md).
