# PLEX-01 service wiring

[Component](../README.md) · [Bundle](../BUNDLE.json) · [Native proof](../verification.json)

Observed on 4 November 2026: Rocky Linux 10.2, kernel `6.12.0-211.69.1.el10_2.x86_64`, 16 logical CPUs and 15.3 GiB guest-visible memory. systemd 257 (257-23.el10_2.2.rocky.0.1-gb237c67).

The state column is the dated native manager snapshot. Disabled and inactive states can be intentional. Vendor-managed rows are reference only. Base files and drop-ins are separate; later overrides govern the effective service.


Retained AIDE differences remain security findings in Phoenix. A native failed state for that integrity check is preserved alongside its active schedule and original evidence; it is not cleared by staging or source matching.


Playback has no matching local acquisition tunnel. Its library watcher calendar override and guarded update/activation schedules are distinct from downloader privacy controls.

| Native fragment | Description or directive | Manager state / enablement | Source |
|---|---|---|---|
| `ElasticEndpoint.service` | ElasticEndpoint | active / enabled | [Source](../vendor-observed/ElasticEndpoint.service) (vendor reference) |
| `clamav-freshclam.service.d/daemon-recovery.conf` | StartLimitIntervalSec=0; Restart=on-failure; RestartSec=300 | active / enabled | [Source](../units/shared/clamav-freshclam.service.d/daemon-recovery.conf) |
| `daemon-application-recovery.service` | Bounded recovery for explicitly registered failed applications | inactive / static | [Source](../../unattended-workflows/daemon-application-recovery.service) |
| `daemon-application-recovery.timer` | Check failed applications independently of Phoenix | active / enabled | [Source](../../unattended-workflows/daemon-application-recovery.timer) |
| `daemon-coverage-guard.service` | Validated and rate-limited Wazuh collection recovery | inactive / static | [Source](../units/shared/daemon-coverage-guard.service) |
| `daemon-coverage-guard.timer` | Check and recover Enterprise Wazuh collection every five minutes | active / enabled | [Source](../units/shared/daemon-coverage-guard.timer) |
| `daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf` | ExecCondition=/usr/local/sbin/daemon-update-permit | inactive / static | [Source](../units/shared/daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf) |
| `daemon-integrity-triage.service` | Read-only attribution of AIDE differences to RPM file records | inactive / static | [Source](../../unattended-workflows/daemon-integrity-triage.service) |
| `daemon-integrity-triage.timer` | Daily integrity attribution without accepting baselines | active / enabled | [Source](../../unattended-workflows/daemon-integrity-triage.timer) |
| `daemon-iptv-feeds.service.d/expansion.conf` | TimeoutStartSec=900 | inactive / static | [Source](../units/plex/daemon-iptv-feeds.service.d/expansion.conf) |
| `daemon-media-library-activation.service` | Activate replaced libraries in reviewed media auxiliary services | inactive / static | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.service) |
| `daemon-media-library-activation.timer` | Periodic guarded media auxiliary library activation | active / enabled | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.timer) |
| `daemon-plex-media-watch.timer.d/90-reliable-calendar.conf` | OnBootSec=; OnBootSec=90s; OnStartupSec=; OnActiveSec=; OnUnitActiveSec=; OnUnitInactiveSec=; OnCalendar=; OnCalendar=*-*-* *:*:00; AccuracySec=5s; Persistent=true | active / enabled | [Source](../units/plex/daemon-plex-media-watch.timer.d/90-reliable-calendar.conf) |
| `daemon-plex-stable-update.service` | Official Plex stable release check and guarded update | inactive / static | [Source](../../../../automation/internet-update-readiness/units/daemon-plex-stable-update.service) |
| `daemon-plex-stable-update.timer` | Check Plex stable releases every six hours | active / enabled | [Source](../../../../automation/internet-update-readiness/units/daemon-plex-stable-update.timer) |
| `dnf-makecache.service.d/90-daemon-bounded-retry.conf` | StartLimitIntervalSec=2h; StartLimitBurst=3; TimeoutStartSec=10min; Restart=on-failure; RestartSec=5min | inactive / static | [Source](../units/shared/dnf-makecache.service.d/90-daemon-bounded-retry.conf) |
| `elastic-agent.service` | Elastic Agent is a unified agent to observe, monitor and protect your system. | active / enabled | [Source](../vendor-observed/elastic-agent.service) (vendor reference) |

Runtime prerequisites are the exact executables, accounts, groups, configurations and paths named by these files. **MISSING from this component:** application/worker installation, protected site inputs and fragment-owner base definitions not represented above. The parent runbook defines activation/stop/rollback order. No current service or schedule was started by staging.

Required fragment-owner base definitions outside this bundle: `clamav-freshclam.service`, `daemon-enterprise-security-update.service`, `daemon-iptv-feeds.service`, `daemon-plex-media-watch.timer`, `dnf-makecache.service`. Restore them through their OS/application or existing implementation inputs before activation.
