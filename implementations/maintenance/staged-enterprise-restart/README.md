# Staged Enterprise restart

The October 31 maintenance attempt stopped after the guests had shut down because its final gate read cached cluster status. The guests were restored. Forge stayed on its previous kernel, and the installation hold remained. This component replaces that gate with the node's live QEMU inventory and preserves the hold on every abort.

The operator **cancelled November 1, 2026, 04:00 America/New_York / 09:00 UTC** before execution. The native timer is disabled and inactive, its next run is empty, and the reboot service never started. No replacement is scheduled. Source and dated readiness below remain historical implementation evidence. Host kernel activation and the installation hold remain pending separately authorized maintenance.

[Deployment, commands and rollback](RUNBOOK.md) · [Dated readiness receipt](acceptance-20261031.json) · [Source](source/) · [Native units](units/) · [Current status](../../../docs/CURRENT-STATUS.md)

## What the retained coordinator would run under new authorization

1. The coordinator checks its reviewed source hashes, the execution window, original eleven-guest cohort, native boot prerequisites, protected management access and NAS automatic-unlock metadata.
2. It holds installations, pauses owned backup schedules, gracefully shuts down nine guests and unmounts Forge's network filesystems. CTRL and daemon-ops remain available to coordinate the physical restart.
3. Cerberus, RelayX, Arrakis and Caladan restart in order. Each must produce new boot evidence and pass its checks before the next stage. RelayX's uptime must decrease; a different string alone is insufficient. NAS pools must be online and unlocked, with no critical operation or active resilver.
4. Forge's original mounts are restored and their provider/type checked. A native worker shuts down the two remaining guests and reboots Forge. No guest is force-stopped.
5. A persistent Forge service waits for the original guests, expected kernels, actual mounts, trusted Phoenix HTTPS and fresh twelve-host workflow evidence. It resumes owned schedules, restores the original installation policy only after acceptance, and publishes a bounded result to Phoenix.

The currently stopped Range, Sandbox and other guests are not powered on. There is no firmware upgrade, network-policy edit, password change, TPM reset or integrity-baseline acceptance. Network-device restarts temporarily interrupt Internet and WireGuard access.

## Repairs deployed before the window

| Problem | Implemented repair | Dated verification |
|---|---|---|
| Cached cluster state rejected an already completed guest shutdown | Native node QEMU inventory; prequiesced guests are recorded and not restarted between stages | Isolated graceful-shutdown, admission, abort and replay tests; live preflight |
| Wazuh manager exceeded its vendor 45-second startup limit | 180-second start budget, 120-second stop budget, 30-second retry delay, three starts per fifteen minutes | Manager active; nine native manager daemons running |
| Seven security timers had elapsed without a future deadline | Calendar recurrence at sixty seconds; situation aggregation at thirty seconds | Actual later trigger and next deadline present for all seven |
| Reboot erased the failed-unit state used to count unresolved integrity findings | Fresh dated attribution receipts retain the finding, with unit/receipt deduplication | Three original reviews remain visible after failed-unit history was lost; baseline unchanged |
| Recovery-copy startup timed out during restoration | Existing native copy job resumed with its original rate and validation | Workflow executing again; a newly verified recovery set is not claimed |

The three media guests now run the expected installed kernel; only Forge host activation remains pending. The resulting fresh observer check reports zero workflow execution failures, zero unavailable hosts and three retained security findings. Those findings still require analysis. They are not a malware-clearance result.

## Implementation map

| File | Responsibility |
|---|---|
| [environment_maintenance.py](source/environment_maintenance.py) | Window, one-shot ownership, guest/storage quiescence, four physical reboots, mount restoration and final native handoff |
| [transport.py](source/transport.py) | Configured pinned SSH, controller guest-agent fallback, native NAS middleware and switch access; no dependency on historical operations scripts |
| [kernel_maintenance.py](source/kernel_maintenance.py) | Graceful final shutdown, live guest inventory, temporary policy ownership, native boot acceptance and bounded Phoenix publication |
| [record_restart_result.py](source/record_restart_result.py) | Publishes an actual native result into existing Security Improvements, project history and task records; no future result is fabricated |
| [automation_probe.py](source/automation_probe.py) | Actual central read-only probe, including persistent dated integrity-review handling |
| [repair_security_timers.py](source/repair_security_timers.py) | Exact guarded timer conversion with native validation, checkpoint and rollback |
| [repair_wazuh_manager.py](source/repair_wazuh_manager.py) | Exact manager override, native cleanup and start used in this repair |
| [Tests](source/) | 36 cases across coordinator, pinned transport, kernel transaction and persistent finding behavior |
| [plan.example.json](plan.example.json) | Non-secret coordinator schema; protected identity paths and site values must be supplied separately |
| [kernel-plan.example.json](kernel-plan.example.json) | Native Forge transaction schema |

These are dated component build and operation inputs for the existing Enterprise platform. The fixed guest IDs, required media kernel and transaction paths must be reconciled before reuse elsewhere. Existing storage, trust, service workers and protected credentials are prerequisites. A clean whole-environment rebuild and actual full restart acceptance remain unfinished; the cancelled schedule is not a future authorization.
