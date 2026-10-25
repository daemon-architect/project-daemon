# Current guest resources and OS evidence

Observed October 25, 2026. All 41 guests currently reside on Forge-01. All 11 running guest OS versions were verified; 30 stopped guest/template OS versions remain unverified in this collection. Names are not OS evidence.

| Guest | State | vCPU | RAM GiB | Verified OS |
|---|---|---:|---:|---|
| ARGUS-01 | running | 16 | 62.5938 | Oracle Linux Server 9.8 |
| DAEMON-PHX-CANARY-01 | stopped | 1 | 0.25 | MISSING — powered off/unverified |
| KALI | stopped | 8 | 32 | MISSING — powered off/unverified |
| DAEMON-CA-ROOT | stopped | 1 | 1 | MISSING — powered off/unverified |
| DAEMON-CA-ISSUING | running | 2 | 2 | Debian GNU/Linux 13 (trixie) |
| DAEMON-LOG-01 | running | 2 | 2 | Debian GNU/Linux 13 (trixie) |
| DAEMON-MON-1 | running | 2 | 4 | Debian GNU/Linux 13 (trixie) |
| DAEMON-CTRL-01 | running | 4 | 8 | Debian GNU/Linux 13 (trixie) |
| DAEMON-WAZUH-01 | running | 4 | 8 | Rocky Linux 9.8 (Blue Onyx) |
| PLEX-R9-RECOVERY | stopped | 8 | 16 | MISSING — powered off/unverified |
| MEDIA-OPS-R9-RECOVERY | stopped | 4 | 8 | MISSING — powered off/unverified |
| MEDIA-DOWNLOAD-R9-RECOVERY | stopped | 2 | 4 | MISSING — powered off/unverified |
| PLEX-01 | running | 16 | 16 | Rocky Linux 10.2 (Red Quartz) |
| RANGE-CTL-01 | stopped | 4 | 8 | MISSING — powered off/unverified |
| MEDIA-OPS-01 | running | 4 | 8 | Rocky Linux 10.2 (Red Quartz) |
| MEDIA-DOWNLOAD-01 | running | 4 | 8 | Rocky Linux 10.2 (Red Quartz) |
| daemon-ops-01 | running | 2 | 4 | Debian GNU/Linux 13 (trixie) |
| DAEMON-GIT-01 | running | 4 | 8 | Debian GNU/Linux 13 (trixie) |
| RANGE-TPL-DEBIAN13 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-TPL-WINSERVER | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-TPL-WIN11 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-DC-01 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-DC-02 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-SRV-APP01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-SRV-DB01 | stopped | 2 | 4 | MISSING — powered off/unverified |
| RANGE-SRV-FILE01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-DMZ-WEB01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-WKS001 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-WKS002 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-LNX001 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-RED01 | stopped | 2 | 4 | MISSING — powered off/unverified |
| RANGE-SENSOR01 | stopped | 2 | 4 | MISSING — powered off/unverified |
| RANGE-LAB-WAZUH01 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-SRV-SCAN01 | stopped | 4 | 8 | MISSING — powered off/unverified |
| RANGE-SRV-OPENBSD01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-SRV-FREEBSD01 | stopped | 2 | 4 | MISSING — powered off/unverified |
| RANGE-SBX-LNX01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-SBX-LNX02 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-SBX-JUICE01 | stopped | 2 | 2 | MISSING — powered off/unverified |
| RANGE-SBX-META01 | stopped | 1 | 1 | MISSING — powered off/unverified |
| SO3-REHEARSAL-ISOLATED | stopped | 16 | 62.5938 | MISSING — powered off/unverified |

See [complete resource/dependency evidence](cluster-inventory.json) for disk slots, storage IDs, firmware, CPU model, startup, bridge/VLAN and agent settings. `maxdisk` is the Proxmox resource metric, not the sum of all attached guest disks. No disks or guest backups are included.
