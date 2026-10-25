# Forge-02 enterprise enrollment

Verified 2026-10-25 UTC, following the [unattended installation](forge-02-proxmox-installation.md). The original enrollment began as a standalone host. Forge-02 is now a member of the [DAEMON cluster](forge-cluster-quorum.md); automatic guest failover is not enabled.

## What is operational

| Capability | Deployed behavior | Acceptance evidence |
|---|---|---|
| HTTPS identity | Enterprise CA certificate; private key stays on Forge-02 | HTTPS 200 with hostname and chain validation from controller |
| Certificate renewal | Daily timer; renew within seven days of expiry using the host certificate | Forced renewal succeeded, timer enabled |
| Phoenix inventory | Restricted SSH observation every minute; stale after three minutes | Current host verified; stale-input test becomes unknown |
| Dependency model | RelayX LACP association, local storage and Arrakis-provided NFS mounts | Arrakis is the provider of ISO/backup mounts, not Forge-02 |
| Services | Named Proxmox HTTPS entry | Existing service collector reports HTTP 200 |
| Wazuh | Agent 4.14.9, matched to manager 4.14.9 | Manager reports FORGE-02 active |
| Security Onion Fleet | Elastic Agent with DAEMON Enterprise policy | Server reports online with matching policy |
| Logging | Exact-name mutual TLS to LOG, with bounded persistent retry queue | Unique receipt found at LOG and searchable in Security Onion |
| Coverage recovery | Existing five-minute guard, jitter, cooldown and bounded retry policy | Initial configuration check healthy; no changes needed |
| Passive vulnerability inventory | Added to enterprise package-assessment roster | Restricted package-metadata collection succeeded; not a claim of zero vulnerabilities |
| Configuration recovery | Daily encrypted export to controller on the other physical host; five copies | First archive decrypted and checked without extracting files |
| Recovery sources | Existing Arrakis ISO and backup shares mounted read-only | Both active; runtime mount options confirm read-only; after joining, Forge-02 uses ISO-FORGE02 and BACKUP-RECOVERY |

The encrypted configuration backup is not a guest backup or a tested full-machine restore. No guests have been deployed here. It also is not an offline or geographically independent recovery copy.

## Trust boundaries and implementation

Phoenix uses a dedicated SSH key whose server-side authorized-key entry is restricted to the controller source and a forced observation command. It cannot open a shell or forward ports. The host script accepts only the empty inventory request, `packages`, and `coverage`; other commands fail. Package collection reads a fixed list of OS/package database files, never guest notes or credentials.

The inventory observer reports core services, version, memory, storage, configured and active bond members, and failed units. The model labels successful checks as current observations, not guarantees of future uptime. An unreachable or old producer becomes unknown. A fresh failed backup receipt is shown as failed. The physical mapping is verified from installation evidence; it does not pretend to be continuous switch-counter verification.

The certificate renewer uses the existing certificate and private key for mTLS to the issuing CA. It validates the renewed chain, public-key match, subject and SAN before replacing the certificate. The previous certificate is retained and restored if application installation fails. CA signing credentials never reside on the hypervisor. The enterprise root still must be trusted by each administrative client.

Wazuh agent enrollment kept its identity in protected stores. The manager allows the exact new source for agent traffic; open remote enrollment remains disabled. Agent remote commands and active response are disabled. The official 4.14.9 Debian package was fetched over HTTPS and checked against its official package-index SHA-256. A missing `lsb-release` dependency was resolved after a zero-removal package simulation. The existing resource-limited coverage guard validates and recovers collection with a maximum of three attempts per day and a cooldown.

The Security Onion-generated installer was transferred over pinned SSH, checked against the source digest, and run locally. Its temporary transfer key had an expiry, exact source restriction and forced file-read command. That key was removed afterward. Only the new enterprise endpoint was added to the endpoint allowlist. Installer files and logs that might contain enrollment material were removed after completion.

## Scheduled operations and commands

On Forge-02:

```sh
systemctl status daemon-proxmox-cert-renew.timer
systemctl start daemon-proxmox-cert-renew.service
systemctl status daemon-logging-cert-renew.timer
systemctl status daemon-coverage-guard.timer
systemctl is-active pveproxy pvedaemon pve-cluster wazuh-agent elastic-agent rsyslog
pvesm status
findmnt /mnt/pve/ISO-FORGE02
findmnt /mnt/pve/BACKUP-RECOVERY
```

On the controller:

