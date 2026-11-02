# Coordinated updates and environment restart

This is a one-time maintenance procedure for the installed Project DAEMON topology. It applies signed stable operating-system updates, gracefully drains running Enterprise guests and network storage, restarts infrastructure in dependency order, and verifies actual recovery independently of the operations VM. It does not establish a complete clean-environment build or enable recurring appliance updates.

The dated result is not accepted until new boot identities, storage unlock/provider checks, actual service evidence and final Phoenix/Git review are recorded. The current procedure preserves stopped Range/Sandbox guests and the original integrity findings.

## Source and decisions

| File | Purpose |
| --- | --- |
| [environment_maintenance.py](environment_maintenance.py) | One-shot coordinator, current inventory/source guards, graceful quiesce, network/NAS sequence and host handoff |
| [transport.py](transport.py) | Explicit existing SSH identities and host pins; local guest-agent fallback for the controller; native NAS and switch adapters |
| [host_maintenance.py](host_maintenance.py) | Independent hypervisor shutdown/reboot and postboot service acceptance |
| [record_native.py](record_native.py) | Validated bounded result publication to existing Phoenix state and the active task; final acceptance stays pending |
| [apt-worker.py](apt-worker.py), [dnf-worker.py](dnf-worker.py) | Signed stable OS transactions with protected local checkpoints, preserved SSH policy and no reboot |
| [plan.example.json](plan.example.json), [host-plan.example.json](host-plan.example.json) | Complete site-input schemas; protected credentials are restored separately |
| [verify.service](verify.service) | Persistent acceptance after Proxmox starts the guests |
| [coordinator tests](test_environment_maintenance.py), [transport tests](test_transport.py), [hold tests](test_hold_evidence.py), [transaction tests](test_hold_transaction.py) | Ordering, abort, replay, parsing, transport and denied-permit evidence checks |

The operations VM and Phoenix controller use local hypervisor storage and remain running while the network and NAS systems reboot. They are stopped last by a native Forge worker. Acceptance therefore survives losing the current interactive session. The switch and firewall are restarted before storage returns; normal unmounts prevent silently writing to local fallback directories. Original provider/type/source identities must match after remounting.

The existing update hold remains in place throughout. One unavailable downloader cannot be treated as having a denied permit merely because its network probe failed. A narrowly scoped exception requires fresh root-owned console evidence that the actual native update guard denies and no package transaction is active. True permission, wrong host, stale evidence, unsafe ownership/mode or a symbolic link fails the check. The global issuer policy and host permits are not enabled by this exception.

## Prerequisites and limits

- Existing Forge-01 Proxmox installation, its current single-node quorum, local Enterprise VM disks/EFI/TPM state and working guest startup order.
- Existing Phoenix/controller, twelve-target automation inventory, functional provider, coverage guardian, NAS mounts, timers and encrypted recovery copies. Reconstruct those components using their own linked runbooks first.
- Existing pinned operations access to Cerberus, RelayX, both NAS systems, Forge and the controller; no credentials or keys are generated or authorized here. Supply real connection addresses and verified key/pin paths in a root/operator-only local plan.
- Root-only controller-management identity on Forge at `/var/lib/daemon/ctrl-management/id_ed25519`, with previously verified host pins. That server-side authority remains administrative.
- NAS pools online, all needed datasets unlocked, registered automatic unlock keys, no resilver or critical update/pool job. Do not print/export the encryption registry or key material.
- Current successful recovery copies, idle package/hypervisor jobs, valid next kernel/initramfs and bootloader syntax. A successful metadata check is not proof of a complete restore.
- An explicit maintenance authorization. This source uses a fixed November 2 namespace and an exact Enterprise VM set. A different topology/date requires a reviewed revision, not blind reuse.

The ordinary OS workers exclude coordinated Wazuh/Plex vendor packages on RPM hosts. Security Onion uses its own vendor updater, not generic DNF. TrueNAS must use its installed native update API and current profile. OPNsense uses its native firmware backend; RouterOS package updates require appropriate existing privileges. A blocked or unperformed vendor update must remain explicit in the final receipt.

