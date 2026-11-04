# Collector autonomy and guarded update scheduling

> **November 4 current metrics:** [Actual worker/adapter, protected fresh bootstrap, fixed MON consumer and executable native proof](../../phoenix-clean-install/providers/metrics/README.md) supersede dated metrics source/placement below. Other MON and producer rebuilding stays separate.

> **November 4 current watchdog:** [Actual source, independent supervision, operator-hold/history repair, fresh bootstrap and executable acceptance](../../phoenix-clean-install/providers/watchdog/README.md) supersede dated watchdog source/placement below. Historical receipts keep their original dates. Complete exporter and whole-environment acceptance remain separate.

> **November 4 current guardian:** [Source, actual 21-contract registry, safe fresh placement, bounded recovery/sandbox, executable acceptance and rollback](../../phoenix-clean-install/providers/freshness/README.md) supersede the dated guardian source/placement below. Earlier measurements retain their original dates; full environment acceptance remains unfinished.

> **November 3 current observer:** [Actual fresh-install provider, explicit identity/host-key configuration, native evidence and rollback](../../phoenix-clean-install/providers/automation/README.md) supersede this dated observer source/placement. The [accepted November 2 maintenance](../../maintenance/environment-update-restart/README.md) supersedes earlier pending host/kernel activation statements; earlier roster, candidate and service measurements below retain their original dates. The existing supervision and shared classifier retain their own acceptance. No seven-day or whole-environment rebuild is claimed.

> **31 October failure-path follow-up:** [Bounded cache recovery, durable native acceptance and cross-failure security counts](../cache-and-finding-resilience/README.md). Fresh integrity counts now remain exported during unrelated workflow/schedule failures. Real cache refreshes passed; no finding/baseline was suppressed.

> **31 October service-activation follow-up:** [Bounded auxiliary worker, native units, exact commands, 32 tests and dated acceptance](../auxiliary-library-activation/README.md). All twelve media retained-library processes are cleared; the existing observer discovered the three schedules automatically. Four kernel-activation warnings and the three integrity findings remain.

> **31 October consumer follow-up:** [Phoenix R69.8 source and acceptance](../phoenix-evidence-review/README.md) preserve producer timestamp/stale semantics, page scope and focused controls. Existing observer schedules, source registry and retained findings are unchanged. Earlier version-specific receipts below are historical.

Phoenix had current service processes but intermittently stale evidence. This component repairs the schedule, producer and consumer paths rather than extending stale-data thresholds. The deployed result was checked on October 29, 2026: 19 source contracts represented in independent MON metrics, current desktop/mobile views, no collector-recovery alert, and three integrity findings still visible.

[Deployment and recovery commands](RUNBOOK.md) · [Actual source](source/) · [Source manifest](source-index.json) · [Dated acceptance](acceptance.json) · [Visual verification and publication limit](SCREENSHOTS.md) · [Automation reference](../../../docs/reference/automation.md)

## What runs without an operator

| Owner | Work | Cadence and effect |
|---|---|---|
| CTRL | Evidence guardian | Every minute; checks producer timestamps, nested evidence, native timers and results; queues fixed producers within a 15-minute cooldown and three-attempt daily budget |
| Existing API watchdog | Guardian supervision | Every minute; detects a stopped/stranded guardian, validates its root-owned receipt, respects explicit maintenance and disabled/masked schedules, and queues only that guardian |
| Existing CTRL exporter → MON | Independent freshness alarms | Shared registry of 19 sources; endpoint absence, stale/malformed supervisor data, unresolved recovery and security findings are separately alarmed; no browser required |
| CTRL | Update readiness | Quarter-hour calendar; validates recovery, reads dated results, checks kernel activation and renews short-lived permits only when recovery/maintenance gates pass |
| CTRL | Service directory | Two-minute calendar and 45-second worker deadline within its unchanged 180-second freshness limit |
| CTRL | Network/security producer | Existing minute schedule; a 100-second deadline prevents an indefinitely running observation from blocking recovery |
| MON | Grafana certificate renewal | Existing native renewal schedule; trusted HTTPS/database acceptance with a 90-second deadline, certificate/key identity checks and rollback |
| Scanner maintenance | Three constrained TLS templates | Existing schedule; signature checks remain mandatory; incompatible upstream protocol expansion retains only an exactly recorded approved template |
| Forge | Package update preflight | Native quorate membership must match the explicitly configured node set; no assumed vote count, quorum override or automatic reboot |

