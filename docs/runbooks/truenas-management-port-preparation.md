# Additional server: verified PowerEdge R430 inventory

Read-only inspection completed 2026-10-25 UTC. This system was initially described and labeled as an R640. Its live SMBIOS identifies **Dell PowerEdge R430**, consistent with the observed Xeon E5 v3 platform. Earlier R640 references describe the initial assumption, not verified hardware. Switch labels and the local onboarding directory retain their historical name pending a coordinated naming decision; no production rename was performed during inspection.

## Measured hardware

| Component | Live inventory |
|---|---|
| CPU | Two Intel Xeon E5-2690 v3, 12 cores each; 24 cores / 48 threads total |
| Memory | Six 32 GB DDR4 modules, 192 GB installed, configured at 2133 MT/s; multi-bit ECC reported |
| Controller | Dell PERC H730P Mini / MegaRAID SAS-3 3108 |
| Physical disks | Four Toshiba MG04ACA200N, approximately 2 TB each, 7200 RPM |
| Disk observations | All report SMART passed; 57,131–57,358 power-on hours; 30–36 C at observation |
| OS-visible storage | One approximately 6 TB hardware-controller virtual disk |
| Boot layout | Entire virtual disk used for TrueNAS boot-pool; boot-pool ONLINE with no reported ZFS errors |
| Networking | Four onboard Broadcom BCM5720 1 GbE ports, four Intel I350 1 GbE ports, two Broadcom BCM57810 10 GbE ports |
| Active links | eno2 on RelayX 41 and eno1 on RelayX 42, each 1 Gbps; no bond; 10 GbE links down |
| Graphics | Matrox management VGA; no hardware video-transcoding GPU observed |
| Installed OS | TrueNAS 25.10.7; BIOS 2.16.0 observed, not claimed current |
| Workloads | No TrueNAS data pools, apps or VMs; SSH enabled/running |

SMART passed is a point-in-time health result, not a lifetime guarantee. No long tests, stress tests or controller writes were performed. Four 2 TB drives and a 6 TB virtual disk do not by themselves prove the RAID level; that remains unverified because no controller-management utility was installed. OS-visible boot free space is not a configured shareable TrueNAS data pool.

## Access verification and corrected discovery

The TrueNAS login page was verified in Chromium. DHCP/MAC and bridge entries associate the primary NIC with port 41 and the secondary with port 42, both untagged management VLAN 80. Enterprise certificate trust and a deliberate addressing/DNS plan remain unimplemented. The first SSH host key was pinned after checking the known management MAC; administrative public-key access now succeeds as root. No credentials or keys are included here.

An earlier device named TruNas2 was a Dell iDRAC DHCP client, identified by its vendor class. Its incomplete DHCP handshake through Caladan's bond was unrelated to the newly reachable TrueNAS operating system. Caladan's four active members on ports 35/36/39/40 were preserved. Reserved trunks 41/42 were converted to access ports with ingress filtering and normal hardware forwarding. Protected local checkpoints support rollback.

## Assessment — proposal, not deployed

This server adds substantial compute and RAM. The preferred next evaluation is a second hypervisor for Range/exercise capacity, allowing workloads to move away from the existing enterprise host. Isolated restore verification is another possible use, with management and backup credentials kept outside untrusted exercise guests. A second host alone is not automatic high availability; quorum, recovery paths, storage independence and acceptance tests must be designed explicitly.

Before repurposing: decide its role, verify existing configuration/data preservation requirements, review the PERC RAID layout, plan separate boot and workload storage, and evaluate SSD-backed VM storage plus the installed 10 GbE adapter. The aged HDDs should not become the only recovery copy. Reinstalling an OS or changing RAID is a separate authorized operation; neither was performed.

If retained as a NAS, fix the boot/data separation and controller presentation before creating production pools. TrueNAS documents separate boot/storage requirements and recommends direct disk access rather than hardware RAID abstraction: https://cdn.truenas.com/docs/scale/gettingstarted/tnhardwareguide/ . Dell platform reference: https://i.dell.com/sites/doccontent/shared-content/data-sheets/en/Documents/DE9CHNE47509-PowerEdge-R430-Spec-Sheet.pdf .

This inspection does not establish expected VM counts, IOPS, sustained transfer rates or Plex transcoding capacity. No workload benchmarks were run and no hardware purchase or migration is approved by this assessment.


Current deployment: [Forge-02 unattended Proxmox installation and LACP](forge-02-proxmox-installation.md). The original assessment above is historical.