## Installation and execution

From a reviewed checkout, run the offline checks:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

Fill both plan templates locally, remove all placeholders and review every actual system/provider. Calculate the code digests using `sha256sum`. Capture the current boot identity and running/default kernel with native commands:

```sh
cat /proc/sys/kernel/random/boot_id
uname -r
proxmox-boot-tool kernel list
grub-script-check /boot/grub/grub.cfg
dpkg --audit
pvesh get /nodes/forge-01/qemu --output-format json
pvenode task list --source active --output-format json
```

Keep their raw output inside the lab. On Forge, install the independent worker and protected filled host plan:

```sh
install -d -o root -g root -m 0700 /var/lib/daemon/environment-update-restart-20261102/host
install -o root -g root -m 0700 host_maintenance.py /usr/local/sbin/daemon-environment-maintenance-20261102
install -o root -g root -m 0600 /root/protected-provision/host-plan.json /var/lib/daemon/environment-update-restart-20261102/host/plan.json
install -o root -g root -m 0644 verify.service /etc/systemd/system/daemon-environment-maintenance-20261102-verify.service
systemd-analyze verify /etc/systemd/system/daemon-environment-maintenance-20261102-verify.service
systemctl daemon-reload
systemctl enable daemon-environment-maintenance-20261102-verify.service
```

On the existing controller, install the result recorder:

```sh
install -o root -g root -m 0700 record_native.py /usr/local/libexec/record_environment_maintenance_20261102.py
```

Its active-task UUID refers to this restored Project DAEMON record. Supply the intended restored record before using it elsewhere; a missing task is not silently considered updated.

On the operations machine, store the reviewed coordinator/transport and filled plan in a protected working directory. Keep all private addresses/keys/pins out of Git. Run the complete preflight before setting the actual authorized five-minute start window:

```sh
python3 -B environment_maintenance.py --preflight
```

Launch the one-time job using the operations account's native user manager. Use `--no-block`: a oneshot service's startup wait can outlive the caller while the service continues. Always inspect actual service state before retrying a timed-out launch.

```sh
systemd-run --user --no-block --unit=daemon-environment-maintenance-20261102 \
  --property=Type=oneshot --property=WorkingDirectory="$PWD" \
  --property=UMask=0077 --property=RuntimeMaxSec=3h \
  /usr/bin/python3 "$PWD/environment_maintenance.py"
systemctl --user show daemon-environment-maintenance-20261102.service -p ActiveState -p SubState -p Result
```

The plan's `firmware_update` defaults false. Set it true only for an explicitly authorized, reviewed OPNsense 26.7.8_2 stable update with the protected configuration and boot-environment checkpoint already in place. The native updater may reboot itself; the coordinator verifies the installed revision and avoids requesting a second reboot when the boot identity already changed. This is not a recurring update policy.

## Acceptance, failure and recovery

Require the exact original running guest set and original stopped guests. Verify both NAS pools/unlock state and every restored mount's original source/type. Require new infrastructure boot identities, working DNS/filter/WireGuard interfaces, the reviewed host/media kernels, actual application services and all 39 fresh functional checks. The postboot verifier waits for normal timers; it does not manually refresh collectors to manufacture recovery evidence. Three original integrity findings can remain visible while workflow checks pass; do not reset a baseline to improve a score.

A failure before guest shutdown preserves the original attempt marker. `--resume-pre-quiesce` is a one-use recovery path only for the recorded pre-quiesce stop: it requires the original marker, no successful quiesce stage, no consumer checkpoint, current full preflight and still-paused controller schedules. It is not a general replay switch. Never delete a marker to force a second operation.

Stop on an active transaction, drift, failed graceful shutdown, busy mount, missing unlock key, changed source/provider, failed firmware verification or unexpected boot. Preserve the current checkpoint and hold. Reuse only verified mounts; no force/lazy unmount, forced VM stop or fallback directory is permitted. On abort, restore original consumers and previously active schedules only after storage is healthy. If there is no consumer checkpoint, first prove no guest was stopped and reconcile the paused schedule checkpoint explicitly.

