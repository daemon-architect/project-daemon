# Media update acceptance and engineering-host audit coverage

> Subsequent acceptance, October 23: the native unattended media window and newer installed-kernel activations are complete. [Current source, runbook and dated verification](../media-kernel-remediation/README.md). Earlier measurements below remain historical.


> **Later activation acceptance:** Both remaining media guests passed coordinated reboot, service, mount and API checks. Phoenix shows zero confirmed pending reboots. Earlier pending-activation and torrent-check statements below are historical; future unattended execution remains separate. [Acceptance and limits](../media-activation/README.md).

## Media: enabled schedules are not successful executions

All three media OS timers were enabled, but their last services had `Result=exec-condition`: the safety-permit gate had skipped execution. Their older completion receipts therefore were not fresh acceptance. Current recovery gates and short-lived permits passed. After repository-preview and disk checks, the existing guarded systemd services were started one host at a time.

All three completed with exit zero and new receipts. Plex, Radarr, Sonarr, Prowlarr, Seerr and SABnzbd returned HTTP 200 on their actual local/bound endpoints. A first SABnzbd probe used an incorrect assumed loopback endpoint; inspection of its real listener corrected the test. No configuration change was needed.

At the installation checkpoint, all three reported reboot required and no restart had been performed. Later on 21 October, Plex underwent a coordinated graceful reboot; its changed boot identity, active service, HTTP 200, readable media path and cleared reboot requirement were verified. Media Ops and Download activation subsequently passed; see the acceptance link above. See the [Plex activation receipt](../../evidence/plex-activation-2026-10-21.json). Automatic reboots remain disabled. Tests are bounded health checks, not playback/download acceptance or complete security certification.

The earlier preview included candidates not installed by the final security transaction. Actual receipts/package versions are authoritative; the downloader transaction installed five glibc packages and did not install the previewed new kernel. A subsequent security-only dry run returned `Nothing to do` on all three with then-current cached metadata. This does not establish why the earlier candidate selection differed, or prove every package is current. These were operator-triggered executions of the timer's service; the next unattended timer firing remains distinct acceptance.

### Reproduce the operational check

On each media host:

1. Inspect `systemctl show daemon-enterprise-security-update.service -p Result -p ExecMainStatus -p ActiveState` and `systemctl list-timers daemon-enterprise-security-update.timer`. A successful timer configuration alone is not acceptance.
2. Inspect the existing local recovery/permit evidence. Run `/usr/local/sbin/daemon-update-permit`; stop on nonzero. Never bypass or edit it to force an update.
3. Confirm free root and boot space, repository trust, required service health and current backups. Preview with `dnf --refresh --assumeno upgrade --security --exclude=plexmediaserver --exclude=wazuh-agent`. Review package changes/removals before proceeding.
4. Run `systemctl start daemon-enterprise-security-update.service` on one host, then verify its service result and `/var/lib/daemon/enterprise-updates/latest.json`. Preserve detailed transaction logs locally.
5. Verify actual application endpoints and fresh independent SSH access. Repeat on the next host only after acceptance. A reboot-required result means a coordinated activation window is still needed.

`existing_media_security_updater.py` captures the existing implementation used, not a new deployment or a standalone replacement for its unit, permit gate and recovery dependencies. Do not invoke it directly to evade ExecCondition. The installed script excludes Plex and Wazuh packages and does not automatically reboot. Recovery is through validated VM backups; do not blindly downgrade glibc or kernels.

## Git and operations audit gap

Both engineering guests lacked auditd and audit-log forwarding into Wazuh. Installed only auditd, audispd-plugins and libauparse0t64, with no removals and needrestart in list-only mode. Added 13 targeted watches per host: security/identity configuration and existing network metadata paths. Configurations and credentials were not changed or read into the publication.

Execution order as root on each reviewed guest:

1. `python3 install_audit_minimal.py` — verifies the exact simulated package set and installs it. Stop on any unexpected dependency/removal.
2. `python3 audit_metadata_followup.py` — eight security/identity watches; refuses an existing managed destination.
3. `python3 network_metadata_audit.py` — existing network metadata paths only; five per host here.
4. `python3 audit_collect.py` — backs up the Wazuh configuration, rejects duplicate shared collectors, validates the audit log input and restarts only that Wazuh agent. Restores the original configuration if activation fails.

Both test events reached existing Wazuh rule 120560; auditd, SSH and agents remained active with zero audit loss/backlog. Test files were removed. No new manager rules or restart were needed. See the network-metadata-audit implementation for the harmless test and targeted rule rollback. Collector rollback restores its exact root-only checkpoint and restarts only the corresponding agent. Packages need not be removed to revert watches/collection; any removal requires a new dependency review.

No benchmark score increase is claimed from these receipts alone. Remaining role-dependent baseline findings need separate review, especially boot partitioning, required services, authentication and firewall controls.
