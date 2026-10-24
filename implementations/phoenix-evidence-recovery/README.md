# Phoenix environment, investigations and Range APIs

Four actual deployed modules, re-read and matched against the protected recovery on 2026-10-24. This bundle explains the API boundary between collected evidence, operator drilldowns and queued Range exercises. Sixteen isolated tests pass. No production scans, exercises, resets or evidence downloads were executed.

```mermaid
flowchart LR
  C[Scheduled collectors] --> J[Local evidence JSON and SQLite]
  J --> E[Environment and recovery APIs]
  J --> D[Detection details and cases]
  E --> P[Authenticated Phoenix interface]
  D --> P
  P --> V[Exercise action validation]
  V --> Q[Bounded request inbox]
  Q --> W[Separate Range worker]
  W --> R[Run and result records]
  R --> P
```

## Routes and implementation

| Operator capability | HTTP path | Module and local input |
|---|---|---|
| Environment paths, dependencies and evidence health | `/api/v1/environment` | `environment_api.payload()`; `/var/lib/phoenix-model/current.json` |
| Investigation summaries and drilldown | `/api/v1/security/cases` and `/api/v1/security/cases/{id}` | `environment_api.cases()`; `/var/lib/phoenix-model/cases.json` |
| Detection evidence behind a pattern | `/api/v1/security/alert-detail?pattern_id=...` | `alert_details.detail()`; security patterns, ARGUS event index and deep evidence |
| Recovery group status | `/api/v1/lab-recovery` | `lab_recovery.read()`; `/opt/daemon/state/phoenix/lab-recovery-current.json` |
| Range exercise catalogue and recent runs | `/api/v1/exercises`, `/range-exercises/` | `exercise_api.route()`; `/opt/daemon/phoenix-exercises` and `/var/lib/phoenix-exercises` |
| Submit and inspect bounded exercise work | POST `/api/v1/exercises/actions`, GET `/api/v1/exercises/results/{id}` | Validated queue files and separate worker-produced results |

The main server invokes its access policy before these routes, including mutation protection before exercise POST dispatch. None of these modules independently provides browser authentication. See [recovered access policy](../phoenix-access-recovery/README.md).

## Freshness and uncertainty

The environment API performs no remote collection on a web request. It rejects missing/unreadable/oversized model input (500,000 bytes), marks a model older than 180 seconds or more than five seconds in the future stale, then demotes dependent sources/nodes/checks/paths to unknown when their evidence is unavailable. Source-specific maximum ages remain distinct from model age. Audit delivery uses 300 seconds; defense rows use 720 seconds. These are freshness thresholds, not verified collector schedules.

Cases are capped at 4 MiB, stale after 300 seconds, and source currency uses 600 seconds. IDs are exactly 24 lowercase hexadecimal characters. List responses omit alerts, context, next steps and interpretation; selected-case responses retain them. These readers expect the collector's schema: valid JSON with missing/wrong-shaped fields can still raise an exception. They are not complete schema validators.

Recovery state is stale after 180 seconds. Unlike the environment model, its current implementation does not reject future timestamps. The module's historical docstring mentions reset validation, but its actual functions only read state and locate a group; reset authorization is elsewhere. Missing state is unavailable, never evidence of a successful restore.

## Detection drilldown and redaction

Pattern IDs use `secpat-` plus sixteen lowercase hexadecimal characters. The module matches a pattern, collects at most 1000 referenced event IDs and queries the existing SQLite index read-only in batches of 250 using bound parameters. It then joins already-collected ARGUS enrichment. It does not start a security scan or fetch a new packet capture.

Output separates observed endpoints, source-attributed impacted assets, sensor action, explicit response action and event outcome. A matching rule is not proof of compromise. Original log excerpts are bounded to 16,384 characters when already present. Source-derived contexts and missing references remain visible rather than being invented.

The redaction helper removes sensitive key names, recognizable credential forms and matching values from locally held Range credential records. Those credential files are deployment-local and are not included. Tests explicitly inject synthetic values so no real secret files are read. This runtime redaction does not satisfy the outbound publication review by itself: it does not remove every possible secret format or all WAN/VPN addresses. Raw API results remain private until separately reviewed.

## Range execution boundary

The catalogue allowlist includes access, injection, logging, configuration, supply, crypto, design, authentication, integrity and exceptions. Start accepts only action and exercise. Other actions require a 32-character lowercase hexadecimal run ID. Request operations are record, search, login and probe, with a dictionary payload. The caller cannot add an arbitrary target field.

Actions include start/status/request/verify/remediate/reset/stop. POST bodies are bounded to 2048 bytes and the inbox to eight JSON files under a file lock. Accepted work returns 202 and an ID; this means queued, not executed or passed. Catalogue output includes up to thirty recent runs. Missing result files appear queued, which alone cannot distinguish pending work from a missing/expired result.

This implementation is an administrator pilot using ten native synthetic teaching fixtures; delegated learner accounts are not implemented. Fixture acceptance is separate from lab Wazuh relay evidence. The worker, catalogue, fixture assets, request-directory ownership and collector schedules are required external dependencies. Queue writes are not atomic rename/fsync transactions in this recovered version; no new durability or worker execution claims are made here.

## Rebuild and test

Prerequisites: Python 3 with SQLite support, existing authenticated Phoenix server, correct collector schemas, worker services and state ACLs. Source paths are listed in `verification.json`. Install these modules only into a checkpointed matching deployment; copying four modules does not produce a working Range or monitoring system.

```sh
python3 -m unittest -v test_evidence.py
python3 -m py_compile environment_api.py exercise_api.py lab_recovery.py alert_details.py
```

The sixteen synthetic-state checks cover source/model staleness, future-time tolerance, summary/detail separation, ID and action bounds, recovery age and explicit redaction inputs. They do not prove real collector delivery, actual exercise execution or all malformed-schema paths. Run no reset merely to demonstrate the interface.

Stop deployment if model schemas, expected databases, ACLs or workers are missing. Preserve the prior modules and use the established Phoenix API release procedure; rollback restores matching modules and restarts only the API if required. Source recovery itself required no production restart. Full collector/worker reconstruction, request durability improvements and isolated whole-application acceptance remain unfinished.