Package/configuration checkpoints remain root-readable on each host. Roll back packages only through supported signed packages or the verified VM recovery procedure. A previous kernel remains a fallback, not an automatically tested restore. Cerberus has a protected pre-change configuration and `daemon-before-20261102` ZFS boot environment; never revert it while assuming that current network credentials, firewall policy or certificates match without review. Neither a successful service process nor this runbook establishes lossless rollback.

Before completion, update deployed Phoenix records, inspect its actual current views, publish only reviewed sanitized source/templates and aggregate receipts, and verify the remote Git hashes. Preserve the distinction between this bounded maintenance result and the unfinished full-environment rebuild.

The final handoff exposed a second transaction issue: querying permits again after intentionally stopping consumers turned those expected offline results into a false stop. The worker restored the original guests before any Forge reboot. The corrected hold commits its first validated denial check, then repeated acquisition verifies the same root-owned hold and exact unchanged policy bytes without refreshing stopped consumers. A marker alone cannot hide policy drift, and an uncommitted record cannot skip first-acquisition checks. Four actual temporary-file transaction tests cover these cases. The recovery verified the original nine-guest checkpoint and all completed appliance proofs, then retried only the host/guests.

Captured schedules are explicitly resumed after acceptance. Enabled system timers can also start naturally during boot; this procedure does not mask them. The unchanged owned installation hold continues to deny unapproved installations while checks and other declared startup services recover.


## November 2 postboot result

All four network/storage appliances, Forge and the original eleven Enterprise guests rebooted. Forge runs `7.0.14-26-pve`; Cerberus runs `26.7.8_2`; both NAS systems remain on `25.10.7`; RelayX remains on `7.24.2`. Seven original network mounts and all 39 current functional checks passed. These facts do **not** mean final acceptance passed. The strict native acceptance failed and remains visible. Captured schedules and exact original installation-policy semantics were restored separately after healthy storage, mount, guest and functional checks; the original maintenance hold was already enabled and remains enabled.

Three local recovery changes are deployed: the boot worker distinguishes an empty journal match from an unreadable journal; certificate reload acts only on active consumers; torrent port renewal recognizes a fresh native VPN denial and closes inbound ports without contacting the provider. The existing watchlist job now records safe error categories without additional requests or schedule changes. Full source, templates, tests, deployment and rollback are in [postboot repairs](postboot-repairs/README.md).

The current private VPN gateway monitor and its existing tunnel-gateway probe fail despite a recent handshake. Interface, monitor bind/target, route and allowed-prefix checks agree. This does not establish the remote provider as the cause or prove all encrypted data traffic fails. No profile, route, firewall or management path was changed to force a green result. The watchlist job reports an operating-system network error; separate external diagnostics were declined. Those dependencies remain unresolved. Security Onion's appliance updater was not launched because automatic approval review requires specific approval; switch update authority is insufficient. Signed OS transactions are recorded separately from vendor-application upgrades.

Do not rerun the coordinator: its one-time reboot markers already exist. Do not clear the failed acceptance or reset integrity baselines. The dated verification receipt records deployed facts and remaining limits. Whole-environment rebuilding and sustained autonomy remain in progress.


[Infrastructure revalidation](revalidate_infrastructure.py) and [captured-schedule restoration](restore_captured_schedules.py) are the actual existing-install recovery helpers. The first reads current native appliance state and retains it locally; the second requires that fresh proof, changed original boot identities, healthy unlock/pools, exact host source/kernel/guest/mount checks and 39 fresh functional checks. It restores only captured schedules and the exact prior hold, while retaining `BOOT_ACCEPTANCE_FAILED`. These depend on the protected original operation checkpoints (`infrastructure-baseline-local.json`, `plan.json` and the native maintenance checkpoints); they cannot reconstruct missing history or turn a failed overall acceptance into a pass. After reviewing those original inputs, the actual command order is:

```sh
python3 -B revalidate_infrastructure.py
python3 -B restore_captured_schedules.py
```

This recovery path does not reboot, repeat appliance updates or change the original global installation policy. Do not use it without the original captured state.
