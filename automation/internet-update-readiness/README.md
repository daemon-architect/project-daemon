# Autonomous update readiness and Plex stable releases

Deployed on 18 October 2026. Scheduled checks and permit enforcement are active; installation is intentionally held during the Arrakis encryption migration. This is not evidence that every Enterprise system is patched.

![Update readiness](../../docs/screenshots/phoenix-update-readiness.png)

## Schedule, ownership and operator experience

CTRL runs `daemon-internet-update-control.timer` every 15 minutes (boot delay two minutes, jitter 30 seconds). [coordinator.py](coordinator.py) reads existing update receipts, evaluates recovery evidence, and issues root-owned, machine-bound update permits expiring in 25 minutes. [guard.py](guard.py) fails closed for absent, expired, invalid or writable-by-others permits and for a local maintenance marker.

The existing core rollout, media OS update timers, Seerr updater and CTRL live-TV updater now check the permit before execution. The existing core rollout covers its established Enterprise scope; this change does not silently enroll every inventory machine. Native Radarr, Sonarr and Prowlarr application updaters are not newly gated by this permit mechanism. Cerberus and RelayX remain manual-update only. Automatic reboot is not introduced.

Phoenix Operate and Records show [the panel](panel.js): owner, gate reason, latest outcome, pending reboot, stale evidence, and CISA known-exploited vendor matches. A vendor match requires installed-version and exposure analysis; it is not proof of an affected host. The coordinator caches the official feed daily and sends a local `EnterpriseUpdateReadiness` warning through MON's existing Alertmanager. Email is not enabled by this work.

## Plex pipeline

[plex_update.py](plex_update.py) checks the official public Linux feed every six hours, at 00/06/12/18:20 plus up to ten minutes jitter. It compares the running server identity with the stable release. A major-version change holds for compatibility review.

For an actual update it requires a valid permit, zero authenticated playback sessions, at least 5 GiB root headroom, an active service, no package transaction, the configured official HTTPS repository with signature checks, exact RPM name/version/architecture, a valid signature, ClamAV with fresh definitions and a clean scan. Permit and sessions are rechecked immediately before installation. Local preferences are preserved in a protected checkpoint. Running version and authenticated API health must pass afterward. Secrets remain in the protected host files and memory; they are not emitted in status.

No silent downgrade or automatic VM restore is performed after failure. A failed health check remains a failure with protected logs and the retained recovery copy available for deliberate recovery. The live upgrade branch has **not** been exercised: the installed release already matched `1.43.4.10903-e5521bd8c` during acceptance.

## Recovery gate and current stop conditions

The core gate requires the exact expected recovery VM set, matching source/latest set, verified replica status, and source completion within 48 hours. Media checks require recent completed backup evidence, an archive file and matching successful backup log. Media checks are not full isolated restore tests.

At deployment the core replica gate failed and recent media backup checks were unsatisfied. Existing backup files were present; this does not mean there were no backups. Three media OS receipts report pending reboots. These are explicit remaining acceptance requirements. A full current WAN exposure audit was not completed by this change.

`/etc/daemon/internet-update-policy.json` currently has `maintenance_hold=true`. After migration completion, verify storage mounts, application health, recovery copies, dependencies and playback before clearing that hold once. Automatic migration-completion detection is **not** implemented. Normal permitted cycles thereafter require no assistant invocation. Do not disable the recovery check to accelerate updates.

## Installed files and rebuild contract

| Source | Destination / owner |
|---|---|
| guard.py | `/usr/local/sbin/daemon-update-permit` on CTRL and the three media hosts |
| coordinator.py | `/usr/local/sbin/daemon-internet-update-control` on CTRL |
| plex_update.py | `/usr/local/sbin/daemon-plex-stable-update` on Plex |
| panel.js | Existing Phoenix frontend integration fragment |

Scripts are root-owned mode 0700. Policy and permits are mode 0600. The private policy contains `maintenance_hold`, `forge_address`, `monitor_address` and a `hosts` array with `name`, `role`, `address`, optional `vmid`, `units` and `receipts`. Use verified inventory and pinned SSH identities; no credentials belong in exported examples. This coordinator contains deployment-specific VM IDs and storage names, which must be reconciled before reuse elsewhere.

On gated services, `/etc/systemd/system/<service>.d/50-daemon-update-permit.conf` contains:

```ini
[Service]
ExecCondition=/usr/local/sbin/daemon-update-permit
```

The coordinator oneshot runs `/usr/bin/python3 /usr/local/sbin/daemon-internet-update-control`, with a five-minute timeout, umask 0077 and Nice 10. Plex's oneshot runs `/usr/bin/python3 /usr/local/sbin/daemon-plex-stable-update`, timeout 45 minutes, umask 0077, Nice 10 and idle IO scheduling. Its persistent timer uses `OnCalendar=*-*-* 00,06,12,18:20:00` and `RandomizedDelaySec=10min`.

Read-only operating checks:

```sh
# CTRL
systemctl status daemon-internet-update-control.timer --no-pager
systemctl show daemon-internet-update-control.service -p Result -p ExecMainStatus
# Plex
systemctl status daemon-plex-stable-update.timer --no-pager
systemctl show daemon-plex-stable-update.service -p Result -p ExecMainStatus
# Offline policy tests from this directory
python3 -m unittest discover -s . -p test_policy.py
```

Expected: scheduled timers, recent receipts and honest held/ready/attention states. Never treat a held permit or pending reboot as successful patch activation. UI evidence expires after 30 minutes. Seven offline tests cover permits, version parsing and exact/fresh recovery sets. The live current-release check and browser panel passed; actual package installation and rollback remain untested.

Rollback preserves the maintenance gate first. Disable the new Plex timer and coordinator timer, retaining denied permits and local maintenance markers while examining checkpoints under `/var/lib/daemon/internet-updates-checkpoints/`. Restore prior files and systemd drop-ins only under an explicit maintenance plan; removing guards blindly would permit older unattended jobs to run. Preserve protected logs and preferences. This publication deliberately excludes credentials, raw private deployment files and whole frontend snapshots.
