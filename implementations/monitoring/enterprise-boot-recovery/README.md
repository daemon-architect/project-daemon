# Enterprise boot and log-archive recovery

Forge now continues approved Enterprise startup checks after its first thirty minutes of uptime. If NAS storage or the Arrakis-hosted witness returns late, an unfulfilled automatic guest start can be retried through its existing storage guard. LOG independently retries archive delivery on a persistent quarter-hour schedule. Phoenix R69.2 shows the actual decisions and completed-copy evidence.

[Source and dated acceptance](verification.json) · [Real desktop/mobile views](screenshots/README.md) · [Observer and application recovery](../unattended-workflows/README.md) · [Previous timer repairs](../observer-calendar-recovery/README.md) · [Incomplete infrastructure restart](../../../assessments/full-infrastructure-restart/2026-10-27/README.md)

## What changed, and why

The earlier Forge helper stopped its timer after thirty minutes of uptime and handled only three media guests whose initial Proxmox start failed. That window could expire before storage returned. Its observer exception hid the stopped timer after the same window. The replacement keeps a one-minute schedule and explicitly records each approved guest's decision. Only the obsolete Forge boot-window exception was removed; unrelated RAID exceptions and real security findings remain.

The LOG archive had a completion-relative monotonic schedule. This change preserves its fifteen-minute cadence with a persistent calendar trigger and records actual copy completion, not just timer enablement. Its existing lock, exact NFS source check, non-deleting rsync and live local logs remain. The autofs layer is excluded when comparing real NFS source identity.

During the live Phoenix check an existing host without recovery-action history caused `recovery.actions.slice()` to throw. R69.2 treats absent history as an empty list, preserving page rendering without inventing successful actions.

## Execution and dependencies

| Owner | Source and installed path | Inputs / effect / receipt | Schedule |
|---|---|---|---|
| Forge-01 | [enterprise_boot_recovery.py](enterprise_boot_recovery.py) → `/usr/local/sbin/daemon-media-boot-recovery` | Root-owned policy, exact local guest identities, normal quorum, current-boot stop history, existing storage guards → bounded `qm start` only → `/var/lib/daemon/enterprise-boot-recovery/current.json` | One minute, persistent; 90-second boot trigger; up to three seconds jitter |
| LOG | [receipt fragment](log_sync_receipts.fragment.sh) extends `/usr/local/sbin/daemon-log-sync` | Existing mounted archive identity and rsync result → `/var/lib/daemon/log-archive-sync/current.json` | Quarter-hour calendar, persistent catch-up |
| CTRL | [automation_probe.py](automation_probe.py) → `/usr/local/lib/daemon/automation_probe.py` | Root-owned, size-bounded native receipts → bounded safe fields in existing `automation-current.json` | Existing five-minute observer, four-thread bound |
| Phoenix | [JS](native-recovery-panel.js), [CSS](native-recovery-panel.css), [installer](install_ui.py) | Existing infrastructure API / coverage freshness result → expandable named decisions and archive completion | Existing refresh only; no additional poller |

The controller's freshness supervisor exposes the observer in `/api/v1/security/infrastructure` under `freshness_watchdog.automation`. The UI route is `/#security-coverage`; open Unattended operation → Boot and storage recovery. The native worker does not depend on Phoenix, an assistant session, Ops' unlocked SSH agent, a browser or a new guest agent. It does depend on a booted physical host, local VM disks, normal cluster quorum, existing NAS services and locally available approved encryption credentials.

## Exact scope and stop conditions

The fixed allowlist is eleven existing Enterprise guests: issuing CA 501, CTRL 523, LOG 521, MON 522, Wazuh 525, Argus 100, Plex 529, Media Ops 531, downloader 532, Git 541 and Ops 540. Order is explicit in [the policy schema](policy.example.json). No Range, Sandbox, template, recovery clone, offline root CA or Forge-02 guest is included. This component must not be reused with different VM IDs by editing only a JSON file: its source allowlist and tests must be reviewed too.

