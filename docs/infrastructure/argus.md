# Argus / Security Onion

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Argus is the Enterprise network-detection, search and Fleet platform. Phoenix exposes its operational evidence and supported investigation workflows. [Security overview](security.md), [RelayX capture transport](relayx.md), [Phoenix workbench](../showcase/security-workbench.md).

## November 4 controlled vendor maintenance

[Actual native command order, recovery boundaries, source-pinned acceptance reader, eight failure tests and genuine intermediate receipt](../../implementations/maintenance/security-onion-vendor-update/README.md). [The completed native vendor/application result](../../implementations/maintenance/security-onion-vendor-update/verification.json) verifies Security Onion 3.4.0 / Elasticsearch 9.4.8, a new completion timestamp, no resume marker, native readiness, fresh Zeek/Suricata indexing and all ten source-delivery checks. All eleven running virtual hosts represented by the workbench have online Fleet registration; older/stopped registrations and endpoint versions remain separate. Kernel activation is pending specific approval: current UEK 207, installed/default 208, verified boot prerequisites and native reboot advice 1. No reboot occurred after automatic approval review blocked the production restart. Read the [dated phase ledger](../runbooks/autonomy-phase-results-20261104.md) for scope and unfinished gates. This does not claim every source, sustained capture capacity, whole-appliance rebuilding or completed kernel activation/full maintenance acceptance.

## Platform and placement

The 24–25 October guest inventory records ARGUS-01 on Forge-01 with 16 vCPU and about 62.6 GiB configured memory, on a recorded Oracle Linux 9.8 Security Onion appliance base. Appliance release and base OS are separate versions. [Guest resource/OS evidence](../../implementations/proxmox/rebuild-inventory/GUESTS.md). These are allocations at collection, not dedicated physical cores or current available memory.

## Evidence arrives through three independent paths

| Path | Producer / transport | What acceptance must establish |
|---|---|---|
| Passive traffic | RelayX TAP/mirror → Forge-01 `nic1/vmbr1` → Argus capture interface | Actual packets, rules loaded, deltas in received/dropped packets and indexed detection; container running is insufficient |
| Forwarded host/appliance logs | Source → authenticated LOG receiver → indexing | Original source identity, expected parser/dataset, bounded event age and indexed receipt |
| Enterprise endpoints | Elastic Agent / Fleet policy | Inventory membership, matching online registration and recent host evidence separately |

Range/Sandbox are not silently part of the Enterprise Fleet rollout. Agentless appliances use named remote logging paths; an appliance IP in network evidence does not mean an Elastic Agent is installed. [Coverage decisions](security.md), [source-to-index proof](../../implementations/enterprise-delivery-proof/README.md).

## What the operator can do

Phoenix's Security Onion workbench provides coverage drilldowns, detection context, investigations, source provenance and bounded packet-export results. Its current evidence, request and audit paths are documented in [the workbench dossier](../showcase/security-workbench.md). An indicator should lead to the records behind it; counts alone are not a verdict.

The [investigation worker](../../automation/investigations/worker.py) performs bounded deterministic queries/correlation. [Recovered investigation API](../../implementations/phoenix-evidence-recovery/README.md) documents exact routes and queue/evidence boundaries. These mechanisms are deterministic automation, not an undocumented runtime language-model malware verdict.

## Packet evidence and CyberChef

The [published packet reader](../../automation/packet-evidence/packet_reader.py) validates a fixed request, time window and approved scope, matches bidirectional IPv4 tuples and optional ports, and bounds file reads, packets, time and output. [Its runbook and synthetic tests](../../automation/packet-evidence/README.md) distinguish the sanitized parser extraction from the wider deployed authentication/ownership/export-expiry boundary.

CyberChef is an analyst tool for the exported evidence; it does not decrypt TLS or support every capture format automatically. Retained PCAP is sensitive and is never included in Git. Do not start a console or capture merely to reproduce a screenshot. A request can legitimately return partial/no retained evidence and must preserve that limit.

## Detection health and performance

A benign scoped canary checks one known flow through the sensor and index; negative fixtures test boundaries. [Detection-path proof](security.md#detection-path-proof) explains the source/content/port/time match and limits. A passing canary cannot establish visibility for every VLAN.

The [independent-supervision record](../../implementations/monitoring/independent-supervision/README.md#capture-loss-investigation-and-tuning) reports genuine capture-stage loss under busy traffic. An AF_PACKET ring/pending-packet tuning trial did not improve the measured loss and was rolled back. Its installer is excluded from rebuild inputs. Keep the loss alerts; a quiet sample or successful engine start cannot replace sustained-capacity acceptance.

## Operations, recovery and source

Use Security Onion's native appliance mechanisms and the installed-version validation described in its component records. Host process state, packet counters, loaded rules, indexed events and disk retention are separate checks. [Coverage freshness](../reference/automation.md#coverage-freshness) can refresh allowlisted observations; it cannot authorize a sensor restart or invent an event.

Before an upgrade or storage operation, preserve native configuration and scoped recovery prerequisites, verify healthy indexing and disk headroom, and establish post-change packet/rule/index acceptance. The published [supervision source and rollback](../../implementations/monitoring/independent-supervision/README.md) cover the metric/rule integration; they are not a complete clean Security Onion installer. [Status](../CURRENT-STATUS.md) retains sustained-loss and broader rebuild work.

## October 28: Argus and Plex scheduled-service reliability

[Actual watcher state recovery, complete bounded detection pagination, durable canonical bridge, native control retries, tests and deployment/rollback](../../implementations/monitoring/service-reliability/README.md). Plex's empty tracking file is recovered automatically without touching media or restarting playback. Argus's stranded detector schedule is rearmed, and a 20-event acknowledged sample matches the actual Phoenix journal. Salt master reachability, native configuration acceptance and inspection-container health remain distinct checks; consult the component's dated limits.


## October 28: native Argus ownership and reconciliation

[Implementation, exact prepared-base commands, native proof, scheduled guard and rollback](../../implementations/monitoring/argus-native-ownership/README.md). The corrected 1,927-state compile enforces root ownership on all 35 administrative file states. Native file-only preview/apply corrected ownership on 193 paths while preserving content, modes, types and paths; one residual helper received a separate metadata-only correction. Twenty current-source overlays preserve vendor files and original source/Fleet/NIDS roots. A five-minute native guard passed its real scheduled tick. A genuine later 1,942-state full run and fresh mine update justify clearing the superseded boot-failure markers; no failed units remained. Fifty-one isolated tests pass. No new reboot/full highstate was initiated, and full environment acceptance remains open.
