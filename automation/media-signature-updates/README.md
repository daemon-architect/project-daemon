# Automatic media-host antivirus signature updates

Verified on 19 October 2026 on the Plex, media automation and download hosts. All three use the existing vendor FreshClam daemon, official database mirror, explicit `Checks 12` (one scheduled check every two hours), boot enablement and a systemd restart-on-failure policy with a five-minute delay. The alternate one-shot timer remains disabled to avoid competing updaters. Provider cooldowns and connectivity can delay successful updates; a configured schedule does not prove current signatures.

Plex and the download host had inactive, disabled updaters and ten-day-old signatures. Their existing one-shot updater refreshed definitions successfully before the daemon was enabled. The media automation host already had the daemon enabled; its schedule and failure recovery were standardized. No media application or VM was restarted.

## Implementation

[configure.py](configure.py) contains the deployed configuration procedure. Prerequisites: an existing RPM-based ClamAV installation with `/etc/freshclam.conf`, the official mirror, vendor `clamav-freshclam.service`, and an inactive disabled alternate timer. Unexpected scope fails before configuration changes. This script does not install packages or configure virus scanning schedules.

Run from an authorized root session on each approved target:

```bash
sudo python3 configure.py
systemctl is-enabled clamav-freshclam.service
systemctl is-active clamav-freshclam.service
systemctl show clamav-freshclam.service -p Restart -p RestartUSec
clamscan --version
sudo journalctl -u clamav-freshclam.service --since today --no-pager
```

Expected: enabled, active, restart on failure, five-minute retry delay and current signature version. Inspect updater logs locally; do not publish raw logs or configuration. Automatic signature updates do not automatically scan every file.

Before changes, configuration, existing drop-in and service state are retained under `/var/backups/daemon/clamav-signatures/<checkpoint>/`. The emitted receipt identifies the exact checkpoint. To roll back, restore that checkpoint's `freshclam.conf`, restore its previous drop-in if present or remove only the newly created `daemon-recovery.conf` if it was absent, restore SELinux labeling, reload systemd, and restore the recorded enablement/running state from `before.json`. Do not change application services or unrelated updater configuration. A failed deployment requires inspecting its checkpoint and actual service state before rerunning.

## Scan results and scope

[Verification receipt](public-verification.json) confirms configuration and subsequent targeted ClamAV scans using database version 28158 dated 19 October. All three targeted scans completed with exit zero, zero detections and zero reported errors. Scope: local administration executable directories, systemd/cron persistence directories and temporary directories. Scan file-size and scan-size bounds were 64 MiB and 128 MiB. These checks did not scan complete media libraries, NAS pools, all application dependency trees or backups and do not establish absence of compromise.

Related read-only triage found no supplied miner indicators in checked processes, running-binary samples, filenames and selected persistence files. A scoped seven-day Security Onion query returned no matching miner indicators; telemetry coverage was separately confirmed. This was a bounded investigation, not full disk or memory forensics.

## Manual access

ClamAV has no separately deployed web interface here. Use the host terminal:

```bash
clamscan --version
sudo clamscan --recursive --infected -- /path/to/check
```

This scan reports findings without deleting files. Avoid copying example paths without selecting the intended scope. The official [ClamAV scanning guide](https://docs.clamav.net/manual/Usage/Scanning.html) describes scanner options; [signature management](https://docs.clamav.net/manual/Usage/SignatureManagement.html) covers updates.

## Remaining automation work

Validate download-completion and import scanning end to end; establish bounded scheduled executable/persistence scanning where absent; add signature-age, update-failure and last-scan evidence to Phoenix; evaluate scanning upload/software staging and restore candidates. Keep malware training artifacts isolated from Enterprise cleanup. Do not enable blanket on-access scanning of large media/NAS volumes without throughput and availability validation.
