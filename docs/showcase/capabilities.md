# What Project DAEMON can do

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

This guide describes operator workflows and the systems behind them. “Recorded deployed” refers to the dated internal implementation record; it does not imply that every capability was re-tested during this documentation update.

## 1. Navigate the environment in Phoenix

The observed Atlas groups actual systems into Enterprise, Range, Sandbox and DMZ. Operators can select machines for details, switch evidence layers, and inspect services and relationships. Observed topology is separated from target architecture, acceptance checks and rollout planning.

The storage view makes Caladan's four-port LACP membership explicit and distinguishes physical interfaces from logical storage access. Arrakis and Caladan are infrastructure providers, not interchangeable labels on every guest disk.

**Operator value:** answer “what is this system, where does it belong, and what depends on it?” without starting with VM IDs.

**Implementation reference:** Phoenix `command.js`, environment model and inventory collectors. Gallery: [Atlas and storage paths](../screenshots/README.md).

## 2. Inspect service availability and dependencies

The service directory groups browser-accessible applications and system services. The environment model joins inventory, service checks, storage attachments, media dependencies and network observations. Details load when requested; freshness and missing sources remain visible.

Availability checks distinguish a running VM, a reachable listener and a working application. Neither a green power state nor a successful TCP handshake proves that an entire user workflow works.

**Example:** a media import can depend on downloader staging, an import worker and a storage mount even when Plex's web interface is reachable.

**Evidence:** E247, E252, E256 and E267 in the implementation register.

## 3. Investigate alerts without losing provenance

Phoenix investigations group alerts by source, destination and a fifteen-minute window. Context links require an explicit association: shared community ID, close five-tuple match, or a preceding DNS response resolving the alert destination. The interface exposes the matching reason and source time.

A new scheduled worker gathers historical Security Onion records for Enterprise cases. It searches bounded flow/source-endpoint context, preserves trigger evidence, records source document references, and produces a result with checks, limits and an evidence checksum. Related records can be inspected in the case.

**Current automation:** six cases per batch; five-minute interval after completion plus jitter; up to 150 historical records per case; seven-day local investigation-evidence retention. Source-platform retention is separate.

**Current result types:** review required, inconclusive, or collection failed. Zero matching records does not mean clean. Endpoint context may be incomplete; historical Wazuh query integration remains pending. No automatic blocking, host isolation or file deletion is performed by this workflow.

**Implementation:** `phoenix-foundation/security_cases.py`, `investigation.js`, and the new IOC worker. The [IOC worker and offline tests](../../automation/investigations/README.md) are published; the legacy case-model source is still being curated. **Evidence:** E248 and the 15 October IOC acceptance record.

## 4. Check whether detection is actually functioning

Argus provides passive network-security telemetry. Phoenix exposes detection/feed freshness, source coverage, sensor health and capture-loss context. Recorded canary and indexed-receipt checks test parts of the delivery path.

DNS answers, connections and firewall events are rendered as readable evidence rather than only a count. A detector that is running but dropping packets must not be presented as complete visibility.

**Important limit:** intermittent Argus capture loss has been measured. A short clean interval does not establish sustained loss-free capture. Historical malware-signature alerts found inside transferred report/storage content were investigated without blanket suppression or a claim that every alert was benign.

**Evidence:** E265–E270; Security Onion workbench and Enterprise Fleet records dated 15 October.

## 5. Perform controlled operations and inspect the result

Phoenix provides guarded machine controls, operation requests, audit history and recovery views. The web process runs as a dedicated identity. Privileged work occurs through separate workers and authenticated brokers; the request inbox and completed result files have different ownership boundaries.

The system validates request shape, known targets and relevant preconditions. Conflict/repeat guards reduce duplicate operations. Console and terminal brokers require service-specific authorization and retain session constraints.

**Operator value:** see what was requested, what ran, what completed and where evidence is missing. A request submission is not reported as a successful operation.

**Limits:** this is not a general multi-tenant authorization system. Participant account provisioning and per-environment permissions are not claimed as completed.

**Evidence:** E251–E262, especially E258–E260.

## 6. Verify recovery, not just backup existence

Phoenix exposes backup age, storage provider, restore-test status, isolation and local service checks. Recorded isolated restore tests create temporary guests, remove network interfaces, boot the copies, check selected services, then clean up only the test-owned resources.

