# Unattended-lab acceptance

November5 dated follow-up: [current clean-OS acceptance](../../implementations/phoenix-clean-install/acceptance/offline/verification-current-20261105.json) passes all 14 factory steps and real API recovery; the [reusable lease-bound browser tool](../../implementations/phoenix-clean-install/acceptance/offline/BROWSER-ACCEPTANCE.md) passes 28 actual desktop/mobile views for R69.18. Exact source, immutable image lock, private-input placeholders, commands and guarded cleanup are published. The NIC-free fixture keeps its original wait-online finding/zero counter and held provider policies. Fresh-host bootstrap, actual provider/authority enrollment, whole-environment reconstruction/restore, remaining integrity/vulnerability review and original sustained observation are separate unfinished gates.

The current Priority 1 work has **three phases and six acceptance gates**. These gates consolidate existing unfinished acceptance work; they are not six new features or the count of the wider project backlog. Current functional health does not close a rebuild or unattended-operation gate.

| Phase | Gate | What must pass | Current boundary |
|---|---|---|---|
| 1 — Operational and rebuild inputs | 1. Close operational/security gaps | Recurring owners, accurate evidence, retained security reviews and connected service dependencies pass; failures retain their causes and dates. | Thirty-nine functional checks and zero workflow failures were observed on November 3. Three original integrity reviews remain; current conformance and publisher explanations do not prove every historical change was authorized. Capture-loss and other security acceptance still require their own evidence. |
| 1 — Operational and rebuild inputs | 2. Finish reconstruction inputs | Actual source, local-secret templates, OS/resource prerequisites, dependency order, commands, units, tests and rollback for remaining upstream producers and operational-provider authority. | Clean Phoenix component builds have dated acceptance. A complete environment rebuild remains unproven. |
| 2 — Controlled vendor maintenance | 3. Security Onion maintenance | Specifically authorized vendor update and real activation/return, native detection, source-delivery and application acceptance. | [Application and approved boot snapshots pass](../../implementations/maintenance/vendor-activation/README.md): SO 3.4.0, Elasticsearch 9.4.8, exact 208 kernel active, reboot advice zero, native readiness/green indexing and postboot Zeek/Suricata records. All eleven running virtual hosts have online Fleet; 10/10 delivery and 39/39 functions pass. Original startup failure and wider security/restore limits retained. |
| 2 — Controlled vendor maintenance | 4. RelayX maintenance | Approved staged activation and post-change switching/management/logging acceptance; separate updater/RouterBOOT authority. | [Approved restart snapshot passes](../../implementations/maintenance/vendor-activation/README.md): staged 7.25.1 is active, configured intent and fourteen physical links preserved; exact local trust reconciliation and dependent sources verified. Updater denial is unchanged; no privilege escalation or automatic update. RouterBOOT remains 7.24.2 and was not flashed. |
| 3 — Prove independence | 5. Isolated rebuild and recovery | Rebuild from the reviewed Git inputs and separately supplied protected secrets, verify applications and isolated restores, and remove owned test resources. | Individual component builds/restores passed. They are not a complete clean-environment acceptance. |
| 3 — Prove independence | 6. Unattended observation and final reconciliation | Seven continuous days under the existing observer policy, separate security/restore acceptance, current Phoenix views and a final live-to-Git audit. | The seven-day window has not passed. A transient coverage failure interrupted continuity; the observer itself was running normally. |

Gates can progress independently where dependencies allow. Vendor limitations do not justify stopping safe source reconstruction or evidence work. Scope cannot be called complete while a required gate is blocked or unverified. Optional future features do not silently become new acceptance phases.

## Current evidence, not a manufactured healthy counter

The observer runs every five minutes independently of browser sessions. Its existing target is 604,800 seconds (seven days). Continuity requires a healthy preceding workflow record and no observation gap over 900 seconds. Retained security findings stay visible and have separate acceptance; workflow success is not a security certification. Do not edit `healthy_since`, shorten the target, hide failed units or clear baselines to obtain a pass.

The November 3 interruption included an Argus reader hitting its finite 2,000-record cap. The [capacity correction](../../implementations/monitoring/service-reliability/CAPACITY.md) preserves failure visibility and verifies an actual 12,765-record historical read. Aggregate older observer history does not identify every transient cause, so not every historical counter reset can be attributed conclusively from that file alone.

Read the existing controller's current aggregate counters without triggering operations:

```sh
sudo python3 - <<'PYCODE'
import json
from pathlib import Path
value = json.loads(Path('/opt/daemon/state/phoenix/automation-current.json').read_text())
for name in ['workflow_issue_count', 'security_finding_count', 'unavailable_hosts',
             'healthy_observation_seconds', 'observation_target_seconds', 'observation_window_met']:
    print(name, value.get(name))
PYCODE
systemctl show daemon-autonomy-observer.timer -p ActiveState -p NextElapseUSecMonotonic
```

Run [rebuild-contract checks](../REBUILD-CONTRACT.md) from the Git checkout before deployment:

```sh
python3 -B tests/verify_rebuild_manifests.py
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
```

These checks validate repository contracts, not live recovery. Use the [build order](../IMPLEMENTATION.md#build-order), [fresh Phoenix inputs](../../implementations/phoenix-clean-install/README.md), [functional checks](../../implementations/monitoring/functional-assurance/README.md), [isolated restores](../../implementations/enterprise-runtime-acceptance/rotating-restores/README.md) and [accepted maintenance](../../implementations/maintenance/environment-update-restart/README.md) for the corresponding evidence and stop conditions. Preserve management access, operator-stopped workloads, original baselines and manual-only network-appliance update policy.

## Tracking and completion

Phoenix's Priority 1 parent, reproducibility parent and clean-Phoenix reconstruction task use this same finish line. Dated component results remain distinct from overall acceptance. Older parent notes that still described already-completed host/guest activation are superseded by the verified November 2 maintenance and the November 3 reconciliation; this is not a new reboot request.

After each significant change, update deployed Phoenix records and the affected views, publish the reviewed sanitized implementation/rebuild inputs through the established private repository workflow, and verify the exact remote files. After unattended acceptance, perform the separate final live-to-Git audit. Missing producer reconstruction, incomplete isolated rebuilding, security review or publication remains explicit work in progress.

## Latest dated pass through the gates

[November 4 results and missed objectives](autonomy-phase-results-20261104.md) and [executable fresh-OS component proof](../../implementations/phoenix-clean-install/acceptance/offline/README.md) add actual acceptance evidence. They leave the six-gate finish line unchanged and retain incomplete objectives for later finish.


## Current implementation follow-up

[Wazuh metadata repair](../../implementations/monitoring/wazuh-metadata-cache/README.md), [native vendor acceptance reader](../../implementations/maintenance/security-onion-vendor-update/README.md) and [firewall-enabled fresh-OS proof](../../implementations/phoenix-clean-install/acceptance/offline/README.md#later-november-4-run-real-firewallservice-activation) add executable inputs and actual acceptance. They preserve this six-gate finish line and its unfinished objectives.
