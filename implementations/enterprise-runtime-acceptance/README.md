# Enterprise runtime and recovery acceptance

**24 October 2026.** Fixed libraries are now loaded by Forge management services and nine deliberately staged Enterprise guest processes. Forge's replaced-library process count fell from 23 to 1; the controller fell from 1 to 0. The remaining guest is the operations session itself, which requires an independent recovery path before maintenance. No host reboot or forced guest shutdown was used.

| Capability | What changed | Evidence and limits |
|---|---|---|
| Runtime activation | Dependency-gated shutdown/start replaced host QEMU processes; controller last | Nine changed boot identities/PIDs and restored baseline services; Security Onion native health passed. Operations guest excluded. |
| Command audit | Protected sudo log, native rotation and persistent audit watch on Git/operations | Both new SCA controls pass; real events reached manager and search index with TLS identity verification. Git score 56%, operations 54%; broader configuration debt remains. |
| Delivery clarity | New log canaries may remain pending during 120 seconds of indexing | Never claims delivery without identity-matched indexed evidence. Query failures, partial data and stale evidence remain visible. |
| Scanner upkeep | Existing eleven-host passive assessment and native database refresh owners checked | Current database/timers verified; dedicated Range scanner is not repurposed for Enterprise. This is not a new full network vulnerability scan. |
| Recovery inputs | Read-only disposable-restore isolation verifier and source-grounded command runbook | 24 tests pass. A fresh isolated restore using this new wrapper and full clean environment rebuild remain pending. |

[Deployment, checks and rollback](PACKAGE-RUNBOOK.md) · [Isolated restore procedure](RESTORE-RUNBOOK.md) · [Dated receipts](verification.json)

## Implementation map

- `guest_activation.py`: actual one-shot staged worker, preserving backup/maintenance gates and existing transport restrictions. Requires locally reviewed configuration and established authorization; no credentials or console helper are exported.
- `sudo_logging.py`: guarded workstation log/watch/rotation deployment with identity-file preservation and failure cleanup.
- `extend_sudo_detection.py`: exact-predecessor local rule extension, native logtests and rollback; vendor rules unchanged.
- `aggregate.py`: deployed receipt collector with indexing grace. `agent_guard.py` and `delivery_query.py` are unchanged dependency snapshots for reproducible tests, not new deployments in this batch.
- `verify_isolated_restore.py`: rejects production IDs, network/device passthrough and unowned disks before an independently authorized restore test.
- `test_*.py`: 24 unit tests covering delivery identity/freshness, maintenance guards and restore isolation. Native service/application evidence is separate.

## Operational lessons and remaining work

Guest-agent ping does not establish guest command authorization. Wazuh uses its established console; media guests use existing pinned SSH. The staged worker stopped safely at each unavailable transport before shutdown and resumed only after the authorized path was verified. No QGA security restriction was relaxed.

A local audit rule or successful synthetic logtest is not proof of delivery. Verification follows a harmless command through the local audit log, manager alert and indexed record. The manager's timestamp format requires its supported parser; corrected acceptance logic distinguishes parsing failures from absent events.

Existing backup metadata is not archive-integrity or restore proof. The runbook preserves that boundary. Current-session runtime activation, remaining configuration findings, appliance-specific event coverage, maintained Enterprise network scanner expansion and full rebuild acceptance remain open. These receipts must not be presented as 100% coverage or a blanket security clearance.

## Phoenix acceptance

[Desktop](runtime-attention-desktop.png) and [mobile](runtime-attention-mobile.png) show the actual authenticated `/#updates` attention panel on 24 October 2026. The obsolete controller warning is gone; the one remaining Forge guest-process warning is visible. No mobile overflow or JavaScript errors occurred. Crops were visually reviewed and contain only bounded operational status. Browser rendering used an explicit trust exception; independent controller-path HTTPS checks used normal TLS validation. Direct operations-host checks encountered local trust/routing limits, so client-path acceptance is not inferred.
