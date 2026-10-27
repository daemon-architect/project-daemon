# Full infrastructure reboot acceptance

## Current outcome: runtime checks completed, reboot not performed

On October 26, the scheduled 09:52 UTC run stopped at preflight because RelayX's operations account lacked reboot permission. No reboot or consumer quiescing occurred. The user subsequently directed continuation with runtime checks without performing the reboot. The one-time timer was disabled and its failed-unit status retired after preserving the failure evidence in a protected checkpoint. This does not constitute successful boot recovery.

Current checks passed for Phoenix/API/console/terminal services, issuing CA, logging, Prometheus/Alertmanager/Grafana, media applications and downloader. Plex's identity endpoint returned HTTP 200. Argus reported 23 running containers and no unhealthy containers. Wazuh web and Git SSH checks established TCP listener availability only. Both NAS pools were ONLINE and unlocked; both Forge members and the witness supplied three votes. Cerberus had DNS, packet filtering and five WireGuard interfaces available; RelayX management was reachable. These checks do not establish playback, authenticated user workflows, external tunnel connectivity, ingestion completeness or storage restoration.

Three integrity reviews and the Seerr update security gate remain unresolved. The separate autonomy observer continued returning all 13 registered hosts. DAEMON-LLM-01 is now running on Forge-02; this exercise's earlier empty-host assumption is no longer current. Its existing guard rejects that changed inventory. Do not rearm the historical coordinator without reviewing guest placement, dependency order and acceptance scope again.

## Historical preparation

The one-time native timer was scheduled for 09:52 UTC. Its complete-scope preflight deliberately stopped before any mutation when switch reboot permission was missing. The source below records that prepared exercise, not a reusable current inventory or completed reboot.

## Scope and ordering

This extends the earlier [staged enterprise boot procedure](../environment-restart/README.md) for two Forge hosts and the Arrakis-hosted quorum witness. It preserves currently powered-off guests. The managed scope is Cerberus, RelayX, Arrakis, Caladan, Forge-02 and Forge-01 with its eleven running guests. It does not reboot unmanaged client devices, televisions or ISP equipment.

1. Verify switch reboot permission, both cluster members and all three votes, no active host tasks, the exact running-guest set, local boot disks, enabled guest autoboot, no VM locks, unlocked ONLINE pools, no active NAS jobs, and firewall/DNS/WireGuard availability.
2. Stop relevant enabled backup/update/archive timers only after checking their workers are inactive; check again for races. Do not kill active workers. Native boot restores enabled schedules.
3. Pause archive copying, gracefully stop media guests, and detach NAS mounts on both hosts without forced/lazy unmounts. Keep persistent mount checkpoints local.
4. Restart Cerberus through its installed native action. Require a changed boot identity, DNS and packet-filter service, and the original count of WireGuard interfaces. This does not prove an external client handshake or tunnel exit IP.
5. Restart RelayX using the authorized account. Require low post-reboot uptime and restored cluster votes. No permission escalation or policy bypass is attempted.
6. Restart each NAS separately. Verify changed boot identity, pool health/unlock and quorum restoration before proceeding. The Arrakis witness must return before a compute host is restarted.
7. Restore original mount sources and consumers. Restart the empty Forge-02 and verify changed boot identity and quorum.
8. Hand off Forge-01 to its existing tested native shutdown worker. It gracefully shuts down guests, including the controller and operations machine, and reboots the host. Existing enabled host and application verifiers continue after this coordinator loses its own VM.

Network access, Internet, WireGuard, Phoenix and media availability are interrupted during this exercise. A successful reboot check is not a power-loss, corruption, restore, playback or complete security-detection test.

## Source, dependencies and safeguards

`coordinator.py` is the site-specific coordinator; `test_coordinator.py` contains seven parser, preflight and ordering tests. Workflow tests compile function definitions into fake transports and cannot connect to the lab.

The coordinator depends on established local `tls_logging`, `remote_controller`, RelayX access and Caladan native API helpers, and the local October 20 NAS consumer pause/resume implementation. Credentials remain in their existing protected stores. These helpers are not embedded credentials or a standalone unauthenticated installation path. Review their deployed versions before reuse. The expected guest set and local management addressing are site-specific acceptance inputs.

The scheduled service runs as the existing operations user, once, with a three-hour deadline and no automatic restart. Its native timer is nonpersistent: a missed historical deadline must not unexpectedly reboot the environment on a later boot. Failed preflight records `PREFLIGHT_STOP`; no `started` marker or disruptive action occurs. A started run cannot be repeated automatically. On a later failure, paused consumers are restored only if both NAS systems and all quorum votes can be verified; otherwise the receipt explicitly retains a stop/review state. No forced guest shutdown, forced unmount, vote reduction or key regeneration is used.

Runtime evidence stays local under `/home/operator/daemon-ops/environment-restart-20261026/` and `/var/lib/daemon/environment-restart-20261026/` on affected hosts. The current bounded stage is also written to Phoenix's existing restart receipt. Original Forge boot-plan/status evidence is checkpointed before updating the one-shot plan. Final completion requires the persistent boot and application receipts plus subsequent independent observation; a `FINAL_HOST_REBOOT_SCHEDULED` stage is not success.

## Validation and cancellation

```sh
python3 -B -m unittest discover -s assessments/full-infrastructure-restart -p 'test_*.py'
# On the operations VM, inspect the installed one-time schedule:
systemctl status daemon-full-reboot-20261026.timer
systemctl show daemon-full-reboot-20261026.timer -p NextElapseUSecRealtime
# Before execution, cancel the scheduled run if required:
sudo systemctl disable --now daemon-full-reboot-20261026.timer
```

Do not stop the coordinator blindly once consumers are paused. Inspect its current stage and protected checkpoints first. Restoration must validate the original storage sources, NAS readiness and quorum. If hardware does not return, independent console access may be required.

Preflight observations: both NAS pools ONLINE/unlocked with no running jobs; both Forge hosts and the witness supplied three votes; eleven running guests had local boot disks and autoboot enabled; Forge-02 had no running guests; Cerberus reported five WireGuard interfaces. Seven new isolated tests and seven existing restart/application tests pass. No live reboot success is claimed here.


### Later October 26 retention update

At the operator's request, redundant artifacts from the aborted reboot were subsequently removed. The earlier retention statement describes the previous checkpoint. A brief skipped-reboot record and runtime-validation evidence remain; the reboot was not performed.


## October 27 exercise stopped at Forge-02 recovery

Four physical-system boots passed their checks. Forge-02 did not regain management after its reboot request, so Forge-01 and the remaining guest restart were not attempted. The original cluster quorum policy remains intact. Ten original schedules have been restored; installation/offline-host work stays held and a guarded watcher handles later schedule restoration. [Observed outcome, actual recovery implementation, commands and acceptance limits](2026-10-27/README.md#actual-outcome-and-recovery--october-27).
