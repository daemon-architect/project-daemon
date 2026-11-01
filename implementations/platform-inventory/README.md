# Installed platforms and reconstruction prerequisites

[Build index](../../docs/IMPLEMENTATION.md) · [Phoenix build](../phoenix-clean-install/README.md) · [Dated machine-readable inventory](inventory-20261101.json)

Observed 1 November 2026 through existing authorized read-only paths. Versions and allocations are dated facts, not proposed replacements, performance measurements or proof that every role can yet be rebuilt. Memory below is OS-reported physical capacity; guest memory is configured MiB. Guest root filesystem usage is a separate observation from provisioned disk size. No power, installation, scan or production configuration change was performed to gather this inventory.

| Physical system | Installed platform | Processor and logical CPUs | Reported RAM bytes | Evidence limit |
|---|---|---|---|---|
| Forge-01 · Dell R630 | Debian 13 / Proxmox 9.2.24 / kernel 7.0.14-25-pve | 2 × E5-2690 v4; 28 physical / 56 logical | 270340571136 | Live PVE and local OS/DMI allowlist |
| Arrakis · Dell R730xd | TrueNAS 25.10.7 / kernel 6.12.105-production+truenas | E5-2698 v3; 32 physical / 64 logical | 270356312064 | Middleware system.info and OS |
| Caladan · chassis MISSING | TrueNAS 25.10.7 / same production kernel | E5-2630; 12 physical / 24 logical | 139335827456 | system.info and DMI did not identify chassis; no model guessed |
| Cerberus | OPNsense 26.7.6_3 / 15.1-RELEASE-p4 amd64 | i7-8550U; 8 logical | 34200326144 | Fixed local read-only commands |
| RelayX · CRS354-48P-4S+2Q+ | RouterOS 7.24.2 stable / mipsbe | MIPS 24Kc V7.4; 1 × 650 MHz | 67108864 | Read-only resource fields; export-completion timestamp only |

## Enterprise guests

All eleven listed guests were running and configured for boot at collection. Socket count defaults to one where the PVE configuration omits it; vCPU count equals configured cores × sockets. The full inventory records CPU type, machine/firmware, boot order, startup order, disk buses/settings and external-dependency flags. All listed guest boot disks use local-lvm; remote application datasets are separate dependencies, not inferred from boot disk allocation.

| Guest | OS | Running kernel | vCPU | RAM MiB | Allocated disks | Service placement |
|---|---|---|---:|---:|---|---|
| ARGUS-01 | Oracle Linux Server 9.8 | 6.12.0-207.111.5.6.el9uek.x86_64 | 16 | 64096 | efidisk0:4M, scsi0:500G | Security Onion network and host security visibility |
| DAEMON-CA-ISSUING | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-amd64 | 2 | 2048 | efidisk0:4M, scsi0:32G | Issuing PKI |
| DAEMON-LOG-01 | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-amd64 | 2 | 2048 | efidisk0:4M, scsi0:32G | Central log collection |
| DAEMON-MON-1 | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-amd64 | 2 | 4096 | efidisk0:4M, scsi0:32G | Monitoring and scheduled supervision |
| DAEMON-CTRL-01 | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-amd64 | 4 | 8192 | efidisk0:4M, scsi1:64G | Phoenix controller and evidence consumers |
| DAEMON-WAZUH-01 | Rocky Linux 9.8 (Blue Onyx) | 5.14.0-687.54.1.el9_8.x86_64 | 4 | 8192 | scsi0:60G | Enterprise Wazuh manager/indexer/dashboard |
| PLEX-01 | Rocky Linux 10.2 (Red Quartz) | 6.12.0-211.69.1.el10_2.x86_64 | 16 | 16384 | efidisk0:4M, scsi0:80G, scsi1:256G, tpmstate0:4M | Plex playback and library indexing |
| MEDIA-OPS-01 | Rocky Linux 10.2 (Red Quartz) | 6.12.0-211.69.1.el10_2.x86_64 | 4 | 8192 | efidisk0:4M, scsi0:80G, scsi1:128G, tpmstate0:4M | Media requests and acquisition orchestration |
| MEDIA-DOWNLOAD-01 | Rocky Linux 10.2 (Red Quartz) | 6.12.0-211.69.1.el10_2.x86_64 | 4 | 8192 | efidisk0:4M, scsi0:80G, scsi1:128G, tpmstate0:4M | VPN-restricted media download staging and checks |
| daemon-ops-01 | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-cloud-amd64 | 2 | 4096 | scsi0:32G | Authorized operations workspace |
| DAEMON-GIT-01 | Debian GNU/Linux 13 (trixie) | 6.12.113+deb13-cloud-amd64 | 4 | 8192 | efidisk0:4M, scsi0:128G | Private Git engineering and publication workspace |

