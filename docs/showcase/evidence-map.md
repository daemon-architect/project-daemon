# Evidence map — follow a capability to its implementation and result

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

The project should be reviewable without knowing an internal record number. Each row below links to the implementation and the acceptance record or its evidence-bearing guide. A published worker is not automatically a complete installer; a test receipt proves only its stated scope and date. Older screenshots remain historical.

## Infrastructure and recovery

| Capability / engineering decision | Implementation and commands | Supported result / important boundary |
|---|---|---|
| Forge physically reaches storage through RelayX | [Read-only topology collector](../../evidence/2026-10-24-topology/collect.py), [diagram and explanation](architecture.md#2-physical-storage-transport) | [24 October port correlation](../../evidence/2026-10-24-topology/forge-path-evidence.json): nic5 ↔ sfp-sfpplus4, 10 Gb full duplex, VLAN 80. No throughput or failover test |
| Inventory separates hardware from allocated guest resources | [Core platform collector](../inventory/collect_core_platform.py), [inventory interpretation](../inventory/README.md) | [Current 41 guest records](../../evidence/2026-10-24-topology/guest-inventory.json); historical platform receipts retain their dates |
| Arrakis migration protects identity and recovery before cutover | [Migration workers and operating checks](../../assessments/arrakis-encryption-migration/FINAL-CUTOVER.md) | [Production recovery](../../assessments/arrakis-encryption-migration/PRODUCTION-RECOVERY.md), [post-migration verification](../../assessments/arrakis-encryption-migration/POST-MIGRATION-VERIFICATION.md); completed, not an active migration |
| Old plaintext trees removed only after accepted gates | [Guarded retirement implementation](../../implementations/verified-original-retirement/README.md) | Eight original trees / thirteen filesystems retired; not authorization to rerun destructive scripts |
| Retention follows workload, not one global backup count | [Policy and pruning worker](../../implementations/workload-backup-retention/README.md) | Five live Enterprise/production-DMZ copies, lower exercise retention and explicit exceptions; snapshots can retain deleted blocks |
| Restore tests remain isolated | [Restore runbook and verifier](../../implementations/enterprise-runtime-acceptance/RESTORE-RUNBOOK.md), [earlier controller restore](../../assessments/arrakis-encryption-migration/controller_restore_worker.py) | [Historical controller acceptance](../../assessments/arrakis-encryption-migration/controller-restore-verification.json), [Git restore](../../evidence/git-workstation-restore-2026-10-15.json); new generic wrapper still needs fresh live acceptance |
| Controller boot capacity can grow | [LVM conversion and cutover](../../implementations/controller-lvm-replacement/CUTOVER.md) | Accepted 64 GiB local disk / expandable root; prior root retained inactive at the recorded checkpoint |

## Security and trustworthy observations

| Capability / engineering decision | Implementation and commands | Supported result / important boundary |
|---|---|---|
| Wazuh collection is distinct from indexing | [Package consistency helper, collector/UI patches and tests](../../implementations/inventory-consistency/README.md) | Twelve collected/indexed counts agreed; manager 445 package identities accepted at the dated checkpoint; equal counts alone do not prove content equality |
| Host audit changes arrive at the analyst platform | [Identity](../../implementations/identity-hardening/README.md), [network metadata](../../implementations/network-metadata-audit/README.md), [privilege/module rules](../../implementations/privilege-module-audit/README.md) | Separate controlled local→manager→index tests; not blanket telemetry coverage |
| Administrative commands leave protected evidence | [Sudo logging, rotation, local rule and rollback](../../implementations/enterprise-runtime-acceptance/README.md) | Git/Ops controls passed; real harmless events indexed using verified TLS; scores still 54%/56%, not compliance certification |
| Missing logs remain visible | [Guard, bounded marker query and collector](../../implementations/enterprise-delivery-proof/README.md) | Ten-host recurring identity-matched receipt path; missing marker does not automatically restart a healthy agent |
| Fresh canaries are not prematurely called failed | [Collector grace logic and tests](../../implementations/enterprise-runtime-acceptance/aggregate.py) | Pending grace 120 seconds for complete zero-hit queries; never false verified/healthy state |
| Package assessment fails closed on stale inputs | [Enterprise assessor](../../automation/enterprise-security-assurance/README.md), [database ordering repair](../../implementations/enterprise-package-hardening/README.md) | [Latest 11-target assessment and reviewed artifact match](../../implementations/enterprise-runtime-acceptance/verification.json); appliance/app-dependency scope separate |
| Installed security fix may not be active | [Runtime probe and existing observer integration](../../implementations/enterprise-library-activation/README.md), [staged activation worker](../../implementations/enterprise-runtime-acceptance/guest_activation.py) | Nine guest activations accepted; Forge affected processes 23→1 and controller 1→0; operations guest remains pending |
| IOC analysis preserves why records correlate | [Bounded worker and tests](../../automation/investigations/README.md) | [Authenticated browser receipt](../../evidence/phoenix-ioc-browser-2026-10-15.json); deterministic evidence collection, not autonomous malware attribution |
| Packet evidence has bounds and provenance | [Broker, packet reader and tests](../../automation/packet-evidence/README.md) | [Workbench explanation](security-workbench.md); local CyberChef is an analyst tool, not a guarantee of decoding every capture |
| Appliance coverage does not impersonate agents | [Agentless classification](../../automation/agentless-coverage/README.md), [reporting destination UI](../../automation/appliance-reporting/README.md) | Named reporting paths instead of false Fleet enrollment; recurring event-type proof remains partial |

## Operator workflows and UI

| Capability / engineering decision | Implementation and commands | Supported result / important boundary |
|---|---|---|
| Provider switch preserves management and acquisition gates | [Activation worker/receiver and rollback](../../automation/proton-activation/README.md) | [Recovery tests](../../automation/proton-activation/RECOVERY-VALIDATION.md); live switching supersedes earlier upload-only status |
| Actual exit observation is not a profile label | [Exit collector and tests](../../automation/proton-exit-display/README.md) | Measurement/source freshness distinguished from configured location; private endpoint material excluded |
| Network tools have explicit targets, profiles and Stop | [Environment picker, worker and tests](../../automation/scanner-environments/README.md) | Controller-only live scan acceptance; Range/Sandbox origin work and Greenbone hold remain explicit |
| A WAN spike can be investigated from Overview | [Correlation worker, probe, UI and tests](../../implementations/phoenix-bandwidth-activity/README.md) | Accepted matching job/import history; likely attribution does not account for every WAN byte |
| Patch UI shows actual outcomes and activation debt | [Patch evidence](../../implementations/phoenix-patch-evidence/README.md), [runtime attention](../../implementations/enterprise-runtime-acceptance/README.md) | Dated results, holds and current process checks are separate; real desktop/mobile evidence included |
| Machine context carries into evidence | [Context-flow integration](../../automation/phoenix-context-flow/README.md), [navigation coverage](../../automation/phoenix-navigation-coverage/README.md) | Explicit missing context/freshness rather than empty evidence or invented health |
| Mobile navigation and result text remain usable | [R60 sidebar](../../implementations/phoenix-mobile-sidebar/README.md), [R61 wrapping](../../implementations/phoenix-update-results/README.md), [R62 priority review](../../implementations/phoenix-priority-review/README.md) | Real authenticated browser acceptance in each component; historical screenshots are dated |
| Pending work is editable in the product | [Work queue, API, release manifest and tests](../../automation/phoenix-work-queue/README.md) | Queue state does not execute infrastructure changes; current work is in Records |

## Training and media

| Capability / engineering decision | Implementation and commands | Supported result / important boundary |
|---|---|---|
| Ten-category OWASP learning loop | [Fixture engine, API, tests and runbook](../../automation/range-exercises/README.md) | [Live sessions](../../evidence/range-exercises/live-verification.json), [UI](../../evidence/range-exercises/ui-verification.json); administrator pilot, not full delegated course |
| Lab detections distinguish relay and native evidence | [Exercise detection contract](../../automation/range-exercises/README.md#detection-acceptance-and-limitations) | [Relay receipt](../../evidence/range-exercises/wazuh-relay-verification.json); native three-event frequency mismatch remains visible |
| BSD foundations support distinct exercise types | [Phase-one runbook](../runbooks/bsd-range-phase-one.md), [jail foundations](../runbooks/range-jail-foundations.md) | [Base/jail acceptance](../../evidence/range-jail-foundations.json), [package acceptance](../../evidence/range-service-packages.json); complete networked service exercises pending |
| Media updates preserve dependency/recovery gates | [Native update owners](../../automation/internet-update-readiness/README.md), [media recovery](../../implementations/media-update-recovery/README.md) | [Native window and current-kernel acceptance](../../implementations/media-kernel-remediation/README.md); installation and playback are separate |
| Antivirus signatures update independently | [FreshClam deployment, schedule and rollback](../../automation/media-signature-updates/README.md) | Dated signature/targeted scan acceptance; scanning has file-size/format limits |
| Seerr handles failed navigation preload | [Repair, tests and persistence](../../implementations/seerr-navigation-recovery/README.md) | Browser/client-side repair accepted; affected-phone end-to-end acceptance was not established by that record |

## Documentation gaps that are still real

This rewrite exposes existing engineering depth; it does not create evidence by writing about a capability. The following still need implementation publication or new acceptance:

- Complete clean Phoenix bootstrap with source/configuration separation and ordered dependencies.
- Traffic-simulator API/controller source and profile/protocol behavior are now [recovered](../../implementations/traffic-simulator-recovered/README.md). Guest generator/provisioning and new isolated ground-truth acceptance still require collection.
- Full media provisioning/import/cleanup/IPTV source and sanitized rebuild acceptance.
- Reusable reviewed switch/firewall templates; raw private appliance exports are not substitutes.
- Whole-environment isolated rebuild, new generic restore-wrapper acceptance and independent recovery prerequisites.
- Sustained capture-capacity acceptance, broader appliance event types, learner isolation and maintained scan origins.

The [component index](component-index.md) lists the checked-in source rather than implying missing code exists. [Current status](../CURRENT-STATUS.md) distinguishes open work from dated completion. [Rebuild tracking](../PROJECT-TRACKING.md) remains the delivery authority for reproducibility.

Related: [Project home](../../README.md) · [Architecture](architecture.md) · [Range](range.md) · [Complete component index](component-index.md)