A changed name, template status, local disk storage or media hook fails closed. Guards must be root-owned, not group/world writable, and match their pinned SHA-256. Approved onboot must remain enabled. Native startup has priority. The worker never lowers quorum, clears locks, force-stops, reboots, formats, imports pools, replaces keys or accepts a security baseline. The pause file `/etc/daemon/enterprise-boot-recovery.pause` holds this worker only; Proxmox native onboot remains separate.

An administrative stop/shutdown in the current boot is preserved. A guest already observed running during that boot is never restarted by this boot worker after it stops. Unknown power state or unverifiable/truncated stop history blocks action. This is startup completion, not a general VM crash recovery service. Bounded application recovery remains a separate component.

Storage-not-ready does not spend a VM start attempt. Actual failed starts have a fifteen-minute cooldown and a maximum of three failures per guest in a rolling 24 hours. At most two starts are requested per pass, reduced to one if a media guest is attempted. Policy/state and bounded event history remain local. Do not erase history to defeat a retry limit.

Boot receipt freshness at collection is three minutes; archive receipt freshness is 45 minutes. A successful archive requires a verified source, exit zero and a matching completion timestamp. Copying, first completion pending, unavailable storage, copy failure and stale evidence remain distinguishable. The five-minute transport cadence is displayed separately from the native one-minute decision cadence.

## Prerequisites and build order

Verified versions are in [runtime-versions.json](runtime-versions.json): Debian 13, Python 3.13.5 and systemd 257 on Forge/CTRL/LOG; Forge pve-manager 9.2.21. Python uses only the standard library. Existing Proxmox CLI, rsync, findmnt, Bash, mount helpers and current observer authentication are required. No packages, framework or extra VM were installed for this change.

1. Rebuild the base [compute/quorum](../../../docs/runbooks/forge-cluster-quorum.md), encrypted storage, mounts and Enterprise guests first. Confirm normal quorum, local disks and guest identities. The bootstrap policies/keys for those systems remain their own prerequisites.
2. Install and validate the existing media mount guards. [Sanitized guard templates](prerequisites/plex-r10-media-guard.py.in) and [native staging guard](prerequisites/media-native-storage-guard.py.in) retain their actual checks. Replace `<ARRAKIS_ADDRESS>` locally through a reviewed render process; keep credentials out of the files and Git. Existing fstab, crypttab, staging unlock credentials, bind mounts, gid 2803 permissions and NAS shares must already match. Do not invent these from the templates. The guards are inherited prerequisites, unchanged during this deployment.
3. Deploy the Forge replacement while all eleven approved guests are already running. This is a deliberately non-disruptive upgrade precondition, not a clean guest installer. The installer pins the approved live guards and seeds running guests so it cannot restart an intentionally stopped guest from earlier this boot.
4. Extend the existing LOG script and rearm its calendar. [The sanitized pre-extension script](prerequisites/daemon-log-sync.before.sh.in) supplies its original shape for reconstruction. Existing `daemon-log-sync.service`, archive mount/automount and protected NFS permissions must already be present. Preserve `RequiresMountsFor=/archive`.
5. Upgrade the controller probe and remove only the retired exception, then install the R69.1→R69.2 UI patch. The restricted Wazuh probe does not read Forge or LOG receipts; do not weaken its forced-command authentication. A complete clean Phoenix installer is outside this component.

## Exact deployment commands

Run from this directory on the named target over existing authorized management access. The root entry points are extracted from the actual deployed orchestration. They consume only implementation payloads, never passwords. They stop on unexpected previous state; they are one-time upgrades, not blind idempotent convergence scripts.

