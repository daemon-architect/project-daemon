# Phoenix bounded scanner: implementation and operating guide

Recovered deployed source on 2026-10-24: API, target catalogue, scan worker, service diagnostics, evidence correlation and engine maintenance. Fifteen offline boundary/parser tests pass. This collection did not execute a scan, download an artifact or change production.

```mermaid
flowchart LR
 I[Inventory and registered services] --> C[Root catalogue adapter]
 C --> A[Authenticated tools API]
 A --> Q[Bounded queue]
 Q --> P[Systemd path trigger]
 P --> W[Unprivileged worker]
 W --> N[Nmap or fixed maintained engine]
 N --> R[Bounded result and audit]
 R --> E[Exact-address evidence correlation]
 E --> UI[Phoenix drilldown]
 M[Separate maintenance timers] --> DB[Database templates and SBOMs]
 DB --> N
```

## Files and actual roles

| Files | Purpose | Inputs/dependencies |
|---|---|---|
| `tools_api.py` | `/tools/` UI delivery and `/api/v1/tools` catalogue, run, cancel and result routes | Main server authentication/mutation guards; `core`, `engines`, `evidence`; existing `index.html` |
| `catalog_worker.py`, `core.py` | Publish minimal inventory; resolve approved target selections; construct Nmap argv; parse bounded XML | `inventory-current.json`, `services-catalog.json`, local `policy.json` |
| `worker.py` | Revalidate queued requests, run one bounded job, honor cancellation, retain receipts | `phoenix-tools.path`, fixed binaries, writable state directories |
| `diagnostics.py` | Registered endpoint DNS/route/TCP/TLS/HTTP checks | System CA plus optional local root CA; pinned registered address |
| `engines.py` | Fixed Nuclei and Trivy commands, bounded projections and provenance | Approved templates, local vulnerability database, artifact registry |
| `evidence.py` | Associate results with registered devices/services and sampled Wazuh evidence | Exact address matching; current infrastructure-security evidence |
| `maintain_templates.py` | Review and refresh three signed TLS templates | PyYAML, publisher source, installed signature-verifying Nuclei |
| `refresh_artifacts.py` | Refresh approved immutable image SBOMs without running images | Digest-pinned approved image references and Trivy |

The core module's older opening docstring says no NSE; actual current profiles include three fixed NSE checks. The executable allowlist and guide below are authoritative for this recovered version. No arbitrary user-supplied flags or scripts are accepted.

## Scope and profiles

Targets come from configured private /24-or-smaller networks within 192.168.0.0/16 and current inventory. Stopped guests and templates are excluded. Registered service/topology addresses can supplement guest observations; configured addresses are not proof of reachability. Inventory must be available and no older than 600 seconds, and future inventory is rejected. Disabled/unknown targets and cross-environment selections fail closed.

Profiles cover discovery; common, web, administration and data ports; expanded TCP; light service identification; three NSE checks; fixed TLS templates; approved artifact assessment; and registered service diagnostics. Selection is capped at 64 addresses. Expanded/service/NSE profiles require one device. NSE checks are smb-vuln-ms17-010, ssl-poodle and ssl-ccs-injection on fixed ports. Nmap uses unprivileged connect probes, no DNS, at most 25 probes/second and one retry. Source contains exact argv; the worker records it for non-diagnostic jobs.

Nuclei uses only deprecated-tls, expired-ssl and weak-cipher-suites, signed-template enforcement, disabled automatic template updates, disabled interaction callbacks, no redirects, concurrency one and rate two. Trivy assesses registered local SBOM/rootfs artifacts with network database updates disabled during assessment; it rejects a database older than 24 hours. No identified packages is incomplete, not clean. Neither engine automatically patches anything.

## Queue, cancellation, results and diagnostics

API bodies are capped at 4096 bytes; the queue at four jobs. The worker takes one job under a lock, rejects requests older than fifteen minutes, re-resolves targets and verifies service/artifact configuration is unchanged. Interrupted running work requires explicit resubmission. It runs with no shell, new process group and fixed argv. Deadline is 180 seconds, or 25 for diagnostics. Cancellation/deadline sends TERM then KILL after five seconds if necessary. Raw scratch output and cancellation markers are removed after processing. Results retain at most 200 files or thirty days; the audit rotates at 4 MiB into one previous file.

