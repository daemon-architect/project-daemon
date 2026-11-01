# Build, operate and recover

**Current cancellation — 1 November 2026:** The operator cancelled the November 1 04:00 Eastern / 09:00 UTC restart before execution. The native timer is disabled/inactive with no next run; no replacement is scheduled. Host kernel activation and the installation hold remain pending separately authorized maintenance.

[Component](README.md) · [Sources](source/) · [Units](units/) · [Readiness receipt](acceptance-20261031.json)

## Prerequisites and order

Use the verified versions in [platforms.json](platforms.json). The coordinator and Forge worker use Python's standard library and the installed OpenSSH client. Forge requires its existing Proxmox tools, valid boot images/initrd/modules and local guest OS/EFI/TPM disks. The expected host kernel is `7.0.14-26-pve`; the three Rocky media kernels are `6.12.0-211.69.1.el10_2.x86_64`.

First establish storage and automatic unlock, then pinned management access, existing application/monitoring workers and the update policy, then this maintenance component. Required existing dependencies are:

- Eleven approved Enterprise guests with `onboot=1`, no locks, the matching IDs in both sources, normal quorum and no active hypervisor task at admission.
- Arrakis and Caladan native TrueNAS middleware, online pools, registered automatic-unlock metadata and no active resilver or critical change job. Keys remain in their protected existing stores.
- Existing pinned operations SSH identity, Forge's root-readable controller identity, known-hosts records and the native controller guest-agent fallback. RelayX's existing operations group must permit reboot. This component provisions no credentials or additional privilege.
- Existing `/etc/daemon/internet-update-policy.json`, `daemon-internet-update-control.service`, `/etc/daemon/autonomy-targets.json`, central probe, service-directory collector and trusted Phoenix root CA.
- Existing native storage/guest startup guards, actual mount definitions, backup/replica workers, named security services and Wazuh installation. Their base installations are separate inputs; the timer repair is not an installer for those services.

The private coordinator plan contains addresses and identity **paths**, not key contents. Do not commit the populated file or substitute permissive SSH/TLS options.

## Test the checked-in source

From this component's directory:

```sh
python3 -B -m unittest discover -s source -p 'test_*.py' -v
```

Expected result: 36 passing isolated tests. These exercise orchestration, source/window/replay guards, graceful-only shutdown, ownership, abort behavior, persistent findings and transport confidentiality. They do not reboot production or prove application playback/ingestion.

## Install the visible result publisher on CTRL

Stage the reviewed component on CTRL, then run as root before arming the coordinator:

```sh
install -d -m 0755 /usr/local/lib/daemon
install -m 0644 source/record_restart_result.py /usr/local/lib/daemon/record_restart_result.py
python3 -m py_compile /usr/local/lib/daemon/record_restart_result.py
```

The publisher is invoked by the existing pinned Forge-to-controller path after an actual result. It updates existing Security Improvements, project history and three task records. It is not a new web operation or an acceptance override. A stand-alone status JSON alone had no UI consumer; the explicit record integration prevents a completed reboot from remaining displayed as only scheduled. Unknown payload fields are not forwarded, stale results are rejected, and history is deduplicated. Its isolated publication tests create temporary files only; no production success receipt was generated.

## Install the dated Forge worker

Run as root on Forge after staging the reviewed source and unit files through existing authorized access. Preserve an existing transaction and policy-hold record; do not overwrite it with the example.

```sh
install -d -m 0700 /var/lib/daemon/kernel-maintenance-20261031
install -m 0755 source/kernel_maintenance.py /usr/local/sbin/daemon-kernel-maintenance
install -m 0644 units/daemon-kernel-maintenance-verify.service /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/daemon-kernel-maintenance-verify.service
systemctl daemon-reload
systemctl enable daemon-kernel-maintenance-verify.service
```

For a clean component installation only, create `plan.json` at `/var/lib/daemon/kernel-maintenance-20261031/` from `kernel-plan.example.json`, mode `0600`, root owned. Supply the current boot ID from `/proc/sys/kernel/random/boot_id`, current `uname -r`, current Unix time and protected controller address. Require matching reviewed guest IDs and installed kernel images. Retain the existing controller key at its configured root-only path. Do not invent a successful `current.json`, change its phase to bypass a gate, or fabricate a hold/acceptance receipt.

The preflight verifies boot syntax/images and package-manager consistency. The already installed previous kernel remains available; no boot entry is removed.

## Install the standalone coordinator

On daemon-ops, stage these files into `/home/operator/daemon-ops/environment-restart-20261101/`:

- `source/environment_maintenance.py`, `source/transport.py` and the test files.
- `plan.example.json` renamed to `plan.json`, populated locally with the existing pinned addresses, users, known-hosts and identity-file paths.
- The two `daemon-environment-restart-20261101` unit files in a `units/` subdirectory.

The workspace must belong to `operator`, mode `0700`; the plan is `0600`. Before scheduling a different window, update both the plan epoch/offset and native UTC calendar. This dated one-shot refuses execution outside its five-minute start window and never catches up a missed reboot.

Compute hashes from the reviewed installed files. The native Forge source hash must be obtained on Forge; the other two are local:

```sh
sha256sum /usr/local/sbin/daemon-kernel-maintenance
```

```sh
cd /home/operator/daemon-ops/environment-restart-20261101
python3 - <<'PYCODE'
import hashlib,json,pathlib
p=pathlib.Path('plan.json');d=json.loads(p.read_text())
for field,name in [('coordinator_sha256','environment_maintenance.py'),('transport_sha256','transport.py')]:
    d[field]=hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()
p.write_text(json.dumps(d,indent=2)+'\n');p.chmod(0o600)
PYCODE
python3 environment_maintenance.py --preflight
```

