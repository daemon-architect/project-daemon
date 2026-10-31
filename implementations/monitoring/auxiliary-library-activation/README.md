# Guarded activation of replaced service libraries

Twelve media-host processes still mapped replaced Brotli libraries after packages were patched. Nine auxiliary services and three explicitly approved NetworkManager restarts now use the installed libraries. Plex, Seerr, Radarr, Sonarr, Prowlarr, SABnzbd and SSH retained their application processes. This clears the old-library process findings; newer kernel activation remains pending.

[Runbook and rollback](RUNBOOK.md) · [Actual source and native units](source/) · [Source paths/hashes](source-index.json) · [Dated acceptance](acceptance.json) · [Configuration schema](config.example.json) · [Automation reference](../../../docs/reference/automation.md)

## Automatic behavior

The new native timer runs at minutes 07, 22, 37 and 52 each hour, with persistent catch-up and up to 30 seconds jitter. It does not need an open browser or this assistant. The existing workflow observer discovered all three enabled schedules without a registry change. Their first natural timer runs passed with zero additional changes.

The root-owned worker is pinned to the current machine identity and three fixed units: `rngd.service`, `clamav-freshclam.service` and `fwupd.service`. It inspects active processes for replaced system-code mappings. Current, missing or inactive units are left alone. Dependency propagation, a running package/firmware client, protected application PID changes, restart failure, a stale new process or an exhausted retry budget stops/defer the operation. Each unit has a three-attempt daily ceiling and 15-minute cooldown. A failed restart remains a failed native job; existing observation and alarms retain it.

The unit has a 150-second deadline, 128 MiB memory budget, 20% CPU quota, private temporary files and a mostly read-only filesystem. Only its root-readable receipt/history directory is writable. It neither installs packages nor starts firmware updates. Existing native antivirus definition updating resumes through the same FreshClam service.

NetworkManager is **not in the scheduled allowlist**. Its one-shot activation followed explicit approval, fixed persistent wired-profile checks, comparison of application processes, persistent configuration and 63 sampled interface/route/rule states. No configuration or policy was changed. This sampling is not a continuous packet-loss measurement or proof of every client transaction. The separate script is a controlled maintenance tool, not a cron job.

## Current acceptance and remaining work

All three media hosts now report zero processes retaining replaced security libraries. Nine auxiliary changes and three approved network-daemon changes passed. Thirty-two tests passed: 17 new policy/notice tests and 15 preserved kernel/hold-policy regressions. Independent coverage still represents 19 sources, collector supervision and workflow execution are healthy, and the three original integrity findings remain visible.

Four kernel warnings remain: Forge and the three media guests have newer installed kernels. Forge runs `7.0.14-25-pve` with `7.0.14-26-pve` installed; the media guests run `6.12.0-211.68.1.el10_2.x86_64` with `6.12.0-211.69.1.el10_2.x86_64` installed. The warning formatter now distinguishes a newer installed kernel from a real reboot-marker file. No warning was cleared by deleting a marker or editing a receipt. No host or VM was rebooted. Forge also retains four replaced-code processes, including virtual TPMs; those were not restarted live.

This is an overlay for existing Rocky Linux media hosts and the existing Debian controller observer. It does not provision the media stack or a complete clean controller. Sustained seven-day operation, coordinated kernel/host activation and independent application/recovery acceptance remain separate work. No new software package was downloaded or installed.
