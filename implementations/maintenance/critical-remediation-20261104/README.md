# Scoped Enterprise critical remediation — 2026-11-04

November 5 follow-up: [retire_documentation.py](retire_documentation.py) removed only MON orphaned non-executable compiler documentation after exact one-package simulation and service/PID/boot/SSH checks. It is not a runtime binary fix. The [complete package assessment](../../enterprise-package-coverage/README.md) now covers thirteen hosts and preserves vendor-held findings. No dependent runtime libraries were blindly removed.

[Guarded package transaction](guarded_update.py) · [Transaction tests](test_guards.py) · [Runtime reader](runtime_probe.py) · [Activation](activate_kernel.py) · [Timer quiesce/recovery](media_quiesce.py) · [Runtime acceptance](accept_runtime.py) · [NAS mitigation](nas_ipv4_mitigation.py) · [Unused compiler retirement](retire_unused_go.py) · [Obsolete boot-image retirement](retire_old_debian_kernels.py) · [Selected receipts](verification.json)

Eight Debian 13 hosts received the APT 3.0.4 security fix, 25 package upgrades in total. Four Rocky guests installed 24 fixed kernel/tool packages and each booted its selected fixed kernel once: three media guests on Rocky 10.2 use `6.12.0-211.72.1.el10_2.x86_64`, and Wazuh on Rocky 9.8 uses `5.14.0-687.64.1.el9_8.x86_64`. Required services, changed boot identity, unchanged SSH policy and restored quiesced timers passed. Seven unused MON Go development packages and eight obsolete Debian boot images were retired after exact removal plans and consumer/fallback checks. The host hypervisor and edge devices were not rebooted by this maintenance.

These are exact incident helpers, not a perpetual updater. They deliberately refuse unrelated distributions, versions, removals and stale recovery evidence. They do not add repositories, reset original integrity baselines, disable agents, modify authentication or automatically update Cerberus/RelayX. Apply future supported updates through the established [update workflow](../../../docs/infrastructure/system-updates.md), with fresh recovery and acceptance evidence.

## Prerequisites and transaction

Use a previously accepted, pinned management path and authorized root maintenance on the target. Debian needs its native `python3-apt`, apt/dpkg, systemd and OpenSSH. Rocky needs native `python3-dnf`, trusted BaseOS/AppStream repository configuration, rpm, grubby and SELinux tools. Do not install a newer unsupported appliance kernel with these Linux-host helpers. Native `/usr/local/sbin/daemon-update-permit`, when present, must pass; another updater, package hold, broken package database, absent recovery copy or unexpected transaction stops the change.

Check a completed off-host whole-guest archive and completion log within 48 hours, or a fresh encrypted configuration export whose decrypt/archive/off-host checks pass. Those facts must come from an independent actual check; do not substitute the example's empty values or a fabricated success flag. Keep the real recovery receipt root-private and local. Refresh `backup_checked_at` from the actual check's clock; the helper allows at most five seconds of backward skew and ten minutes of receipt age.

```sh
# On an accepted target, from this directory; no secret arguments.
sudo python3 guarded_update.py < /root/critical-update-request.json
```

The request is a strict operational contract documented by the source: `role`, `distribution` (`debian` or `rocky`), `backup_checked_at`, `backup`, optional required `services`, and, for Rocky, `fixed_kernel` without the architecture suffix. A whole-guest `backup` contains actual `completed_log`, `archive_bytes`, `age_seconds`. An encrypted-config backup additionally uses `recovery_kind:"encrypted_config"`, `success`, `encrypted`, `archive_integrity_verified`, `decryption_verified`, `off_host_verified`, `age_seconds`. No password or repository credential belongs in the request.

Debian permits only apt/apt-utils/apt-transport-https/libapt-pkg7.0 from a trusted Debian-Security origin. It requires the exact simulated package set, downloads without installing, compares each archive SHA256 against the signed index and then installs exact candidate versions without removals. Rocky enables only the existing signed BaseOS/AppStream sources and exact fixed kernel NEVRAs. Native install-only retention may retire an older boot package; the running kernel and unrelated removals are protected. Native package logs and the resulting receipt stay root-private under `/var/lib/daemon/security-hardening/critical-*`.

A broader proposed Rocky transaction was rejected by automatic approval review because it also included unrelated Podman/multimedia/library updates. The deployed safe alternative was the exact critical kernel transaction. Nothing here authorizes replaying that rejected broad transaction.

## Activate and accept a guest kernel

`runtime_probe.py` requires an `INPUT` dictionary containing `expected_kernel`. Execute it through the existing management adapter, or locally with this explicit wrapper:

```sh
sudo python3 -c 'import json,pathlib; INPUT=json.load(open("/root/runtime-input.json")); exec(compile(pathlib.Path("runtime_probe.py").read_text(),"runtime_probe.py","exec"))' > /root/runtime-before.json
```

Stop if SELinux is not enforcing, kernel image/initramfs/modules are absent, SSH syntax is invalid, required agents/services are down, active import/repair/update work exists or Plex has viewers/activities. Do not copy application keys out of the target: the reader uses local credentials only for fixed loopback status endpoints and emits aggregate HTTP/version/session counts.

Construct `/root/kernel-activation.json` from that actual receipt with `role`, current `boot_id`, `expected_kernel`, only the previously active required `services`, and the reviewed `media_quiesce.py` source as the `quiesce` string. Validate these against the receipt; do not set a success flag by hand. The native activation program verifies the current boot ID, selected kernel and active services again. It snapshots effective SSH policy, pauses only eligible media processing timers with recovery armed, and skips that step if no eligible timer exists. It schedules one graceful guest reboot after ten seconds.

