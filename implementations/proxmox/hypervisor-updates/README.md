# Guarded Forge updates and Phoenix R69

> **Current overlay — 29 October 2026:** [Updated host worker, native membership policy, tests and exact deployment/rollback instructions](../../monitoring/collector-autonomy/README.md). Current operation uses the explicitly configured online node set and native quorum, not an assumed vote count. The initial topology, installers and dated two-host acceptance below are historical; do not apply them to present membership. No quorum override or reboot was performed by this repair.


System context: [forge-01](../../../docs/infrastructure/forge-01.md) · [forge-02](../../../docs/infrastructure/forge-02.md) · [arrakis](../../../docs/infrastructure/arrakis.md) · [caladan](../../../docs/infrastructure/caladan.md) · [phoenix](../../../docs/infrastructure/phoenix.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

Forge-02 was absent from the scheduled Enterprise updater, and Proxmox packages were outside its Debian-security scope. This adds a serialized Proxmox cycle, independent configuration replicas and visible results for both hosts. It runs without an interactive operator or coding assistant.

![Actual deployed Phoenix update panel](phoenix-updates.png)

Captured 2026-10-25 from the authenticated Updates workspace. The image shows the real enabled schedule, successful first cycle, both platform versions and Forge-01's pending kernel activation. It contains no account identifiers, public/VPN addresses, credentials or personal media. Installed software and running software are deliberately separate.

## Deployed behavior

- Controller timer: Saturday 05:30 America/New_York, up to 15 minutes jitter, persistent after downtime. Order: Forge-02, 60-second observation, Forge-01.
- Shared controller update lock and per-host package lock prevent overlap with the existing Enterprise updater.
- Only signed Debian Trixie/Trixie updates/Trixie security and Proxmox Trixie no-subscription candidates. Proxmox major version remains 9; Debian major version remains 13. Held packages and removals are rejected. Requested versions are checked after installation.
- Required: verified current critical recovery set and matching Caladan replica under 48 hours old; fresh host configuration archive under one hour old; successful decrypt/archive validation; matching encrypted copy on Arrakis; full three-vote quorum; healthy core/security services; no active Proxmox tasks; clean package database; SSH validation; more than 4 GiB root headroom.
- Every host receives its own encrypted configuration backup before its update. Arrakis retains five source-encrypted copies per host after digest verification. This is independent storage, not an offline backup or proof of a successful full host restore.
- No automatic reboot. Guest states and SSH authentication policy must match before/after. Installation or acceptance failure stops the next host; packages are not automatically downgraded.
- Read-only observations every five minutes: platform version, running/newest installed kernel, maintenance hold, dated update receipt, timer and last service result. Publication uses the existing dashboard writer lock and preserves unrelated evidence timestamps and file permissions.
- Cerberus, RelayX, NAS appliances, Range and Sandbox are outside this cycle. This does not update every third-party security agent or application.

First cycle: both hosts healthy, zero eligible package changes, full quorum preserved, guest states unchanged, configuration replicas verified. Forge-02 runs 7.0.14-25-pve. Forge-01 runs 7.0.14-22-pve with 7.0.14-25-pve installed; it needs planned guest-aware kernel activation. See `acceptance.json` and `browser-verification.json`. No host reboot, disruptive failover or restore test was performed.

## Source and reconstruction prerequisites

| File | Purpose |
|---|---|
| worker.py | Fixed host-side observe/update protocol, package policy and acceptance |
| observe.py | Read-only installed/running version and result observation |
| controller.py | Serialized cycle, backup gates, independent replicas, schedule observations and publication |
| install-host.py | Standalone root installer on each Forge host; restricted public key and retained authorization checkpoint |
| install-controller.py | Standalone controller installer; starts observation only, leaves installation timer disabled |
| install-phoenix.py | R68.1-to-R69 overlay, data publication hook, static UI release and rollback checkpoint |
| install-watchdog.py | Add the read-only observer to bounded freshness recovery; never triggers installations |
| panel.js | Actual Updates UI, freshness, schedule, receipts and kernel activation |
| test_worker.py / test_controller.py | Nine tests covering trust/release policy, quorum, active jobs, recovery membership/age and backup path boundaries |

Prerequisites: the accepted two-node Proxmox 9 / Debian 13 cluster with independent quorum witness; Python 3 and `python3-apt` on the hosts; Node.js syntax checker and Phoenix R68.1 on the controller; functioning pinned management SSH; and the existing verified recovery/configuration-backup services. Installers run locally on their target and do not require private operations Python helpers.

The deployment uses the existing controller address, host addresses and Arrakis path embedded in source. Review and change these together for a different environment. SSH pins must come from an already authenticated management channel, not an unverified `ssh-keyscan` result.

Required configuration-backup commands on the controller:

- `/usr/local/sbin/daemon-forge01-config-backup`
- `/usr/local/sbin/daemon-forge02-config-backup`

The existing [backup collector](../forge02/host-config-backup.py) and [source exporter](../forge02/host-config-export.py) document the Forge-02 component. Forge-01 uses its own recipient/key directory, host target, forced export command, output directory and receipt. Do not reuse a private key or rename only one consumer. Required receipt schema is exercised in `controller.py`: successful decryption and archive checks, timestamp, basename and SHA-256. Recipient private keys remain in the protected controller store; the critical controller VM recovery copy is a prerequisite to recover them.

**Remaining reconstruction gaps:** this component does not create the pre-existing critical VM recovery pipeline or prove an isolated rebuild of it. Those producers must create `/var/lib/daemon/off-arrakis-recovery/latest/manifest.json` and `/var/lib/daemon/caladan-replica/current.json` on Forge-01. Missing or inconsistent evidence blocks updates. Do not invent successful receipts to bypass the gate. A complete clean-environment rebuild remains unverified.

## Ordered installation

1. Copy this reviewed directory to each target through the established authorized management path. Preserve the source files together. Confirm cluster/quorum and management access before editing.
2. On the controller, create the dedicated action identity if it does not already exist. Never overwrite an existing identity:

```sh
sudo install -d -m 700 /opt/daemon/secrets/hypervisor-updates
sudo test ! -e /opt/daemon/secrets/hypervisor-updates/id_ed25519
sudo ssh-keygen -t ed25519 -N '' -f /opt/daemon/secrets/hypervisor-updates/id_ed25519 -C daemon-hypervisor-updates
```

3. Transfer **only** its `.pub` file to each host. On Forge-02, then Forge-01, run the corresponding command from this source directory:

```sh
sudo python3 install-host.py --name forge-02 --public-key-file /root/hypervisor-updates.pub
sudo python3 install-host.py --name forge-01 --public-key-file /root/hypervisor-updates.pub
```

Run each command on its named host, not both commands on the same host. The installer checks local identity. It preserves existing authorized keys and grants only the fixed worker command from the controller's address; no caller-selected shell or package list is accepted. The key is restricted, without forwarding or a PTY. Because Proxmox shares authorized keys, matching existing entries are retained without duplication.

4. Build a `known_hosts` file from verified host public keys, keyed by each target address. On the controller:

```sh
sudo python3 install-controller.py --known-hosts-file /root/verified-forge-known-hosts
sudo systemctl start daemon-hypervisor-updates.service
sudo systemctl show daemon-hypervisor-updates.service -p Result -p ExecMainStatus
```

The first cycle can install eligible packages; it is not a dry run. If any gate fails, inspect the protected receipts and resolve the cause before scheduling. Current local host identity/machine ID, secrets, generated authorized keys, backup files and raw logs do not belong in Git.

5. Only after acceptance passes, enable autonomous installation:

```sh
sudo systemctl enable --now daemon-hypervisor-updates.timer
sudo systemctl start daemon-hypervisor-update-observer.service
sudo python3 install-phoenix.py
sudo python3 install-watchdog.py
```

On the deployed environment these steps already passed. Phoenix Updates must show both hosts, enabled next-run schedule, dated results, independent-copy evidence and explicit kernel activation status. Existing guest operation authorization is unchanged.

## Acceptance, maintenance and failure handling

```sh
python3 -m unittest discover -s . -p 'test_*.py'
sudo systemctl is-active daemon-hypervisor-updates.timer daemon-hypervisor-update-observer.timer
sudo systemctl show daemon-hypervisor-updates.service -p Result -p ExecMainStatus
```

In Phoenix, verify both names, correct running/installed kernels, current observation time, dated installation result and no browser errors. Desktop and mobile panel visibility were tested. A green observation is not proof that the weekly cycle just installed updates. Read-only observation does not refresh APT metadata.

Maintenance hold: create `/etc/daemon/hypervisor-updates.pause` on the controller to block the cycle, or on a host to block that host's installation. Observation continues. Remove the file deliberately after maintenance. Disable the installation timer to stop future scheduled runs; this does not cancel an active package transaction. Never kill `dpkg` to roll back.

Controller receipts: `/opt/daemon/state/phoenix/hypervisor-update-cycle-current.json` and `hypervisor-updates-current.json`. Host receipts and protected transaction checkpoints: `/var/lib/daemon/hypervisor-updates/`. Failed gates stop rollout and appear in Phoenix; no claim of automatic remediation is made for a package/cluster failure.

## Rollback

Disable `daemon-hypervisor-updates.timer` to stop future installations. Keep observation enabled while investigating. Remove only the dedicated forced-command key if retiring this integration, preserving all other keys and cluster access. Retain recipient keys and configuration archives.

For Phoenix, use `phoenix-deployment.json`: restore the saved `daemon-internet-update-control` and point the static web symlink to the recorded R68.1 release. Stop the new observer or remove its publication hook before retiring its dashboard field. Verify the old UI and publisher. The host/controller installers preserve prior host files and authorized keys under their reported checkpoints.

Package rollback is a separate assessed recovery operation. This automation does not promise safe downgrade of every Proxmox package, automatic guest HA, or a tested bare-metal restore. Keep a known-good bootable kernel and the verified recovery copies until maintenance acceptance is complete.

The existing freshness watchdog now covers this observer (15-minute maximum evidence age, 15-minute recovery cooldown, three collector attempts per day). It can restart only collection, never an update transaction. A failed host observation remains unavailable until new evidence arrives.
