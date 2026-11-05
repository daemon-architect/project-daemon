# Security services — collection, analysis and assurance

Current November5 follow-up: [trust-policy evidence and bounded automatic reference recovery](../../implementations/monitoring/trust-and-reference/README.md), with complete native source, exact install/operations/rollback, public-pin schema, dependency order and actual PhoenixR69.17desktop/mobile acceptance. Native Wazuh confidence is now above0.7;12per-host entities are initialized for13configured agents. Original integrity findings and remaining vendor/rebuild/observation gates remain explicit; earlier entries retain their dated context.

Current November 5 follow-up: [native Enterprise Wazuh behaviour models](../../implementations/wazuh-anomaly/README.md), Phoenix R69.16 read-only model evidence and [complete 13-host package coverage](../../implementations/enterprise-package-coverage/README.md). Exact component source, versions, schemas, commands, units, acceptance, permission/training limits and rollback are linked directly. Models remain learning and isolated full-environment acceptance remains in progress.

Current November 4 follow-up: [Wi-Fi identity and operator scan assessment](../../implementations/wireless-assessment/README.md), Phoenix R69.15, and [scoped critical fixes / vendor-held NAS mitigation](../../implementations/maintenance/critical-remediation-20261104/README.md) supersede older dated snapshots for these components. Actual source, prerequisites, commands, tests, failure limits and rollback are linked directly. Full-environment acceptance remains in progress.

> **31 October readiness repair:** Wazuh manager recovered after its vendor 45-second start budget expired. A 180-second start budget and three-attempt/fifteen-minute ceiling are deployed; nine manager daemons run. Seven recurring security schedules are repaired. Three dated integrity reviews remain visible even after failed-unit history is cleared; no baseline or malware verdict was accepted. [Actual source, native units, 36 tests and verification](../../implementations/maintenance/staged-enterprise-restart/README.md).

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](../infrastructure/README.md) · [Services](../showcase/network-capabilities.md) · [Build & operate](../IMPLEMENTATION.md) · [Status](../CURRENT-STATUS.md)

> **Status reconciled 22 October 2026:** Later inventory repair and end-to-end audit delivery are accepted; broader configuration remediation remains in progress. See [identity hardening](../../implementations/identity-hardening/README.md) and [manager coverage](../../implementations/manager-security-coverage/README.md). Early fresh-event gaps below are superseded for the verified audit tests, not every security workflow. [Current delivery status](../CURRENT-STATUS.md).


[System handbooks](../infrastructure/README.md) · [Connection register](../infrastructure/connections.md) · [Script walkthroughs](../reference/automation.md) · [Decisions](../decisions/README.md)


## Choose a service

[Argus / Security Onion](argus.md) · [Enterprise Wazuh](wazuh.md) · [LOG](log.md) · [MON](mon.md) · [PKI](pki.md) · [Phoenix](phoenix.md)

Each guide links its platform, producers/consumers, actual implementation, operational checks, decisions and recovery limits. The pipeline overview below ties them together.

## Argus / Security Onion

Argus combines passive network observations, detections, indexed evidence and Enterprise endpoint Fleet visibility. Its evidence arrives through distinct paths: mirrored/TAP traffic, forwarded logs, and endpoint agents. Those paths can fail independently.

Phoenix's Security Onion workbench separates three questions: is the system in the Enterprise inventory, does it have a matching online Fleet registration, and is there recent host-log or network evidence? A running agent is not proof that all intended logs arrived. An observed IP is not proof that a host has an agent. Forwarded duplicates are not independent corroboration.

The workbench supports coverage drilldowns, source provenance, investigation records and bounded packet-evidence export. CyberChef integration is a separate analyst tool; it does not turn every packet file into a decoded application conversation. Capture scope, file limits, authorization and evidence provenance remain visible.

**Direct implementation:** [Security workbench](../showcase/security-workbench.md), [packet-evidence broker and tests](../../automation/packet-evidence/README.md), [investigation workers](../../automation/investigations/README.md), [published health evidence](../../evidence/security-workbench-health-2026-10-16.json).

