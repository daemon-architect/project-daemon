# Forge-02: unattended Proxmox installation and LACP

Verified 2026-10-25 UTC. This supersedes the deployment proposal in [the original hardware assessment](truenas-management-port-preparation.md); that assessment remains historical evidence.

Current integration status: Forge-02 is joined to the [DAEMON cluster](forge-cluster-quorum.md), has [Enterprise enrollment](forge-02-enterprise-enrollment.md), and passed [isolated guest serial/terminal/restore checks](../../implementations/proxmox/guest-acceptance/README.md). The [Forge-02 handbook](../infrastructure/forge-02.md) consolidates current relationships. The installation-stage pending list below is historical; the linked enrollment record identifies completed work and remaining gates.

## Deployed hardware and operating system

The new compute host is a Dell PowerEdge R430, despite its initial R640 description. It has two Xeon E5-2690 v3 CPUs (24 physical cores / 48 threads), 192 GB ECC memory, and a PERC H730P Mini presenting approximately 6 TB from four 2 TB HDDs. The RAID level has not been independently verified. Earlier SMART checks passed, but the disks have approximately 57,000 operating hours; they must not hold the only recovery copy.

Proxmox VE 9.2 was installed in UEFI mode from the verified official 9.2-1 ISO, replacing an empty TrueNAS installation after checking that it had no data pools, apps or VMs. The ISO SHA-256 was `4e88fe416df9b527624a175f24c9aa07c714d3332afb1ee3dbf3879573ef2c6c`. Official signed repositories then upgraded the system to pve-manager 9.2.21. A physical reboot verified running kernel 7.0.14-25-pve, all three core Proxmox services active and no failed systemd units.

Storage uses ext4/LVM over the existing hardware-controller virtual disk: 128 GiB root, 8 GiB swap, approximately 128 GiB free VG reserve and approximately 5.2 TiB thin provisioning. This avoids layering ZFS over opaque hardware RAID. No guests or shared storage have been commissioned on this host yet.

## Installation without iDRAC

The existing operating system provided authorized SSH access. The official installer kernel and initramfs were staged in RAM with the ISO embedded using the installer's supported RAM/PXE path. A local answer file supplied unattended installation settings. A restricted SSH recovery channel retained the same host identity on the same machine; private material was never exported.

Before touching the physical disk, an isolated QEMU rehearsal installed to a sparse virtual disk in UEFI mode. The rehearsal then booted its installed disk and passed SSH and HTTPS checks. Physical installation required exact model, disk size/controller, NIC identity and UEFI guards. Only after those guards passed was the official installer loaded with kexec and entered through an orderly shutdown. The resulting installation was booted from its real disk and verified. There was no interactive installer or timed fallback.

This is an implementation record, not a generic unattended disk-erasure script. The site-specific guard values, private answer, SSH keys and credential files are deliberately excluded. Repeating the method requires fresh hardware/data-preservation checks and a new isolated rehearsal. Do not reuse hardware guards on a different server.

## Network and dependency path

```mermaid
flowchart LR
  C[Management clients] --> R[RelayX management VLAN]
  R ==>|ether42 to eno1| B[Forge-02 bond0]
  R ==>|ether41 to eno2| B
  B --> V[VLAN-aware vmbr0]
  V --> M[Tagged management interface]
  M --> P[Proxmox HTTPS and SSH]
```

All eight working 1 Gb NICs are configured as bond0 slaves: eno1 through eno4 and enp5s0f0 through enp5s0f3. Only eno1 and eno2 currently have physical carrier. RelayX bond-forge02 has ether42 and ether41 as its members. The switch bridge reports hardware offload.

Both ends use IEEE 802.3ad with fast LACP, minimum one active link and layer3+4 hashing. MTU is 1500. The host uses a VLAN-aware vmbr0 and a tagged management subinterface. The new switch bond currently carries management VLAN only; configuring guest VLANs in the host does not make those VLANs available through the switch. An isolated vmbr2 has no physical uplink. No capture bridge was fabricated from Forge-01's separate TAP path.

Current aggregate link capacity is 2 Gb/s across suitable concurrent flows, generally up to 1 Gb/s for a single flow. Six configured ports have no carrier; they are not six additional active links. Each connected switch member was independently disabled and restored during a controlled test: SSH, gateway reachability and HTTPS 200 survived either member failure. The final reboot retained both active members.

The broken BCM57810 10 Gb adapter remains excluded. Its bnx2x driver is blacklisted and was verified absent after the updated-kernel reboot. Caladan's existing four-port bond was not changed.

## Management, updates and verification

A permanent management address outside the dynamic DHCP pool replaced the temporary discovery address in the host interfaces and hosts files. Cerberus now supplies the corresponding A and PTR records. Its configuration was checkpointed, validated from Unbound's working directory and reloaded with `reload_keep_cache`. Direct DNS queries confirmed both records; existing Forge-01 resolution still worked. No firewall, VPN or DHCP-scope change was part of that DNS operation.

Root SSH accepts public-key authentication, with password and keyboard-interactive SSH authentication disabled. The administrative web credential remains in protected local storage and is not part of this repository. The web endpoint returned HTTP 200; that check bypassed certificate trust and therefore does not prove enterprise PKI trust. Trusted certificate issuance remains a separate integration item.

Debian repositories use HTTPS. The official Proxmox no-subscription repositories use the documented HTTP transport with signed repository verification; signature verification was not disabled. The upgrade simulation reported zero removals, and the actual package upgrade completed successfully before the final reboot.

Run the accompanying read-only script on the host to inspect the same core checks. It prints no network addresses or credentials. DNS validation additionally requires an explicit query to the designated resolver, rather than relying on the host's own hosts file.

## Rollback and remaining acceptance

Protected switch and host configuration checkpoints were retained locally. Network rollback must be coordinated across switch VLAN membership, bond members, management VLAN and host interfaces; reverting only one side can sever access. The previous empty operating system was replaced, so OS rollback would require a reinstall, not merely a configuration restore.

**Historical installation checkpoint:** the host was standalone at this stage. Subsequent cluster/quorum, certificate, monitoring and Phoenix integration are documented in the current links above; broader storage and guest-placement acceptance remains scoped separately. A second Proxmox host alone is not high availability. Do not join a two-node cluster and claim fault tolerance without an independently assessed quorum and recovery design.