Populate `kernel_source_sha256` with the verified Forge value. Expected preflight: host ready, both NAS systems ready, firewall ready and switch reboot permission true. It is read-only. Stop on drift, missing pins, inaccessible management, wrong cohort, unavailable boot inputs, locked storage, active resilver or a critical NAS operation.

Install these units as root using the existing authorized administrative path. The live deployment used Proxmox's authorized guest agent to install them on daemon-ops; no login privilege or password was changed.

```sh
install -m 0644 units/daemon-environment-restart-20261101.service /etc/systemd/system/
install -m 0644 units/daemon-environment-restart-20261101.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/daemon-environment-restart-20261101.service /etc/systemd/system/daemon-environment-restart-20261101.timer
systemctl daemon-reload
# Cancelled: do not enable this dated timer without new explicit authorization.
systemctl disable --now daemon-environment-restart-20261101.timer
systemctl show daemon-environment-restart-20261101.timer -p ActiveState -p SubState -p NextElapseUSecRealtime -p TimersCalendar
```

Current expected state: disabled and inactive, with an empty `NextElapseUSecRealtime`. The former `Sun 2026-11-01 04:00:00 EST` / `09:00 UTC` deadline is cancelled. Do not run the service manually or re-enable the dated timer. The retained source and units are historical rebuild inputs and require a newly authorized plan and window before reuse.

## Apply the preboot repairs separately

On CTRL, root can run `source/repair_security_timers.py` against the existing seven named timer/service pairs. It validates all candidates, keeps original files under `/var/backups/daemon/boot-readiness-20261031/before`, atomically deploys the new definitions and rolls back on activation failure. Verify a real subsequent trigger and future deadline. Existing workers remain required.

On the Wazuh host, root can run `source/repair_wazuh_manager.py`. This dated one-time repair refuses an existing override; it uses native `wazuh-control stop` before starting the repaired service. Check all three Wazuh services and native component status:

```sh
systemctl is-active wazuh-manager.service wazuh-indexer.service wazuh-dashboard.service
/var/ossec/bin/wazuh-control status
systemctl show wazuh-manager.service -p TimeoutStartUSec -p Restart -p StartLimitBurst
```

Expected manager start budget: three minutes; retry ceiling: three per fifteen minutes. On CTRL, atomically deploy the reviewed `source/automation_probe.py` to its existing `/usr/local/lib/daemon/automation_probe.py`, preserving owner/mode and retaining the original. The next central observer run transmits this read-only probe to its existing unrestricted Linux targets. Do not install unused probe copies on guests or change restricted Wazuh access.

```sh
systemctl start daemon-autonomy-observer.service
```

Inspect fresh `/opt/daemon/state/phoenix/automation-current.json`: workflow failures and unavailable hosts were zero; three dated integrity reviews remained. A missing/stale receipt is uncertainty, not clearance. No baseline is accepted by these commands.

## During and after the restart

The coordinator writes protected local `current.json` and publishes bounded state to Phoenix's existing `environment-restart-current.json`. Forge retains its independent native `current.json` under `/var/lib/daemon/kernel-maintenance-20261031/`. These are different stages of one operation; a successful handoff is not completed boot acceptance.

After boot, inspect:

```sh
systemctl status daemon-kernel-maintenance-verify.service
uname -r
cat /var/lib/daemon/kernel-maintenance-20261031/current.json
```

Expected final native phase: `ACTIVATED_AND_VERIFIED`. Expect the required kernel, eleven original guests, matching network filesystem providers, all three media mounts, active media applications, trusted Phoenix session HTTPS and fresh healthy workflow evidence. The worker restores only its original installation-policy value after acceptance and resumes the existing replica. Backup freshness and update permits remain subject to their own unchanged gates.

A bounded `PASS_BOUNDED_SERVICE_ACCEPTANCE` result is published to Phoenix. It is not authenticated client playback, an external Mac-to-WireGuard test, an isolated restore, a complete detection-pipeline test, a malware verdict or a clean whole-environment rebuild. Review the actual dated result and update the Git acceptance evidence before marking broader work complete.

## Failure, cancellation and rollback

- Before the window, cancel only this one-shot with `systemctl disable --now daemon-environment-restart-20261101.timer`. Do not disable the ordinary boot-recovery or monitoring services.
- On a graceful-shutdown failure, stop the staged operation and restore the original guests through their normal startup/storage guards. There are no forced stops or forced unmounts. If a NAS is unavailable, recovery remains explicit rather than mounting an empty local fallback.
- On boot or application acceptance failure, installations remain held. Inspect the native checkpoint and repair the failed condition; do not delete the hold record or release it merely because a VM is running.
- The native verifier can be rerun with `/usr/local/sbin/daemon-kernel-maintenance verify` after actual boot. It never initiates a reboot. Matching boot evidence, phase, kernels, mounts, workflow and ownership checks still apply.
- Restore a changed timer/probe/override only from its own preserved checkpoint, reload systemd and verify the affected consumers. Do not restore an obsolete whole firewall, NAS configuration or unrelated source tree.
- A reboot cannot be undone. Kernel fallback is a separate deliberate boot operation; the previous image remains installed. No baseline or security finding is cleared as rollback.

The deployed repair sources and scheduled timer are accepted within their stated scope. The future reboot, sustained unattended operation and isolated whole-lab reconstruction remain open.