The observer and update readiness collector are different kinds of producers. The observer is read-only. The readiness collector can **write short-lived installation permits** after checking recovery and maintenance policy; it never installs packages itself. Recovering its schedule restores that existing gated decision, not an unconditional permission to update.

Visual verification covered the expanded live source list and update summary on desktop and mobile. The images are held locally; the publication limit is recorded separately.

## Why these changes were necessary

An obsolete dated recovery coordinator repeatedly restored installation holds and depended on a retired topology. It was stopped, disabled and archived after its consumers were traced. The readiness observer was separated from installation holds so inspection continues during maintenance. Three obsolete installation holds were released only after current NAS, recovery, media-backup and collector checks passed; normal permit, backup and maintenance protections remain.

The Forge updater had required a fixed vote count. It now validates native `pvesh /cluster/status` membership, online nodes, local identity and native quorum against configuration. An old one-time environment-check timer was removed from the recurring required-schedule inventory after its continuing replacements were verified.

The service directory previously ran every three minutes against a three-minute freshness limit, guaranteeing a publication/polling gap. The interval is now two minutes. Producer deadlines address hangs; timestamp validation detects stale output even when a service process exists. The guardian itself is supervised from the existing watchdog, and the existing independent MON rules watch that path. No additional daemon, port or monitoring stack was introduced.

## Execution health is separate from findings

`automation_outcomes.py` classifies successfully reported integrity findings separately from missing hosts, failed schedules and unavailable probes. The overall security state remains `attention`, and all findings remain visible. Workflow continuity can be measured without repeatedly restarting a successful check or silently accepting a changed baseline. A seven-day workflow observation and independent application/recovery acceptance remain requirements, not completed claims.

`monitoring_contracts.py` is shared by the guardian and exporter. Unknown, duplicate or absent source rows fail metric validation; adding a producer cannot silently disappear from one hardcoded consumer list. The stopped Range scanner is `expected_offline`, never healthy active scan coverage. This repair performs no Range power action.

## Current evidence and limits

Eighty focused tests passed. Native observations confirmed all five core members running their newest installed kernels, no distribution reboot marker, and no process using deleted system code at that observation. Phoenix R69.5 reads each member's receipt rather than treating absence of a Debian reboot marker as missing evidence. This does not prove firmware boot selection or every application's activation.

Grafana actually renewed and passed trusted HTTPS/database health. Template maintenance actually completed with three publisher-signed templates; one remains deliberately pinned because upstream added TCP behavior outside the approved TLS-only scope. No new protocol scope or scanner-engine binary was adopted.

Readiness is not a successful installation. The repaired schedules do not prove a future package change, cold-boot recovery, full restore or seven uninterrupted days. Three media integrity findings remain subject to attribution; no baseline was accepted. Cerberus and RelayX firmware remain manual. Notification verification covers MON and Phoenix; out-of-band email delivery is not established.

This is an overlay for the existing environment. It supplies the changed production code, units, helper tests, configuration schemas, explicit deployment steps and rollback. It does not contain secret material or replace the separately required PKI, trusted SSH, application-specific collectors, backup pipeline or complete Phoenix base installation. A clean-room rebuild remains unverified.

## 30 October: native evidence behind integrity findings

[Current integrity worker/probe/view source and exact commands](../integrity-validation/README.md) add bounded native validation while preserving this supervision contract, its 19 sources and all AIDE findings. The existing daily sandbox stays intact; the management probe completes the fixed nginx self-test. Phoenix R69.6 now separates workflow health from the retained security review and shows file/check counts.


## 30 October: account checks reconciled

[Native boot rule, guarded provisioner, source/tests and dated acceptance](../rpc-account-state/README.md) resolve the three media missing-home warnings. The existing observer and independent monitoring contracts remain unchanged. All three account checks pass; the separate AIDE findings remain visible.


## 31 October: publisher-file evidence

[Daily read-only publisher audit and R69.7 integration](../publisher-provenance/README.md) reuse this five-minute observer, API and independent supervision. The root-private producer supplies only bounded per-app evidence; missing/invalid/stale results are unavailable. The new timer has a real future deadline and successful native completion. Original AIDE findings and the seven-day requirement remain intact.