Forge-01:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
python3 make_payload.py boot | sudo python3 install_boot.py
systemctl is-enabled daemon-media-boot-recovery.timer
systemctl show daemon-media-boot-recovery.timer -p ActiveState -p NextElapseUSecRealtime
sudo python3 -m json.tool /var/lib/daemon/enterprise-boot-recovery/current.json
```

LOG:

```sh
python3 make_payload.py log | sudo python3 install_log.py
systemctl show daemon-log-sync.timer -p ActiveState -p NextElapseUSecRealtime
systemctl show daemon-log-sync.service -p ActiveState -p Result -p ExecMainStatus
sudo python3 -m json.tool /var/lib/daemon/log-archive-sync/current.json
```

The installer does not interrupt an active rsync. When idle it requests one bounded copy to establish the first receipt. Calendar-triggered completions must subsequently advance without manual service starts.

CTRL, after checking that its current probe is the reviewed pre-change revision:

```sh
sha256sum /usr/local/lib/daemon/automation_probe.py
python3 make_payload.py probe --before-sha256 cda2ce62e4e3dccd93fb03826f7a8eb7cb552ef760a04e235c24a7fdac27828b | sudo python3 install_probe.py
python3 make_payload.py ui | sudo python3 install_ui.py
systemctl show daemon-autonomy-observer.timer -p ActiveState -p NextElapseUSecRealtime -p NextElapseUSecMonotonic
```

Do not substitute a newly observed digest merely to bypass a revision mismatch. Review differences first. The UI installer requires the actual `web` symlink to point at `phoenix-R69.1`, creates a distinct `phoenix-R69.2` release, updates cache tags/footer, and atomically changes that symlink. It fixes missing action history in the same patch. No API restart is needed.

## Acceptance and real results

Forty isolated tests pass: boot decisions and mocked native command flow, changed-guard rejection, delayed storage, manual-stop preservation, retry limits, unknown power state, stale/malformed/out-of-scope evidence and source/completion requirements. Test native commands are fakes. They do not power-cycle or start real guests.

The 21:51 Eastern read-only checkpoint found eleven running approved guests, normal quorum, zero start attempts, fifteen successful native checks in fifteen minutes and no native failures. LOG had four successful archive runs in 45 minutes, no failures, an actual completed-copy receipt and a future deadline. [Machine-readable evidence](verification.json) retains collection times; these are dated results, not permanent health claims.

Both NAS pools were ONLINE/unlocked after the operator restored power. Arrakis' 10 Gb link and Caladan's four active 1 Gb LACP members were verified. Both NAS DNS names returned trusted HTTPS 200 from CTRL. Twelve existing bounded service checks passed after restoring saved consumers. Those probes do not establish client playback, complete log ingestion, successful backups or a whole-lab restore.

Actual authenticated desktop and mobile-width Phoenix checks rendered eleven named decisions and archive completion with no JavaScript errors. [Screenshots and capture limits](screenshots/README.md) distinguish UI verification from certificate trust and cold-boot acceptance.

No new cold boot, power cut or native guest recovery start was triggered for this deployment. Firmware AC-restore settings remain unverified. Forge-02 is still unreachable after the earlier partial infrastructure restart; its recovery and the full restart acceptance remain open. Existing five incomplete-restart maintenance holds were preserved. No GPU was installed; the operator reported that the card did not physically fit.

## Deliberate NAS maintenance: explicit resume

A deliberate maintenance pause must not be silently undone by recovery. For this completed maintenance, saved root-only checkpoints are under `/var/lib/daemon/arrakis-gpu-maintenance-20261027/` on Forge/CTRL/LOG/Ops. The [actual resume primitive](resume_saved_maintenance.py.in) is included with address placeholders, not the private checkpoints. Future maintenance needs a new reviewed checkpoint/identifier; do not replay this historical operation blindly.

The primitive restores only checkpointed mounts, explicitly saved media guests and originally active units; it preserves newly disabled/masked units. It verifies real NFS/CIFS source identity before use. For LOG it waits for current copying to finish, establishes autofs before the real NFS mount and never forces an unmount. An active copy or source mismatch stops the procedure. Do not work around that stop with lazy or forced unmounts.

After locally rendering the two address placeholders, checking NAS ONLINE/unlocked/services, normal cluster quorum and the protected checkpoint's date/scope, these are the actual root invocations (file path here is the locally rendered script):

```sh
# Each command runs on the named host. Inspect its result before the next step.
# Forge, then LOG, then CTRL:
printf '%s\n' '{"role":"forge","action":"mounts"}' | sudo python3 resume_saved_maintenance.py
printf '%s\n' '{"role":"log","action":"mounts"}' | sudo python3 resume_saved_maintenance.py
printf '%s\n' '{"role":"ctrl","action":"mounts"}' | sudo python3 resume_saved_maintenance.py
# Forge only, after those mount checks:
printf '%s\n' '{"role":"forge","action":"guests"}' | sudo python3 resume_saved_maintenance.py
# LOG, Forge and CTRL respectively, after service acceptance:
printf '%s\n' '{"role":"log","action":"units"}' | sudo python3 resume_saved_maintenance.py
printf '%s\n' '{"role":"forge","action":"units"}' | sudo python3 resume_saved_maintenance.py
printf '%s\n' '{"role":"ctrl","action":"units"}' | sudo python3 resume_saved_maintenance.py
```

The old Ops `daemon-reboot-schedule-recovery-20261027.timer` was also restored to its saved active policy after confirming the five incomplete-restart holds remained owned and effective. It is specific to the earlier incomplete reboot, not the new boot-recovery timer. This runbook is an explicit maintenance-resume procedure, not an installed autonomous maintenance coordinator. A future complete power failure can use the native Enterprise onboot worker; it cannot physically power on equipment or fix broken hardware.

## Rollback and failure handling

Each root installer creates a local checkpoint and reports its exact directory. Treat those files as private; do not upload them. For boot recovery, stop only `daemon-media-boot-recovery.timer`, wait for its bounded oneshot to finish, inspect the checkpoint manifest and restore only its four saved destinations. A pre-existing file's saved mode must be restored; remove the new policy only if the manifest says it did not exist. Preserve private recovery history for investigation. Rearm the prior timer only if its original policy calls for that. Restoring the old thirty-minute behavior reopens the late-storage gap.

For LOG, stop its timer, wait for any archive copy to finish, restore the checkpointed script and remove only `90-reliable-calendar.conf`; daemon-reload, rearm the prior timer and verify the original archive mount. Do not delete remote or local logs. For the collector, restore the checkpointed probe and reverse only the removed Forge boot-window entry if that old worker is restored. Preserve other inventory edits. For UI, atomically return `web` to its recorded R69.1 target and reload the browser; do not overwrite unrelated later releases. Verify scheduled completions, evidence age, named decisions and genuine findings after any rollback.

A source/guard mismatch, failed normal quorum, corrupted retry history, missing mount identity, failed test or unexpected active release is a stop condition. Correct the underlying dependency before proceeding; never fabricate a healthy receipt, clear a lock or weaken a storage guard to complete a checklist.


## Completed-receipt publication and R69.3 follow-up

A subsequent live mobile check caught the observer sampling the worker's intermediate `checking` receipt before any guest decisions were populated. The worker now writes progress privately and replaces the public receipt only after a completed cycle. A worker error still publishes failure; the existing freshness deadline still rejects old results. This avoids an empty five-minute dashboard snapshot without making old evidence permanently healthy. The new regression checks that no incomplete cycle replaces the public receipt. Forty-one recovery/evidence tests pass after this change.

For an already deployed original worker, use the reviewed [narrow upgrade](upgrade_boot_receipts.py). On Forge, from this directory:

```sh
python3 -c 'import json,pathlib,sys; json.dump({"source":pathlib.Path("enterprise_boot_recovery.py").read_text()},sys.stdout)' | sudo python3 upgrade_boot_receipts.py
```

It requires the exact original source digest, stops only its trigger, waits for an active check to finish, checkpoints the old worker, preserves policy/history, replaces source, rearms and verifies eleven decisions with zero starts. It never stops guests. An unexpected revision is a stop condition. Rollback stops the timer, waits for the bounded worker, restores that checkpoint's worker with its original mode, and rearms the previous schedule; no policy/history deletion is required. The first-install `install_boot.py` already accepts the current worker source.

[Phoenix R69.3](../../phoenix-release-identity/README.md) also corrects a separate stale R66 Work queue label. The R66 Git source snapshot is retained as historical; one frontend version constant now drives the actual current Work queue and footer. [Follow-up deployment and browser evidence](receipt-publication-followup.json). The observer was explicitly refreshed once for this acceptance; the earlier native scheduled-cycle evidence remains separately dated. No cold boot or production recovery start was added.