## Repeat the collection

Do not execute bulk commands from a repository with unreviewed changes. Run each fixed collector locally through the already authenticated management path; redirect its bounded JSON into a protected local evidence directory. The two PVE collectors require Forge root, Python 3, `pvesh` and the established guest-agent policy:

```sh
python3 collect_pve_resources.py > /root/protected-evidence/pve-resources.json
python3 collect_pve_platforms.py > /root/protected-evidence/pve-platforms.json
```

They query only the fixed eleven-VM Enterprise cohort. They never read guest notes, authentication, shared-folder names, full volume paths, MACs or UUIDs. An unavailable guest agent remains unavailable; do not enable more guest-agent authority to fill a report. For Argus, LOG and CA the observation used the existing authenticated shell to read `/etc/os-release`, `uname -r`, `uname -m` and `findmnt -n -o FSTYPE /`; no authentication setting changed.

On each TrueNAS host using its existing administrative shell:

```sh
python3 collect_nas_platform.py > /root/protected-evidence/nas-platform.json
```

The collector parses JSON `midclt call system.info`. `midclt call system.version` returns a scalar string on this installation and must not be assumed JSON. Missing chassis fields remain MISSING. On Cerberus, fixed read-only commands are `opnsense-version`, `uname -r`, `uname -m`, `sysctl -n hw.model`, `sysctl -n hw.ncpu` and `sysctl -n hw.physmem`. On RelayX, use `/system/resource/print` over the existing protected management path and select only version, board, architecture, CPU count/frequency, total-memory and total-hdd-space; do not export a raw router configuration.

Create `/root/protected-evidence` locally if needed with mode 0700. These commands do not install or restart anything. Review actual results and addresses before publication; fixed field selection is a boundary, not complete outbound sanitization.

## Dependency and build order

1. Restore reviewed native switch/firewall policy, local management/DNS and protected remote access. Their current versions do not imply firmware rollback or permission to run updates.
2. Bring up storage with its protected unlock material, datasets and exported mount dependencies; then accept local Forge storage and startup policy. Caladan's configured four-member 1 Gb LACP is distinct from current negotiated member state. No hypothetical NIC is shown as installed.
3. Provision the PKI and log/monitoring dependencies before their consumers. Build Phoenix base with locally supplied trusted certificate/password, then local brokers, model, inventory and service-directory plumbing. Configure the [static Atlas metadata](../phoenix-clean-install/providers/network-definitions/README.md) separately from observed inventory. Validate identity recovery through the native isolated worker.
4. Follow the existing [system handbooks](../../docs/infrastructure/README.md), [implementation index](../../docs/IMPLEMENTATION.md) and each linked exact role source. Media mounts, provider credentials, PKI recovery and security manager data are protected prerequisites supplied separately.
5. Pass native tests, source integrity, real browser and isolated boot/application recovery, then dependency return after the candidate's graceful reboot. Stop on missing identity, untrusted TLS, stale evidence or unknown ownership. Never infer whole-role reconstruction from an installed OS.

This inventory closes OS/hardware/allocation gaps; it does **not** supply missing NAS pool recreation, every role's application installer, production credentials or complete whole-environment acceptance. Those remain explicit reconstruction gates. Rollback for this collection means removing only its local output; it changed no system.
