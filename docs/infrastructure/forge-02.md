# Forge-02

[Home](../../README.md) · [Network](../showcase/network-map.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Forge-02 is the Dell R430 second Proxmox host. Earlier discovery called it an R640; installation and accepted inventory identify the R430. It is joined to Forge-01, with an Arrakis-hosted witness. [Common compute guide](forge.md), [Forge-01](forge-01.md).

## Current recovery boundary

After the October 27 restart, Forge-02 management remains unavailable. Current RelayX carrier is up but LACP is defaulted without collecting/distributing; the host root cause and boot stage are unverified. The accepted installation and enrollment evidence below is historical. The offline-host backup hold remains effective. Expanded backup validation is deployed on the controller, but this host's exporter cannot yet be updated or accepted. See [current status](../CURRENT-STATUS.md).

## Hardware, OS and storage

Two Xeon E5-2690 v3, 24 physical cores / 48 threads; recorded 192 GB ECC memory. Four 2 TB HDDs behind PERC H730P Mini present roughly 6 TB. RAID 5 is owner-confirmed, not independently controller-CLI verified. The recorded disks have about 57,000 hours; passing SMART counters are not a remaining-life prediction.

Proxmox was installed from official verified 9.2-1 media, then upgraded from signed repositories to 9.2.21. The physical reboot accepted kernel 7.0.14-25-pve. Layout: ext4/LVM, 128 GiB root, 8 GiB swap, roughly 128 GiB free VG reserve and 5.2 TiB thin VM storage. This avoids placing ZFS over an opaque hardware virtual disk. [Installation method, rehearsal, guards and verification](../runbooks/forge-02-proxmox-installation.md).

## Connections

`eno1 ↔ RelayX ether42` and `eno2 ↔ ether41` were the two accepted active 1 Gb members of `bond0` / `bond-forge02` before the failed October 27 restart. Both ends use 802.3ad, fast LACP, minimum one member and layer3+4 hashing. Six other configured members have no carrier. Aggregate capacity is 2 Gb across suitable flows; one normal flow is generally bounded by 1 Gb. The failed 10 Gb adapter remains excluded with its driver disabled. [Last accepted bond snapshot](../../implementations/proxmox/rebuild-inventory/bond-verification.json).

The host has VLAN-aware `vmbr0` and a management VLAN 80 subinterface. The switch evidence admits management VLAN 80 on this bond; host configuration of other guest VLANs is not proof the switch carries them. `vmbr2` is isolated and is not joined to Forge-01's same-named Sandbox bridge. Forge-02 has no fabricated capture bridge. [Connection register](connections.md).

## Cluster and workload scope

The cluster uses QUORUM-01 on Arrakis for its third vote. Automatic guest failover is disabled. Node-scoped read-only ISO and backup-recovery NFS access is accepted; writable VM-store coordination and wider placement acceptance are separate tasks. The original empty-host installation receipt is historical: the later [runtime outcome](../../assessments/full-infrastructure-restart/README.md) records a running guest. That guest was subsequently repaired and verified at the base-OS level, then cleanly shut down with automatic boot disabled. It remains staging, not a commissioned inference workload. [Actual build/repair source, acceptance and missing dependencies](../../implementations/local-inference-base/README.md). [Cluster implementation and ordered commands](../runbooks/forge-cluster-quorum.md).

## Enrollment and scripts

| Capability | Exact implementation / rationale |
|---|---|
| Host identity | [Certificate renewal source](../../implementations/proxmox/forge02/renew-proxmox-cert.py), existing-certificate mTLS, validates chain/key/name and retains prior certificate for application rollback |
| Read-only observation | [Forced observer](../../implementations/proxmox/forge02/host-observation.py), explicit inventory/package/coverage commands, source-restricted pinned SSH |
| Configuration recovery | [Source export](../../implementations/proxmox/forge02/host-config-export.py) encrypts before transfer; [controller collector](../../implementations/proxmox/forge02/host-config-backup.py) verifies decryption/archive membership and keeps five |
| Security | Wazuh, Fleet and exact-name authenticated logging have separate [enrollment and delivery acceptance](../runbooks/forge-02-enterprise-enrollment.md) |
| Host maintenance | [Update coordinator/worker](../../implementations/proxmox/hypervisor-updates/README.md), actual [script walkthrough](../reference/automation.md#hypervisor-and-enrollment-automation) |
| Rebuild input | [Cluster collector](../../implementations/proxmox/rebuild-inventory/collect_cluster.py), [readable guest resources](../../implementations/proxmox/rebuild-inventory/GUESTS.md) |

The enrollment runbook records paths, schedules, prerequisites, commands and limits. The configuration backup is not a tested bare-metal or guest restore. An encrypted archive without the separate recipient recovery key is insufficient.

## Operating and troubleshooting

```sh
pvecm status
corosync-qdevice-tool -s -v
cat /proc/net/bonding/bond0
pvesm status
systemctl is-active pveproxy pvedaemon pve-cluster wazuh-agent elastic-agent rsyslog
systemctl status daemon-proxmox-cert-renew.timer --no-pager
```

If only one bond member remains, distinguish degraded capacity from complete loss. If both are up but guest networking fails, check actual VLAN transport on RelayX and guest bridge/tag. Do not broaden the trunk just because a guest is configured. If a storage definition appears in cluster configuration, verify its `nodes` scope, actual mount and intended write ownership.

## Acceptance and rollback

Installation accepted either-member failure and final reboot, later enrollment accepted trusted HTTPS and logging, and a temporary isolated guest passed local restore checks. These are different tests. Cluster host loss, broader guest networking and automatic recovery remain unaccepted. [Accepted guest procedure](../../implementations/proxmox/guest-acceptance/README.md), [cluster stop/rollback conditions](../runbooks/forge-cluster-quorum.md#recovery-and-stop-conditions). Reverting one side of LACP or restoring an old cluster database can break unrelated active state; use coordinated current checkpoints.

## Native switch-health coverage

The [RelayX observer v2](../../implementations/relayx-health/README.md) now includes the Forge-02 two-active-member Ethernet bond in its native five-minute health messages. Dynamic membership, indexed receipts and Phoenix show the current reported/carrier count. This does not replace LACP distributing state, storage or application acceptance. The transition changed observation only; no bond, VLAN, mount, firewall or firmware setting changed.

## October 28: backup input coverage and Phoenix R69.4

[Source, exact upgrade/rebuild inputs, native proof, screenshot and rollback](../../implementations/monitoring/hypervisor-config-coverage/README.md). Forge-01's real encrypted archive passes expanded coverage for network includes, shared modules and service drop-ins; five copies remain. Forge-02's controller validator is prepared, while its offline exporter and recovery acceptance remain pending. Phoenix now opens selected dependency evidence in place and retains the reason behind unknown coverage. An actual host restore remains untested.
