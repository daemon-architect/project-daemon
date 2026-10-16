# Media verification and staging operations

[Project home](../../README.md) · [Source and offline tests](../../automation/media-checkpoints/README.md)

## Placement and prerequisites

Runs on Media Ops, separately from the Plex playback host and downloader. The observed production source matched the published copies on 16 October 2026 UTC:

| Published source | Deployed path | SHA-256 |
|---|---|---|
| `automation/media-checkpoints/import.py` | `/usr/local/sbin/daemon-x3-import` | `4169b554bb583bf299f4bffd831d5117d7cfc049abb52bb2628fd5b5c458fd96` |
| `automation/media-checkpoints/supervisor.py` | `/usr/local/sbin/daemon-staging-supervisor` | `3143c4e978de01f80a06947ffffe5820d4dc37b47e37ebbe0b45c96b94051739` |

Requires Python 3, `file`, ClamAV with signatures younger than 72 hours, mounted `/srv/media` and `/srv/downloads`, Sonarr configuration at `/var/lib/media-automation/sonarr/config.xml`, the private configuration `/etc/daemon/x3-import.json`, and `/usr/local/lib/daemon/sab_snapshot.py`. Protected settings are provisioned locally; their contents are excluded from Git.

## Read-only operating checks

Run on Media Ops through its established administrative access:

```bash
systemctl status daemon-x3-import.timer daemon-x3-reclaim.timer daemon-staging-supervisor.timer
systemctl show daemon-x3-import.service daemon-x3-reclaim.service daemon-staging-supervisor.service -p Id -p ActiveState -p Result
findmnt --target /srv/media
findmnt --target /srv/downloads
df -h /srv/media /srv/downloads
sha256sum /usr/local/sbin/daemon-x3-import /usr/local/sbin/daemon-staging-supervisor
```

At verification all three timers were active. The importer was processing, while reclamation and supervisor were idle with successful results. An inactive one-shot service between timer runs is normal. A timer being active does not establish that jobs are progressing.

Inspect these **private local** receipts without exporting job paths or titles:

| Receipt | Meaning |
|---|---|
| `/var/lib/daemon/x3-import/current.json` | Latest batch outcome, held reasons and counts |
| `/var/lib/daemon/x3-import/file-progress.json` | Source identity, signature-version and digest checkpoints |
| `/var/lib/daemon/x3-import/copy-progress.json` | Last verified destination checkpoint |
| `/var/lib/daemon/staging-supervisor/current.json` | Mounts, worker state, progress, retry limits and inventory freshness |
| `/var/lib/daemon/x3-reclaim/job-*.json` | Separate delivery/reclamation decisions |

Use Phoenix's staging detail to distinguish incomplete downloads, security inspection, copying, verified delivery and reclamation. Free space alone cannot identify which stage is blocked.

## Acceptance and stop conditions

A batch passes only when its own receipt supports the result. The historic repaired job completed 45 files and reclaimed 23,466,908,023 bytes; this is not evidence that the full backlog is clear. See the [dated aggregate receipt](../../evidence/recovery-and-media-20261015.json).

Stop manual recovery when mounts are unavailable, source/destination identities change, the scanner self-check fails, destination ownership is uncertain, or retries are exhausted. Do not delete checkpoints to force progress. Repeated manual starts can bypass the intent of retry limits. The worker's 120-second budget is checked between expensive operations; individual antivirus operations may take longer, bounded by their own timeout and the service's 30-minute timeout.

## Deployment and rollback boundaries

This repository does not yet contain the complete protected configuration, `sab_snapshot`, reclamation implementation or systemd unit bundle. A clean-room deployment from these two files is **not supported**. Exact full installation procedure: **MISSING** pending a reviewed dependency bundle.

The production change retained a local checkpoint at `/var/lib/daemon/checkpoints/media-copy-1792113869`. Before rollback, verify its contents and hashes, pause relevant scheduling in a maintenance window, let active work finish, restore only the changed scripts, then re-enable the prior schedules and verify new receipts. Restoring code does not restore deleted staging files or revert library contents. Exact rollback commands are intentionally not invented from an uninspected backup layout.
