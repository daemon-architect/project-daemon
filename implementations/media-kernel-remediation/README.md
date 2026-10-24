# Media kernel activation and unused-client remediation

> Subsequent October 23 acceptance: [oldest media kernel retirement, controller client removal/trust and fresh assessments](../enterprise-package-hardening/README.md). The running and tested fallback kernels remain; four earlier client removals below retain their dated scope.


On 23 October 2026, the natural update window installed a newer security kernel
on three Rocky Linux 10.2 media guests. Installation and boot acceptance were
separate: the guests initially still ran `6.12.0-211.66.1.el10_2.x86_64`.
They now run `6.12.0-211.67.1.el10_2.x86_64` after sequential graceful reboots.
No physical host, storage appliance, router or switch was rebooted.

| Component | Accepted behavior | Implementation / evidence |
|---|---|---|
| Downloader | Idle SAB/torrent gates; changed boot identity; apps, Wazuh, firewall and egress guards active; actual SAB UID still uses its protected tunnel | [Dated verification](verification.json) |
| Media Operations | In-flight import blocked the first attempt; running job finished before reboot; Seerr/Radarr/Sonarr/Prowlarr recovered with HTTP 200 | [Schedule quiescing](media_quiesce.py), [verification](verification.json) |
| Plex | No playback/background activities at the gate; changed boot identity; active service, HTTP 200 and actual standard-library virtiofs mounts | [Native acceptance collector](plex_kernel_acceptance.py) |
| Brief scheduler pause | Only four previously active, enabled job timers paused; running jobs and protection services left running; five-minute restoration watchdog armed; all four schedules resumed after reboot | [Native helper](media_quiesce.py), [guard tests](test_maintenance_guards.py) |
| Internal HTTPS | Six real front doors passed internal CA trust/hostname checks and returned HTTP 200 from management | [Verification](verification.json) |
| Unused Telnet clients | Removed only `inetutils-telnet` on MON, LOG, issuing CA and Forge; exact APT simulation, no source consumers found, no purge/autoremove; active services/authentication preserved | [Dependency preflight](telnet_dependency_preflight.py), [removal worker](remove_unused_telnet.py) |
| Current Phoenix evidence | Updates shows zero confirmed pending reboots; seven current configuration scores visible; both browser checks reported zero JavaScript errors | [Verification](verification.json) |

Fresh vendor assessments passed the Telnet-client control on all four changed
hosts. Overall integer scores are Forge 54%, LOG 56%, MON 59%, and issuing CA
60%; the CA increased from 59%. CTRL/Ops/Git remain 56/54/55%. A newly passing
control does not always change the rounded overall percentage. No vendor policy
or scoring rule was changed.

The controller client was retained because its search matched two references
requiring separate consumer review. That does not prove a runtime dependency.
Git and Ops already lacked the client. The source search is bounded to selected
local automation paths; it is not proof about every possible interactive use.

The downloader also retains its own `proton-media` tunnel in addition to
upstream gateway routing. A root-account default route does not establish
application egress. This work verified the live service-UID route, fresh peer
handshake and guard recovery; it did not remove that protection or test tunnel
failure.

[Current OS/kernel delta](platform-delta.json) supersedes only those current
facts in older dated platform snapshots. Earlier inventory and update receipts
remain historical. The previous working kernel is still installed for rollback.
Neither successful installation nor these checks prove all vulnerabilities
resolved or full playback/transcode performance.

See the [component runbook](RUNBOOK.md) for target roles, prerequisites, commands,
stop conditions and rollback. These are component rebuild inputs; complete
clean-room environment reconstruction remains a separate project acceptance.

Related deployed foundations: [media update/audit acceptance](../media-audit-acceptance/README.md),
[earlier coordinated activation](../media-activation/README.md), and
[media recovery gates](../media-update-recovery/README.md).
