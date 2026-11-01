# How the automation works

> **31 October — Phoenix R69.10 implementation:** [Fresh Debian controller: source, templates, commands and acceptance](../../implementations/phoenix-clean-install/README.md). [Recurring functional checks](../../implementations/monitoring/functional-assurance/README.md) and [rotating isolated restores](../../implementations/enterprise-runtime-acceptance/rotating-restores/README.md) have separate scope and verification. The exact Git-sourced read-only installation, 22 native base/broker checks and six-workspace browser test passed. All four isolated restore profiles and cleanup passed; their weekly rotation is enabled. Remaining model/input producers and operational-provider reconstruction are still in progress. The operator cancelled the November 1 04:00 Eastern / 09:00 UTC restart before execution. The native timer is disabled/inactive with no next run; no replacement is scheduled. Host kernel activation and the installation hold remain pending separately authorized maintenance.


[Home](../../README.md) · [Systems](../infrastructure/README.md) · [Connections](../infrastructure/connections.md) · [Decisions](../decisions/README.md) · [Source catalogue](../showcase/component-index.md) · [Status](../CURRENT-STATUS.md)

[Provider switching](#proton-profile-switching) · [Storage observations](#storage-network-observation) · [Recovery verification](#rolling-recovery-verification) · [Backup pruning](#workload-backup-pruning) · [Original retirement](#original-filesystem-retirement) · [Coverage freshness](#coverage-freshness) · [Host enrollment and updates](#hypervisor-and-enrollment-automation) · [Unattended observation](#unattended-workflow-observation) · [RelayX](#relayx-native-health-and-hardening)

## How to read an automation entry

Start with the problem and execution owner. Then follow input → checks → effect → receipt → consumer. The source link establishes the code; a deployment record establishes where it ran; a test establishes only its stated acceptance. Scheduled and one-time work are different. Do not run a historical migration worker as routine maintenance.

Each walkthrough identifies the decision, permitted changes, stop conditions, retained evidence and rollback limits. The adjacent component runbook contains exact deployment prerequisites and commands. Placeholders require protected local values. No successful receipt should be fabricated to make a gate pass. The [system pages](../infrastructure/README.md) explain the upstream/downstream effects.

## Staged Enterprise restart

**Problem and decision.** Cached cluster status rejected an already completed guest shutdown. The replacement uses the live node QEMU API, records prequiesced guests and keeps installations held on abort. The coordinator runs natively on daemon-ops; Forge owns the final shutdown and independent postboot verifier, so stopping the coordinator VM does not abandon acceptance.

**Workflow.** Verify reviewed source hashes and the one-shot window; hold installation and pause owned schedules; gracefully stop nine guests and unmount network storage; reboot/check Cerberus, RelayX, Arrakis and Caladan; restore/check actual providers; hand off the two remaining guest shutdowns and host reboot; require real kernels, mounts, trusted Phoenix HTTPS and fresh workflow evidence before restoring the original installation-policy value. A stop condition restores only the original cohort through existing storage guards. It never force-stops a guest or substitutes an empty local directory.

**Related readiness repairs.** The central probe now counts unresolved fresh integrity receipts after a reboot removes failed-unit history, without double-counting the same unit. Seven security timers use calendar recurrence; Wazuh manager has a longer measured startup budget and bounded retries. These do not accept integrity differences, bypass security gates or prove fresh ingestion.

**Inspect and operate:** [Coordinator and sources](../../implementations/maintenance/staged-enterprise-restart/README.md), [native units and exact commands](../../implementations/maintenance/staged-enterprise-restart/RUNBOOK.md), [dated scheduled-state receipt](../../implementations/maintenance/staged-enterprise-restart/acceptance-20261031.json). The operator cancelled the November 1 04:00 Eastern / 09:00 UTC restart before execution. The native timer is disabled/inactive with no next run; no replacement is scheduled. Host kernel activation and the installation hold remain pending separately authorized maintenance. Full restart and clean-environment acceptance are not claimed.

## Proton profile switching

**Problem and decision.** Selecting a new outbound provider must preserve management WireGuard and keep acquisition from exposing the ordinary ISP path. A browser must not receive or directly execute provider key material. [Cerberus](../infrastructure/cerberus.md) owns the tunnel; CTRL coordinates the hold.

**Input and owner.** The authenticated API accepts a saved profile ID, not an arbitrary command. Private configurations remain in the root-only profile store. The controller worker claims a bounded queued request under a lock and calls a forced-command receiver through pinned SSH. Its execution identity is separate from the web identity.

**Actual trace.**

1. The worker's `hold()` publishes the switch hold, runs the safety supervisor and requires each configured media gate to acknowledge a recent non-permitted state.
2. The restricted receiver's `validate()` requires the pinned wg4 server/peer, valid profile fields, matching existing tunnel address and the expected single-peer layout.
3. `signature()` compares protected native configuration; `runtime_invariants()` compares actual tunnel invariants without treating peer order or learned roaming endpoints as policy changes.
4. `activate()` checkpoints the previous fields/runtime, arms the independent rollback watcher, changes only permitted fields and checks the handshake, tunnel probe and protected configuration.
5. The broker publishes a sanitized status and bounded audit history. Failure rolls back or leaves acquisition held if transport state is ambiguous. A claimed request is not blindly replayed after a crash.

**What it changes.** Only pinned provider peer/key/endpoint fields, transaction state and the media hold. Other remote-access tunnels, firewall policy, routes and DNS are protected by the recorded comparison. The normal Internet fallback and acquisition fail-closed policy are separate consumers of tunnel evidence.

**Failure and recovery.** A failed prerequisite stops before the switch. A failed postcheck restores the prior provider; uncertain state does not release acquisition. Timer/startup rollback mechanisms have isolated tests, with the limits described in [recovery acceptance](../../automation/proton-activation/RECOVERY-VALIDATION.md). Rollback of the integration means disable its request/UI path while preserving pending recovery state, not restore an obsolete whole firewall export.

**Inspect code:** [activation_worker.py → main()](../../automation/proton-activation/activation_worker.py#L23) · [activation_worker.py → hold()](../../automation/proton-activation/activation_worker.py#L15) · [activation_receiver.py](../../automation/proton-activation/activation_receiver.py#L1) · [activation_receiver.py → validate()](../../automation/proton-activation/activation_receiver.py#L17) · [activation_receiver.py → activate()](../../automation/proton-activation/activation_receiver.py#L70) · [activation_receiver.py → rollback()](../../automation/proton-activation/activation_receiver.py#L63)

**Runbook and results:** [Deployed implementation](../../automation/proton-activation/README.md), [tests](../../automation/proton-activation/test_activation.py), [switch feedback](../../automation/proton-activation/SWITCH-FEEDBACK.md). A subsequent user-selected switch passed after false-negative comparisons were corrected. That result does not certify every future provider profile.

## Storage network observation

**Problem and decision.** Phoenix needs to explain the NAS path using actual kernel evidence while distinguishing current NAS state from a dated switch mapping. It must not invent a backup link or throughput measurement. CTRL schedules the Arrakis collector; Arrakis executes the read-only observation.

**Inputs and execution.** Protected `/etc/daemon/arrakis-network.json` supplies the address, storage consumer and mapping metadata. `observe.collect()` reads `ip -d -j link`, addresses, sysfs carrier/speed/error counters, VLAN/bond attributes and route selection. Addresses become presence booleans; address/MAC values are omitted from its result.

**Effects and consumers.** The controller's `main()` invokes that observation through pinned SSH with bounded timeouts. Under the existing publication lock it atomically updates `arrakis-network-current.json` and the `arrakis_network` field of `security-improvements-current.json`. The existing authenticated API and shared storage UI consume the result. The recorded timer is 60 seconds and UI current-state limit is 180 seconds. A failed source becomes unavailable; the collector does not alter interfaces, bonds or switch ports.

**Why the separation matters.** Live carrier cannot refresh the verification date of an old switch mapping. Cumulative error counters are not rates. One link up without a usable address is not failover. Caladan's separate collector supplies the four member observations; Arrakis's collector is not evidence of Caladan or RelayX polling.

**Inspect code:** [observe.py → collect()](../../automation/storage-network/observe.py#L4) · [collector.py → main()](../../automation/storage-network/collector.py#L4)

**Operations and rollback:** [Actual units, installed paths, read-only commands, browser receipt and release rollback](../../automation/storage-network/README.md). Disable only the collector timer and restore its retained UI/API integration as documented; network reconfiguration is outside this rollback. [Arrakis](../infrastructure/arrakis.md), [Caladan](../infrastructure/caladan.md), [RelayX](../infrastructure/relayx.md).

## Rolling recovery verification

**Problem and decision.** A verifier that requires every original migration snapshot forever conflicts with legitimate retention. The deployed replacement keeps the historical property manifest but verifies the expected current midnight snapshot GUID on both source and destination.

**Owner and input.** Caladan runs the SHA-256-pinned `completion_verifier.py` every five minutes through its native cron. It requires the immutable source property manifest, installed TrueNAS/zettarepl libraries and the protected existing transport. Eight native recovery tasks receive thirteen production filesystems from Arrakis.

**Checks and result.** The script verifies current source evidence, inventory count, expected snapshot/GUID mapping, scheduled task success, healthy pool, encryption/key state, readonly destination, matching filesystem properties and absence of an interrupted receive token. Source failure, wrong-day evidence, missing/mismatched identity or inventory drift fails closed. The receipt is `/var/run/daemon-arrakis-verification.json`, consumed by recovery/status and destructive-maintenance prerequisites.

**Effects.** The verifier reads state and publishes evidence; changing retention is a separate native `replication.update` operation. SOURCE retention follows the source's recorded thirty-day snapshot policy. It does not promise a full content read or application restore every five minutes.

**Inspect code:** [completion_verifier.py](../../implementations/rolling-recovery-retention/completion_verifier.py#L1) · [Identity/age/count tests](../../implementations/rolling-recovery-retention/test_verifier.py).

**Deployment and rollback:** [Exact target, cron pin, acceptance fields and retention commands](../../implementations/rolling-recovery-retention/README.md). Preserve code and cron command together. Changing retention back to NONE prevents future expiry but cannot undelete expired snapshots; restoring the old historical verifier after expiry can produce legitimate failures. Future scheduled expiry remains separately unverified in the cited receipt. [Arrakis](../infrastructure/arrakis.md), [Caladan](../infrastructure/caladan.md).

## Workload backup pruning

**Problem and decision.** A universal nightly policy wastes space and treats critical production, exercises and sealed recovery state alike. Native jobs now group active Enterprise/production DMZ, Range, Sandbox and offline root CA separately. Five production copies use `keep-last=5`; layered daily/weekly/monthly rules were not combined because they can exceed the requested count.

**Owner and input.** `prune_five.py` runs on an authorized Proxmox host with Python and `pvesh`. JSON stdin supplies explicit `node`, `storage`, `dump_directory`, `vmids`, `receipt_path` and `apply`. This is an explicit candidate list, not a filesystem-wide age glob. Preview uses `apply=false`.

**Actual checks.** `idle()` refuses concurrent backup/restore/image/prune tasks. `inventory()` records native backup content. `good()` requires supported archive name, regular non-symlink file, meaningful size and a bounded successful backup log without failure markers. `protected()` checks local recovery/baseline references and protection markers without exporting notes. The worker requires five good retained archives, unchanged native prune inventory and unprotected deletion candidates before a native apply, then verifies retained files.

**Effects and result.** Applying removes the reviewed native backup archives and records deleted count/logical bytes. It does not remove VM disks, snapshots, keys or migration datasets. Protected groups can exceed five. File/log evidence is not a full restore test. Logical bytes removed do not equal immediately reclaimed ZFS pool bytes if snapshots still reference blocks.

**Inspect code:** [prune_five.py](../../implementations/workload-backup-retention/prune_five.py#L1) · [prune_five.py → idle()](../../implementations/workload-backup-retention/prune_five.py#L4) · [prune_five.py → good()](../../implementations/workload-backup-retention/prune_five.py#L9) · [prune_five.py → protected()](../../implementations/workload-backup-retention/prune_five.py#L18)

**Schedule/commands and rollback:** [Policy, stdin contract, native jobs and acceptance](../../implementations/workload-backup-retention/README.md). The five-copy worker is not itself proof of a deployed repeating prune timer; native backup jobs own their configured retention. Restoring prior job definitions reverses schedules, not deleted archives. Recovery uses retained copies. [Forge](../infrastructure/forge.md), [Arrakis](../infrastructure/arrakis.md), [Caladan](../infrastructure/caladan.md).

## Original filesystem retirement

**Historical operation: completed 21 October.** This is not a routine cleanup job. Its purpose was to reclaim original plaintext Arrakis trees after encrypted production and recovery acceptance. The worker obtains exact source/target identities from the accepted private cutover checkpoint; it does not discover deletion candidates by name or age.

**Inputs and gates.** Thirteen filesystem mappings form eight original roots. The checkpoint must say `PRODUCTION_ENCRYPTED_VERIFIED`, writes released; the fresh authenticated recovery gate must say `RECOVERY_METADATA_VERIFIED` and scheduled PASS. Isolated restore/escrow evidence, pool health, mounted unlocked production targets, no partial receive, running sharing services and absent old-path consumers are independently checked.

**Dependency trace.** Native NFS/SMB shares, cron, users, sync tasks, cloud tasks, replication and snapshot definitions are searched for old dataset/path references. Open files, clones, holds and changes after the accepted final snapshot stop the worker. A nonzero written counter is investigated with `zfs diff`, rather than equated automatically to changed files.

**Effects and result.** It releases only known migration hold tags and destroys one exact original root at a time without force/dependent-clone destruction. It updates obsolete snapshot exclusions and writes progress. Failure attempts to restore released holds on surviving snapshots and stops; partial deletion is possible. The accepted outcome found all eight roots absent, encrypted targets mounted/unlocked, sharing services running and recovery checks passing.

**Inspect code:** [retire_originals_worker.py](../../implementations/verified-original-retirement/retire_originals_worker.py#L1) · [Separate source-snapshot retirement](../../implementations/verified-original-retirement/retire_backup_snapshots.py).

**Recovery limit:** no undelete command. Use verified independent encrypted recovery and retained archives. A timeout is not evidence deletion did not happen. Later rolling retention supersedes the early unbounded destination history description; the original operation keeps its date. [Full invocation/gates/results](../../implementations/verified-original-retirement/README.md), [storage decision](../decisions/README.md#storage-and-recovery).

## Coverage freshness

**Problem and decision.** An enabled timer or freshly rendered summary can conceal expired underlying evidence. CTRL's independent watchdog checks actual top-level and nested timestamps and expected schedules every minute. It permits only bounded recovery of named read collectors.

**Input and checks.** The reviewed source targets Wazuh/endpoint/coverage evidence at 180 seconds, indexed-alert evidence at 600, delivery at 1,200, feed coverage at 720 and deep status at 180. Later hypervisor-observer integration adds its own 900-second target. Missing/malformed, future, expired or producer-unavailable evidence stays attention. The deployed source must be read with subsequent integration patches, not treated as one universal schema.

**Recovery path.** Under a nonblocking lock it maintains rolling attempt history. A maximum of three attempts per target per day and 900-second cooldown bound retries. An already active/activating/reloading worker is left running. Otherwise it enables the expected timer and queues the allowlisted service nonblocking. A queued refresh stays awaiting evidence until a later check proves freshness. `/etc/daemon/coverage-freshness.pause` suppresses repairs but leaves observation active.

**Effects and consumers.** It writes a protected attempt history and atomically publishes `coverage-freshness-current.json`. State transitions produce a local log event. Phoenix Security coverage exposes checks, issues and attempts; the watchdog itself becomes stale if its own receipt expires. No package installations, agent restarts, reboots, firewall edits or alert deletion are permitted here.

**Inspect code:** [watchdog.py → check()](../../implementations/phoenix-coverage-freshness/watchdog.py#L23) · [watchdog.py → problems()](../../implementations/phoenix-coverage-freshness/watchdog.py#L32) · [watchdog.py → permitted()](../../implementations/phoenix-coverage-freshness/watchdog.py#L40) · [watchdog.py → main()](../../implementations/phoenix-coverage-freshness/watchdog.py#L51) · [Unit](../../implementations/phoenix-coverage-freshness/daemon-coverage-freshness.service) · [Timer](../../implementations/phoenix-coverage-freshness/daemon-coverage-freshness.timer).

**Deployment/test/rollback:** [R67 component, commands and screenshot](../../implementations/phoenix-coverage-freshness/README.md), [later host observer integration](../../implementations/proxmox/hypervisor-updates/README.md). Disable the new timer and restore checkpointed UI/API integration if retiring it; preserve underlying collectors and receipts. Freshness is not full security compliance or source-to-index delivery. [Security services](../infrastructure/security.md), [Phoenix](../infrastructure/phoenix.md).

## Hypervisor and enrollment automation

**Problem and decision.** The active hypervisor needs consistent identity, evidence and scheduled-maintenance coverage. Updates needed to include signed Proxmox candidates while preserving live guests, quorum, recovery and SSH policy. Role-specific native automation replaces recurring assistant-issued commands.

| Source | Execution owner and actual responsibility | Inputs / result / consequence |
|---|---|---|
| [worker.py](../../implementations/proxmox/hypervisor-updates/worker.py) | Fixed host-side maintenance protocol | Signed origin/release policy, package database, quorum/services/jobs/headroom checks; requested versions and guest/SSH invariants checked after installation |
| [controller.py](../../implementations/proxmox/hypervisor-updates/controller.py) | Serialized cycle and observation | Fresh critical recovery/replica, source-encrypted config backup plus Arrakis copy; Current approved-host scope; fresh observations and failure gates stop the cycle |
| [observe.py](../../implementations/proxmox/hypervisor-updates/observe.py) | Read host maintenance state | Installed/running versions, holds, dated receipt and service result; read-only observation does not refresh APT metadata |
| [install-host.py](../../implementations/proxmox/hypervisor-updates/install-host.py) | Per-host installer | Validates target identity, installs fixed worker/authorized forced-command key and preserves checkpoint |
| [install-controller.py](../../implementations/proxmox/hypervisor-updates/install-controller.py) | Controller installer | Requires pinned known_hosts; starts observation, deliberately leaves installation timer disabled until accepted |
| [install-phoenix.py](../../implementations/proxmox/hypervisor-updates/install-phoenix.py) | Matching R68.1-to-R69 integration | Installs static overlay/publication hook and retained release rollback; not a clean Phoenix installer |
| [install-watchdog.py](../../implementations/proxmox/hypervisor-updates/install-watchdog.py) | Freshness integration | Allows only stale read-observer recovery, never an update cycle |

The recorded schedule is Saturday 05:30 America/New_York with up to fifteen minutes jitter and persistent catch-up. Candidate major versions remain Proxmox 9 / Debian 13; held packages and removals stop acceptance. No automatic host reboot occurs. A successful zero-change cycle proves the gates/cycle ran, not that packages were installed or a new kernel activated.

**Rebuild/operate:** [Exact deployment commands, paths, tests, pause files, prerequisites and rollback](../../implementations/proxmox/hypervisor-updates/README.md). Missing recovery producers block installation; never invent a receipt. Restore configuration/install checkpoints as documented, keep package rollback a separate assessed recovery and never kill dpkg as an undo. [Forge-01](../infrastructure/forge-01.md), [Arrakis](../infrastructure/arrakis.md), [Caladan](../infrastructure/caladan.md).

## Unattended workflow observation

**Problem and decision.** Fresh Phoenix collectors hid failures in underlying schedules. A separate host probe now checks enabled/required schedules, required services and failed units independently of browser activity. The target registry must evolve with inventory; a host omitted from the registry is invisible to this observer.

`automation_probe.py` performs read-only host-side systemd inspection without exporting logs or environment variables. `autonomy_observer.py` orchestrates bounded parallel collection, atomically publishes `/opt/daemon/state/phoenix/automation-current.json` and retains eight days of aggregate history. The unit/timer uses a five-minute completion-based schedule. The Wazuh management path is restricted rather than enabling prohibited guest execution just to make the result green.

The October 26 checkpoint reports thirteen registered hosts and 244 schedules. Source AIDE report age is checked independently of its attribution summary, so a freshly generated wrapper cannot conceal an old scan. At that checkpoint, three integrity reviews and the Seerr update security/build gate remained unresolved. Seerr subsequently passed the October 27 [native update and recovery acceptance](../../implementations/seerr-guarded-updates/README.md); the three integrity reviews remain. A new baseline was not accepted merely to clear the findings.

[Complete source, registry schema, installation, source-freshness tests and rollback](../../implementations/monitoring/unattended-workflows/README.md), [dependency remediation](../../implementations/monitoring/unattended-workflows/DEPENDENCY-REMEDIATION.md). This observes and reports; the separate bounded recovery services have their own scopes. Seven-day absence tolerance and full failure acceptance remain work in progress.

## RelayX native health and hardening

RelayX's recorded five-minute native health script observes link/speed transitions, increasing FCS/overflow/drop counters and sustained resource pressure. Baselines live in memory and reset after reboot. Attributed CEF over verified TLS reaches LOG and Security Onion. The original source omitted five newer members. [Observer v2](../../implementations/relayx-health/README.md) now unions critical ports with native Ethernet bond membership, reports fourteen ports and carries membership/version/count evidence into the controller. Automatic execution, indexing and the deployed Phoenix detail passed; carrier remains distinct from LACP distributing state.

The historical hardening transaction added switch-local ordered input accepts followed by deny, tagged CPU admission, stale VLAN-reference cleanup and disabling an unused reverse proxy. A bounded rollback guard and fresh SSH checks protected management. Wi-Fi/TAP membership and offload were preserved. This was not an inter-VLAN policy replacement or firmware upgrade.

**Source coverage:** [current native source, standard-library pinned-SSH upgrade/rollback tool, protected input schemas, complete collector template, native units, parser, tests and acceptance](../../implementations/relayx-health/README.md) are published. The disabled-only scheduler bootstrap passed native parsing but was not imported; clean controller/SO/LOG bootstrap and the historical forwarding-hardening installer remain separate gaps. Do not substitute a prose summary for rebuild inputs or run an unreviewed local historical script against a changed switch. [RelayX implementation/evidence](../infrastructure/relayx.md), [dated security review](../../assessments/relayx/security-review-20261018.md), [source gaps](../REBUILD-CONTRACT.md). Firmware remains deliberate manual maintenance under the standing policy.


## Automatic schedule discovery — October 27

The read-only Linux probe now includes newly enabled system timers on every run while retaining disabled/missing registered requirements. The existing native cycle and desktop/mobile Phoenix views accepted 245 schedules across thirteen hosts; four findings remained at that deployment checkpoint. The later Seerr acceptance reduced the current count to three. [Inputs, guards, output fields, exact deployment and rollback](../../implementations/monitoring/unattended-workflows/SCHEDULE-DISCOVERY.md). This does not discover unregistered hosts or authorize new recovery actions.


## Native Seerr application updates — October 27 acceptance

[Complete code, profile, service/timer, installer, tests and runbook](../../implementations/seerr-guarded-updates/README.md). Restricted builds pass production audits before/after pruning, 235 upstream tests, native SQLite/sharp checks and full artifact AV gates. Root seals the runtime; reviewed provenance survives transient status replacement. A journaled, 30-second state snapshot excludes build/virtual filesystems, and stop-post recovery restores the previous database/runtime after a failed or interrupted switch. Settings/records were preserved in the actual 3.5.1 deployment; the activation transaction took about 22 seconds. Local proxy routes passed; end-user Wi-Fi/WireGuard browser acceptance remains explicitly unverified. No integrity baseline was reset.

## Prepared inference VM — base OS only

[Build and bootstrap recovery inputs](../../implementations/local-inference-base/README.md) explain the corrected disk boot order, lowercase MAC match, primary-group collision, false-ready prevention and systemd-ordering repair. The actual base worker, guest unit, private-input schema, commands and acceptance are published. DAEMON-LLM-01 was shut down after base checks and remains manual-start. No inference application/model, continuous security enrollment, backup/restore acceptance or runtime AI capability is claimed.


**Observer scheduling:** Eleven reporting jobs retain their original 30/60/180-second cadences through persistent calendar overrides after enabled timers were found elapsed with no next run. Require a future deadline, advancing receipts and actual native completions; enabled state alone is insufficient. The current source, dependency scope, deployment, rollback and bounded evidence are [documented together](../../implementations/monitoring/observer-calendar-recovery/README.md). Full reboot and long-term unattended acceptance remain separate.

## Enterprise boot and archive recovery

**Owner and decision.** Forge completes unfulfilled approved Enterprise onboot starts after dependencies return; LOG independently retries a non-deleting archive copy. Replace the old thirty-minute boot window with a persistent one-minute calendar, preserving quorum, operator stops, local disk identity, encryption and pre-start guards. A guest already observed running this boot is not restarted after stopping. This is boot completion, not generic VM crash recovery.

**Trace.** Native timer → exact allowlist and current-boot administrative history → quorum/storage guard → bounded `qm start` only when eligible → named receipt → existing controller observer → Phoenix R69.2. Separately, verified NFS source → rsync completion → dated archive receipt. Stale or failed evidence cannot become a successful copy merely because the timer is enabled. Deliberate maintenance holds require explicit checkpoint resumption.

[Complete source, prerequisites, exact commands, retry limits, evidence, screenshots and rollback](../../implementations/monitoring/enterprise-boot-recovery/README.md). No new live cold-boot recovery start was exercised; full infrastructure restart acceptance remains incomplete. The operator cancelled the November 1 04:00 Eastern / 09:00 UTC restart before execution. The native timer is disabled/inactive with no next run; no replacement is scheduled. Host kernel activation and the installation hold remain pending separately authorized maintenance.

## October 28: Argus and Plex scheduled-service reliability

[Actual watcher state recovery, complete bounded detection pagination, durable canonical bridge, native control retries, tests and deployment/rollback](../../implementations/monitoring/service-reliability/README.md). Plex's empty tracking file is recovered automatically without touching media or restarting playback. Argus's stranded detector schedule is rearmed, and a 20-event acknowledged sample matches the actual Phoenix journal. Salt master reachability, native configuration acceptance and inspection-container health remain distinct checks; consult the component's dated limits.

## October 28: backup input coverage and Phoenix R69.4

[Source, exact upgrade/rebuild inputs, native proof, screenshot and rollback](../../implementations/monitoring/hypervisor-config-coverage/README.md). Forge-01's real encrypted archive passes expanded coverage for network includes, shared modules and service drop-ins; five copies remain. Phoenix now opens selected dependency evidence in place and retains the reason behind unknown coverage. An actual host restore remains untested.


## October 28: native Argus ownership and reconciliation

[Implementation, exact prepared-base commands, native proof, scheduled guard and rollback](../../implementations/monitoring/argus-native-ownership/README.md). The corrected 1,927-state compile enforces root ownership on all 35 administrative file states. Native file-only preview/apply corrected ownership on 193 paths while preserving content, modes, types and paths; one residual helper received a separate metadata-only correction. Twenty current-source overlays preserve vendor files and original source/Fleet/NIDS roots. A five-minute native guard passed its real scheduled tick. A genuine later 1,942-state full run and fresh mine update justify clearing the superseded boot-failure markers; no failed units remained. Fifty-one isolated tests pass. No new reboot/full highstate was initiated, and full environment restart acceptance remains incomplete.

## Collector autonomy and update activation — 29 October

The [current implementation](../../implementations/monitoring/collector-autonomy/README.md) traces producer → bounded guardian recovery → existing API watchdog → existing exporter → independent MON alerts. All 19 source contracts were represented in the verified scrape. The guardian and exporter share their registry. Three integrity findings remain visible separately from successful workflow execution. Readiness runs every quarter hour despite installation holds; it issues short-lived permits only after recovery/maintenance checks. Service checks run every two minutes within their unchanged freshness limit. Native cluster membership replaces assumed votes. The source, exact role commands, failure/rollback limits and visual verification results are linked directly. Earlier roster counts, findings-as-workflow-failure descriptions and fixed-vote examples above are historical.

## Native integrity validation — 30 October

[Implementation and operator walkthrough](../../implementations/monitoring/integrity-validation/README.md): the existing daily worker adds file-metadata and account/SELinux evidence; the existing five-minute management probe completes only the fixed nginx syntax check. Strict aggregate forwarding excludes raw paths/account output. Phoenix R69.6 separates current workflow execution from retained security findings and displays the underlying counts/checks. The daily sandbox and original AIDE baselines are unchanged. Native units, real UI acceptance, 42 tests, limits and rollback are linked directly.


## Native account-state provisioning — 30 October

[Source, eight tests, native rule, command-level deployment/rollback and acceptance](../../implementations/monitoring/rpc-account-state/README.md). The guarded one-time provisioner creates only the locked RPC account state directory and an exact boot tmpfiles rule. It refuses unknown accounts, network storage, unsafe parents, enabled RPC and conflicting files. Existing daily checks and the five-minute observer expose failures; native boot machinery recreates the directory. All three native account checks now pass. No AIDE baseline or account authentication was changed.


## Publisher-file audit — 31 October

[Implementation and command-level runbook](../../implementations/monitoring/publisher-provenance/README.md). Daily native timer → installed version → exact official bundle through the protected app UID → published SHA-256 and antivirus gates → no-extraction/no-follow file comparison → private receipt → existing five-minute observer → Phoenix R69.7. Root does not bypass the acquisition guard. Only bounded counters leave the host. Matching bytes never accept an AIDE baseline or imply current vulnerability clearance.


## Phoenix evidence and refresh review

[R69.8 implementation, tests and command-level deployment](../../implementations/monitoring/phoenix-evidence-review/README.md) follows producer → API envelope → UI state. Source timestamps outrank copied-file dates; future/unknown timestamps and producer stale flags cannot become current. Footer status describes only the current page requests and deferred rendering, not system health. Open controls retain their view; idle workspace hover no longer freezes refresh. Atlas checks/rollout load their registered stage dependencies. No producer threshold, update permit, authorization or action broker was relaxed.


## Auxiliary-library activation

[Actual worker and command-level runbook](../../implementations/monitoring/auxiliary-library-activation/README.md): native 15-minute timer → identity/dependency/package-job checks → fixed active service with replaced system-code mapping → bounded restart → new PID/current mapping → protected application/network PID comparison → private receipt → existing automatic schedule discovery and library observer. Three attempts per unit/day and a 15-minute cooldown limit retries. It never starts absent/inactive services, restarts NetworkManager or applications, accepts an integrity baseline, installs packages or reboots. The separately approved one-shot NetworkManager operation and four pending kernel activations are recorded distinctly.


## Package metadata retry and simultaneous findings

[Implementation and exact operations](../../implementations/monitoring/cache-and-finding-resilience/README.md). Native dnf-makecache now has a ten-minute deadline, five-minute failure delay and three-start/two-hour ceiling. Existing timer/HTTPS/signature policy remain. A separate one-shot validation helper creates a root-owned dated result after an actual forced metadata refresh. Guardian findings are independent of workflow attention when producer evidence is current; missing/expired/future/nonfinite observations remain unavailable. No production failure was fabricated for testing.
