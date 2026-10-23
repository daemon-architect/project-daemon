# Component deployment and maintenance runbook

Use the established authorized management path. Keep secrets in the protected
store; these files contain no credentials or live WAN/VPN addresses. Run Python
without optimization: the workers use assertion-based safety gates. Commands
below explicitly remove `PYTHONOPTIMIZE`; do not add `-O`.

## Source and prerequisites

Run the included checks on the Git workstation before copying the helpers:

```sh
cd implementations/media-kernel-remediation
env -u PYTHONOPTIMIZE python3 -m unittest -v test_maintenance_guards.py
```

Expected: two test methods, ten guard scenarios pass. They verify protection
timers cannot enter the maintenance selector, service names/command injection
are rejected, and stale/future/world-readable evidence cannot reach package
operations. They do not simulate every systemd or APT failure.

Targets observed in this delivery:

| Target | OS | Required existing components |
|---|---|---|
| Plex | Rocky Linux 10.2 | Plex, trusted media mount, RPM/DNF, grubby, existing update permit |
| Media Operations | Rocky Linux 10.2 | Existing apps, mounted media/staging, systemd job timers, update permit |
| Downloader | Rocky Linux 10.2 | SABnzbd, qBittorrent, native firewall/VPN/policy/lease guards, staging mount |
| MON / LOG / issuing CA / Forge | Debian 13 | APT/dpkg, SSH, existing Wazuh agent and role services |

Root access is needed for package metadata, protected local app configuration,
timer management and package changes. Dependencies must already be installed;
the collectors do not install them. Validate the target identity against the
inventory and current hypervisor name before any mutation.

## Controlled media kernel activation

1. Confirm the existing recovery/update permit succeeds. Do not release a hold
   or bypass failed backup acceptance merely to reboot:

   ```sh
   /usr/local/sbin/daemon-update-permit >/dev/null
   systemctl is-active daemon-enterprise-security-update.service
   grubby --default-kernel
   rpm -q kernel-core
   ```

   Permit must exit zero; updater must be inactive. The selected kernel must
   be installed, with the previous working version retained. This delivery
   selected `6.12.0-211.67.1.el10_2.x86_64`. Use current approved evidence on a
   later run rather than treating that dated version as perpetually newest.

2. Use authenticated native APIs to establish idle playback, idle SAB, no
   queued torrents and no active application/import commands. Zero byte rate
   alone does not establish an empty queue. Source credentials from the local
   protected store; never put API keys in command arguments or transcripts.
   Existing acquisition/update acceptance remains in the linked media runbooks.

3. On Plex, run the supplied native collector as root:

   ```sh
   env -u PYTHONOPTIMIZE python3 plex_kernel_acceptance.py
   ```

   Require permit passed, updater inactive, active Plex, zero sessions and
   activities, readable standard-library roots on actual virtiofs mounts, and
   the expected selected/installed kernel. An autofs mountpoint alone is not
   acceptance of its underlying storage. The collector reads tokens in memory
   and emits only allowlisted facts.

4. On Media Operations, if recurring jobs prevent a stable idle window, run:

   ```sh
   env -u PYTHONOPTIMIZE python3 media_quiesce.py arm
   ```

   Keep the returned checkpoint path locally. Only previously active, enabled
   matching job timers are paused. Running services are not stopped, and
   egress/Proton/security/guard timers are excluded. Wait for existing jobs and
   native Radarr/Sonarr commands to finish; recheck the permit and updater.
   Do not proceed if activity remains. A five-minute transient watchdog resumes
   the prior schedules on the same boot if orchestration stops.

5. From Forge, verify the exact VM name and request a graceful reboot, one guest
   at a time. Observed identifiers were Downloader 532, Media Operations 531,
   Plex 529; resolve current names before reusing identifiers. Native commands
   used were:

   ```sh
   qm reboot 532 --timeout 120
   qm reboot 531 --timeout 120
   qm reboot 529 --timeout 120
   ```

   These are separate maintenance steps, not an instruction to run the three
   commands together. Finish acceptance of each guest before the next. Never
   replace a timeout with a force-stop.

6. Verify changed guest boot identity, expected `uname -r`, and a recognized
   `dnf needs-restarting -r` result indicating no reboot required. Verify actual
   application APIs and storage mounts, active Wazuh agent and fresh manager
   keepalive. Downloader acceptance must include its firewall, Proton policy,
   lease/guard units, fresh handshake and service-UID policy route; checking
   the root account's route is insufficient. The accepted service states and
   API responses are in `verification.json`.

7. Confirm the quiesced enabled schedules are active again after boot. If
   maintenance aborts before reboot, restore immediately instead of relying
   solely on the watchdog:

   ```sh
   env -u PYTHONOPTIMIZE python3 media_quiesce.py restore <ROOT_ONLY_CHECKPOINT>
   ```

8. Validate internal HTTPS from management with the lab root CA and hostname
   verification. Recheck Phoenix Updates and Security Coverage. Historical
   install receipts may still record that a reboot was needed at install time;
   the current activation evidence must supersede that fact in the UI.

Stop on failed permit, active jobs, unavailable queues, absent mounts, unexpected
boot target, failed APIs, missing protection, stale evidence or lost management
access. Investigate the affected guest before touching another.

### Kernel rollback

Retain the known working kernel. If SSH/API acceptance fails, use the established
hypervisor console to select it at GRUB; do not reset disks or change networking.
If the guest is accessible, a deliberately authorized rollback can set its
previous installed image as the default with `grubby --set-default`, then use
the same activity/recovery gates and graceful reboot. That rollback branch was
not exercised in this delivery; keep current recovery copies available.

## Unused Telnet client removal

Copy both `telnet_dependency_preflight.py` and `remove_unused_telnet.py` to the
target's root-only maintenance directory. On each approved Debian host:

```sh
umask 077
env -u PYTHONOPTIMIZE python3 telnet_dependency_preflight.py > preflight.json
env -u PYTHONOPTIMIZE python3 remove_unused_telnet.py --preflight-file preflight.json
```

Require exactly `inetutils-telnet` installed, zero source-reference matches,
and an APT simulation removing only that package with no installs. If absent,
skip it. If references exist, review consumers; do not edit the receipt to pass
the gate. The evidence must be root-owned, private and under three minutes old.
The worker repeats the APT plan and checks updater inactivity, then records a
root-only checkpoint under `/var/lib/daemon/security-hardening/`.

The actual removal disables autoremove, does not purge configuration, and checks
SSH syntax, unchanged authentication and previously active services. Verify a
fresh management connection afterwards. Refresh Wazuh assessment sequentially
only after its native configuration tests pass; confirm the dated vendor
Telnet-client result and current Phoenix rendering. Policy files and scores
must not be edited to create a passing result.

For rollback, read the recorded package/version from the checkpoint, simulate
`apt-get -s install inetutils-telnet=<RECORDED_VERSION>`, review dependencies,
then install that exact version through the approved repository. Repository
access and availability of that version are required; this is not an offline
package escrow. Recheck authentication, services, management and assessment
after any rollback. No package rollback was needed or executed in this delivery.