```sh
systemctl status daemon-forge02-observer.timer
systemctl start daemon-forge02-observer.service
systemctl status daemon-forge02-config-backup.timer
systemctl start daemon-forge02-config-backup.service
systemctl start daemon-phoenix-model.service
```

The backup timer runs daily at 03:45 with up to fifteen minutes of jitter and persistent catch-up. It encrypts on the source before transfer. The controller validates decryption and archive membership in a temporary directory under `/run`, retains only encrypted copies, and prunes beyond five only after a new valid backup exists. It does not restore or extract the archive during routine checks. The separate recipient key must remain available for recovery; copying only the encrypted archives is insufficient.

## Source map

Actual deployed scripts are in [the implementation directory](../../implementations/proxmox/forge02/README.md): certificate renewal, forced read-only observation, encrypted configuration export and backup collection. Narrow patches capture the model, Fleet inventory, package-assessment and coverage-receipt changes. These are site-specific implementations: review management identities, paths and existing versions before reuse. No bootstrap passwords, agent keys, private keys or installer tokens are published.

Deployment order is: establish and pin management access; issue and validate certificate; install renewal timer; establish restricted observer identity and pin host key; validate observation output; update service catalog and model; enroll Wazuh and Fleet; configure exact-name TLS logging; verify receipt delivery; install backup recipient and restricted transport; test encrypted backup; then enable schedules. The native service units, deployment entry points and verification commands belong to those respective hosts, not a laptop.

## Storage findings and limits

The four-disk PERC virtual disk is RAID 5, independently confirmed with the controller CLI on 2026-10-25. Current SMART reads pass on all four Toshiba HDDs. They have approximately 57,000 hours; reported reallocated sectors, offline uncorrectable sectors and interface CRC counters are zero. These observations are not stress tests or a prediction of remaining life.

RAID 5 preserves capacity but is not the preferred choice for high random-write VM workloads. Four-disk RAID 10 would trade roughly 6 TB usable for roughly 4 TB and generally improve mixed VM write behavior. No array conversion or reinstall was performed. The official Dell PERCCLI archive was SHA-256 verified and its extracted binary scanned clean with ClamAV before execution. Controller and battery report Optimal, with 100% battery charge and no replacement required. Physical-disk write caching was disabled; controller WriteBack remained configured and the virtual disk remained online. All core/security services and hostname-validated HTTPS 200 passed afterward. These checks are not a power-loss test.

Read-only verification: `perccli64 /c0/v0 show all J` and `perccli64 /c0/bbu show all J`. The applied command was `perccli64 /c0/v0 set pdcache=Off`. Original policy is checkpointed locally; reverting with `pdcache=On` would reintroduce the unverified drive-cache power-loss risk.

The filesystem/LVM layout remains 128 GiB root, 8 GiB swap, roughly 128 GiB unallocated VG reserve and roughly 5.2 TiB thin VM storage. The broken 10 Gb adapter remains disabled. Two 1 Gb LACP members are active; six configured ports have no carrier.

Arrakis exports use NFSv3/TCP, matching the existing host. An initial NFSv4.2 attempt was rejected by the NAS; an NFSv3 attempt exposed its exact-client allowlist. The new host was added to only the ISO and backup exports, preserving existing clients. Read-only is enforced by Forge-02's mount options; this is not a claim of server-side read-only permission for that client. The existing writable VM disk export was not attached, preventing accidental independent access to the same guest disks before cluster and VM-ID coordination.

## Rollback and next acceptance gates

Checkpoints retain original model/coverage code, service catalog and NAS export client lists. Reverse an enrollment in dependency order: stop its timer, detach its consumer, remove only its host/key/peer entry, validate the remaining configuration, then reload the affected service. Never restore an entire old firewall/NAS configuration over unrelated subsequent changes. Existing guests and protected management routing were not changed.

Remaining work: guest placement and guest-VLAN commissioning; witness security enrollment and independent backup; writable shared VM-storage ownership; guest backup policies once guests exist; applying the guarded automatic-update policy to the new physical host; and a full isolated host-recovery exercise. No automatic reboot or claim of HA is included. A second host should not be treated as a resilient two-node cluster without a sound quorum and failure-domain design.

Update-policy limit: the inspected scheduled installer selects trusted Debian-Security origins only. It does not cover Proxmox repository packages. Forge-02 is not yet enrolled for scheduled installation; package assessment is not evidence of automatic patch installation.