## Enterprise Wazuh

Wazuh provides endpoint log collection, security-configuration assessment and host evidence. Phoenix shows online state, observed collection, indexed counts, inventory and assessment details separately. It does not equate an SCA percentage with compliance or a CVE match with active exploitation.

The 18 October assurance release records ten Enterprise Linux coverage guards, a separate daily package-assessment workflow, and Elastic enrollment of the Wazuh host into the Enterprise Fleet policy. Appliances remain agentless where supported remote logging is appropriate. Range/Sandbox are not silently included in the Enterprise Fleet rollout.

Central Wazuh components were upgraded to 4.14.9 with a green index and verified Filebeat output in the deployment record. Post-upgrade browser and fresh-event acceptance remained pending in that record. Do not silently turn component upgrade success into complete functional acceptance.

**Direct implementation:** [Coverage guard, vulnerability monitor, tests and limits](../../automation/enterprise-security-assurance/README.md).

## Shared enterprise services

| System | Provides | Implementation decision and acceptance |
|---|---|---|
| LOG | Central log reception and forwarding with original source attribution | Enterprise syslog uses authenticated TLS; local parser hops are distinguished from network transport |
| MON | Prometheus, Grafana and Alertmanager | Dashboards and alerts consume collected evidence; an isolated MON restore checked those local services |
| Issuing CA | Service certificates and verifiable identities | Renewal and trust-chain checks are distinct from simply opening an HTTPS port |
| Offline Root CA | Root of the internal trust hierarchy | Operated deliberately; recovery material is never published |
| CTRL | Bounded collection, scheduled assessments and correlation | Fixed queries, limits, freshness and separate mutation authority |

The recorded enterprise TLS logging acceptance covered nine unique source events, each indexed exactly once, along with rejected missing/unauthorized client identities, wrong server names and plaintext paths. RelayX later added CEF-over-TLS delivery through a source-restricted LOG listener. Caladan integration is recorded separately; it was not part of the original nine-source test.

No claim of universal end-to-end encryption is made. TLS on a logging path does not encrypt every disk, packet mirror, application connection or internal parser hop. Range/Sandbox logging policy is separate from the Enterprise-only TLS requirement.

## Detection-path proof

A deliberately benign canary checks one known CTRL-to-Cerberus flow against a scoped Suricata signature and then searches for the indexed result. Negative fixtures change source/content/port to check rule boundaries. The scheduled collector compares source/destination/port/time and rule identity, observes switch-health freshness, and checks sensor kernel capture/drop deltas.

The first live canary acceptance was recorded on 12 October. Its success proves that sampled path worked at that time, not that every VLAN, rule or endpoint is covered. Historical capture drops remain an engineering concern. A running sensor with packet loss must not receive an unconditional healthy badge.

## Automated evidence versus automated verdicts

The IOC workflow uses deterministic collectors and correlation rules. It gathers bounded historical records and exposes exact-flow or DNS associations with provenance. An inconclusive result is retained as inconclusive. AI-assisted development is not the same as deployed runtime model inference; no undocumented model call or autonomous compromise verdict is claimed.

## Remediation and operating limits

The coverage guard has a narrow repair scope, retry cooldowns, daily limits and maintenance holds. The vulnerability monitor requires fresh scanner data and a non-empty package inventory. Failed transport or scanning never becomes a clean report. Package fixes are separate from reboot activation; an installed kernel is not necessarily the running kernel.

Current work includes exposure triage, vendor-specific appliance assessment, broader recovery checks and capture-capacity attribution. The documentation demonstrates how issues are surfaced and handled, not that the network is breach-proof. Dashboard/local alert delivery is implemented; email notification remains deferred.

Related: [Infrastructure index](README.md) · [Phoenix workflows](phoenix.md) · [Schedules and gates](operations.md)