MON's recorded test verified Grafana, Prometheus and Alertmanager in an isolated restored guest. The Git workstation also has an isolated restore receipt in this repository.

**Limits:** VM-disk backups do not automatically include shared media datasets. Local service checks do not prove external dependencies, account sessions or full-environment failover. Backups on infrastructure in the same home are not an offline disaster-recovery guarantee.

**Evidence:** E249, E251 and [Git restore receipt](../../evidence/git-workstation-restore-2026-10-15.json).

## 7. Build and recover exercise environments

Range and Sandbox are separate scopes with purpose-specific workloads. Recorded Windows work includes domain/DNS foundations and evaluation-source handling. Range traffic simulation supports profiles, protocols, schedules, deadlines and expected-observation context.

OpenBSD provides a staged PF/httpd/relayd exercise foundation. FreeBSD has a separate ZFS exercise pool and network-disabled web, application and database jails. Service packages and isolated jail lifecycle checks are verified; fully networked multi-service exercises remain unfinished.

The project separates clean baselines, disposable exercise data and production services. Deliberately vulnerable targets are not indiscriminately updated into different training systems.

**Explore:** [Full Range guide: Windows/Linux/BSD, Kali, vulnerable targets, lab detection, ten-category exercises, tools and recovery](range.md). BSD is one branch of this estate. Current guest/network evidence and remaining integration gates are linked directly there.

## 8. Operate a media delivery pipeline

Seerr handles requests; Radarr and Sonarr manage catalogued films and series; Prowlarr supplies indexer integration; SABnzbd receives Usenet jobs; import/verification workers move accepted media into Plex libraries. Non-catalogued personal/public-domain media follows a distinct import workflow.

Phoenix exposes queue state, staging pressure, import/verification status, cleanup health, viewer information and service links. Automated media discovery responds to stable file changes. Public IPTV feeds have source/tuner checks and a visible channel-health view.

Acquisition traffic is subject to VPN-dependent guards. Ordinary Internet fallback and downloader fail-closed requirements are distinct policies, not a claim that every application uses the same route.

**Engineering example:** storage metadata normalization changed destination ctime and caused a worker to recopy previously completed files. The repaired checkpoint logic verifies destination content and stable identity rather than trusting the old metadata or blindly deleting staging. A recorded job reclaimed 23.47 GB after verification.

**Limits:** antivirus checks have file-size/format limits; layered verification is not a guarantee against malicious media. Live-TV guide blocks are generic. PS5 high-quality stutter remains unresolved; 720p playback was reported smooth.

**Evidence:** E216–E246 and media checkpoint/IPTV records dated 15 October.

## 9. Maintain the platform without an interactive assistant

Scheduled jobs perform collection, certificate renewal, scoped patch checks, backup monitoring, media checks and cleanup. They have explicit scopes, limits and receipts. Production updates exclude intentionally vulnerable exercise systems; Cerberus and RelayX remain outside unattended software-update policy.

Private PKI supports service HTTPS and verified logging identities. The recorded Enterprise logging migration uses mutual TLS and named peer verification; internal loopback parser delivery is distinguished from network transport.

**Limits:** an enabled timer is not proof that its last run succeeded. Email notification delivery is deferred. The project has no UPS-backed power guarantee.

**Evidence:** E67, E78, E90, E96, certificate-renewal records and later automation checks.

## Inspect the Security Onion workbench

[Coverage, packet evidence and local CyberChef](security-workbench.md) explains the implemented workflow, reference code, bounds and acceptance limits.

## Infrastructure implementation, one section per responsibility

[Forge compute](../infrastructure/forge.md) · [Arrakis and Caladan storage](../infrastructure/storage.md) · [RelayX switching](../infrastructure/relayx.md) · [Cerberus routing](../infrastructure/cerberus.md) · [Security services](../infrastructure/security.md) · [Phoenix workflows](../infrastructure/phoenix.md) · [Scheduled operations](../infrastructure/operations.md)

These pages bring purpose, implementation references, analysis tools, decisions, evidence and recovery limits together. Historical acceptance is labeled. Encryption migration is complete; current coverage and full-rebuild limitations remain explicit. [Claim-to-source-and-result map](evidence-map.md).

Related: [Project home](../../README.md) · [Engineering](engineering.md) · [Delivery record](../archive/delivery-record.md)