Diagnostics connect to the registered address even if DNS differs. They verify certificate chain/hostname, send only HEAD to the root path, collect no credentials or response bodies, and follow no redirects. HTTP 401/403 means a listener responded with an authorization requirement; it does not validate login. HEAD-unsupported is unknown, not success. The result reflects the controller's path, not a phone/WireGuard/browser path.

Port differences compare prior completed receipts for the same request/address set and can reflect filtering or transient availability. Exposure changes older than 24 hours are historical. Wazuh correlation uses exact addresses and a bounded current sample; it is not causal attribution. DNS/connection/firewall event correlation is not attached by this bundle. No scan result proves a device is vulnerability-free.

## Actual schedule and resource configuration

| Owner | Schedule / trigger | Meaning |
|---|---|---|
| Minimal target catalogue | Every 60 seconds, after a 20-second boot delay | Read-only inventory publication |
| Scan worker | Pending request path activation | Executes authorized queued work |
| Worker timer | Five minutes after boot, then daily after inactivity | Receipt retention / pending queue handling; does not invent scan targets |
| Template maintenance | Every six hours, ten minutes after boot | Structural and publisher-signature review of three TLS templates |
| Vulnerability database | Every six hours, five minutes after boot | Database refresh separate from scan worker |
| Approved artifact SBOM | Daily 04:35 with up to five minutes jitter | Image inventory refresh; no container execution |

All six recovered path/timer owners were enabled and active at inspection. This verifies activation, not each last job's success or complete Enterprise scan coverage. A separate passive Enterprise package assessment service also consumes this database; it is not the interactive scanner.

The worker is `phoenix-scanner:phoenix-web`, no capabilities, strict filesystem protection and explicitly limited LAN destinations. The effective override is **1 GiB memory, 50% CPU, 128 tasks** (not the smaller base-unit values). Units and drop-ins preserve their relative paths under `units/`. The catalogue runs with private networking and reads local inputs. Maintenance services have separate capabilities/network access and require their own review.

## Reconstruction

Current Nmap package: 7.95+dfsg-3. Installed Nuclei/Trivy hashes and exact directory ownership are in `verification.json`; binary version/provenance packages and engine binaries are not bundled here. Python standard library plus PyYAML are required. Do not download arbitrary replacement binaries merely to make the worker start.

The examples deliberately enable no targets or artifacts. Configure `policy.json` and `artifacts.json` only from the approved local inventory. Required external inputs: current inventory/service schemas, complete scanner HTML UI, reviewed engine artifacts/signatures, approved templates/provenance, CA trust, SBOM registry/material, database and existing Phoenix access integration. These are not replaced by the example files.

With matching prerequisites and checkpointed prior files, source destinations are `/opt/daemon/phoenix-tools/` for scanner modules and `/opt/daemon/phoenix/api/tools_api.py` for the API module. Preserve existing `phoenix-scanner`/`phoenix-web` identities. Reproduce the directory modes from the receipt; requests/cancel are group-writable, results/scratch are not. Review actual ACLs in addition to mode bits before activating a rebuilt worker.

```sh
python3 -m unittest -v test_scanner.py
python3 -m py_compile core.py engines.py evidence.py worker.py diagnostics.py tools_api.py
sudo systemctl daemon-reload
sudo systemctl show phoenix-tools.service -p User -p Group -p MemoryMax -p CPUQuotaPerSecUSec -p TasksMax
sudo systemctl is-active phoenix-tools.path phoenix-tools-catalog.timer
```

Install unit/drop-in files to their corresponding `/etc/systemd/system/` paths only after role policy, engine trust and filesystem prerequisites pass review. Do not enable the path trigger with an unreviewed existing inbox. Live acceptance should use a separately authorized single target; this recovery ran only synthetic tests. Stop on stale inventory, mismatched targets, absent trust/database, missing worker permissions or incomplete output. Do not open firewall paths automatically.

Rollback restores checkpointed code/configuration/units and performs daemon-reload. Disable the path trigger first if preventing new work; cancel or allow an active inspection to finish before changing engines/templates. Preserve dated result receipts. This source bundle materially improves reconstruction coverage but does not claim a full isolated Phoenix rebuild or new successful scan.

## Frontend dependency now recovered

The [actual R66 scanner interface](../phoenix-scanner-ui/README.md) is now published with offline and live acceptance. This resolves the missing scanner HTML source noted above. Engine acquisition/provenance and other full-environment inputs remain required.