```sh
sudo python3 activate_kernel.py < /root/kernel-activation.json
# After a fresh pinned reconnect and ordinary boot/service settling:
sudo python3 accept_runtime.py
```

Require `accepted:true`: actual fixed running kernel, changed boot identity, all previously required services active, unchanged SSH policy and restored timers. Follow with native application/API and log-delivery checks, not just an open SSH port. The dated deployed pass had 39/39 functional checks; that snapshot is not indefinite evidence of availability.

Stop after a failed activation or missing storage/mount/agent. Do not loop reboots or enable intentionally disabled nginx/NFS services to satisfy a generic check. Retain the previous working kernel and independent VM backup. Rollback is a deliberate boot selection of the retained kernel or the established tested guest restore process; these scripts do not implement an automatic disk/VM restore or claim it was tested here. The original acceptance-before receipt is `/var/lib/daemon/kernel-maintenance/critical-20261104/activation-before.json`.

## TrueNAS vendor-held kernel mitigation

Arrakis and Caladan were on TrueNAS 25.10.7 / `6.12.105-production+truenas`. The [TrueNAS advisory](https://security.truenas.com/scale/impact-statements/cve-2026-98432-tcp-uaf/) identifies 25.10.8 as fixed, but neither appliance offered it at collection. The kernel is integral to the appliance; do not run apt/dnf or replace it independently. This component follows the narrow IPv4-options defense described in the [Red Hat mitigation](https://access.redhat.com/security/vulnerabilities/RHSB-2026-016/). It is defense in depth, not a complete kernel fix or a zero-risk claim.

On the NAS, inspect `midclt call system.version`, `midclt call update.status` and `midclt call update.available_versions`. If the fixed supported release is actually offered, stage the normal recovery/dependency/vendor upgrade procedure instead of assuming this old incident helper is appropriate. The helper refuses another product/kernel baseline. Existing `tcp_migrate_req` must be zero; it does not change that setting.

Create a local root-private request containing `{"action":"prepare","control_address":"<ADDRESS_ASSIGNED_TO_THIS_NAS>"}`. The address must actually be assigned to that NAS; the script refuses external packet-control probes. Through existing authorized root maintenance:

```sh
sudo python3 nas_ipv4_mitigation.py < /root/nas-mitigation-prepare.json
```

The helper checks native rule syntax, exercises the exact startup command twice in an isolated network namespace, checkpoints only its own change and arms a 180-second rollback. It creates one `inet daemon_cve_2026_98432` table with input priority -310/policy accept, dropping only IPv4 TCP whose IP header is longer than 20 bytes. TCP options are different from IP options. No rule flush, disk/bond/VLAN/route/password/key change occurs. One supported TrueNAS POSTINIT hook persists the idempotent command. A benign local IP-options connection must be dropped and increment the counter while ordinary SSH remains reachable.

Before the deadline, use a **new independent pinned management connection** and a storage consumer to confirm pools ONLINE, only previously enabled services running, and fresh management HTTPS/SSH and enabled-storage-port connections. Arrakis uses NFS here; Caladan's enabled service was SMB, and NFS was intentionally disabled. Requiring disabled NFS caused the first Caladan attempt to roll back; the second acceptance used actual enabled-service evidence. Do not enable a service to make a check pass.

Only after actual independent acceptance, create the local request `{"action":"commit","checkpoint":"<RETURNED_CHECKPOINT>"}` and run the same helper with that file. Require `state:"mitigated_vendor_patch_pending"`. This cancels only its owned rollback timer. If any condition fails, leave the timer armed; do not commit an expired checkpoint. The accepted deployments passed ordinary management, storage/pool and benign packet/counter checks. Persistence was configured and its command tested, but no actual NAS reboot was performed to prove postboot execution.

To undo only this change after reviewing the vendor update or an actual failure, use `{"action":"rollback","checkpoint":"<RETURNED_CHECKPOINT>"}` with the same script. It removes only the matching owned table/hook and records rollback. Verify ordinary access, storage and the vendor patch afterward. Do not delete unrelated firewall rules or startup hooks. Automatic appliance firmware upgrades remain excluded.

## Retire unused/obsolete packages

```sh
# MON only, after actual consumer search and current whole-guest recovery check:
sudo python3 retire_unused_go.py
# Only the four matching Debian guests with the exact active/fallback artifacts:
sudo python3 retire_old_debian_kernels.py
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

The Go helper refuses configured consumers, holds, other removals and monitoring/agent process changes. Removing a compiler does not fix embedded Go libraries in unrelated binaries. The kernel helper retires only the specified inactive pair, preserving the running `6.12.115+deb13.1-amd64` and fallback `6.12.113+deb13-amd64` images/initrds/modules/GRUB entries. It cannot be applied to cloud-kernel or hypervisor hosts merely because their names look similar. No autoremove is used. Original package versions and recovery copies remain local; no obsolete compiler reinstallation or guest restore was performed.

## Remaining evidence and security work

Debian stable vendor-held CVEs, unused/fallback package findings, embedded runtimes, appliance package advisories and exposure applicability remain distinct from deployed fixes. The installed-package scanner still reports critical matches; do not relabel vendor `no-dsa`/no-candidate rows as fixed. Current Wazuh package inventory must catch up after package changes before comparing counts. Do not delete vulnerability indices, old alerts or original AIDE findings to improve a score.

This is accepted scoped remediation and temporary NAS mitigation with reconstruction source. A fresh complete environment rebuild/restore and sustained final audit remain separate unfinished parent gates. Publication does not close them.
