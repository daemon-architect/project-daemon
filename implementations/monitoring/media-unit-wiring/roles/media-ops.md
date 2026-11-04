# MEDIA-OPS-01 service wiring

[Component](../README.md) · [Bundle](../BUNDLE.json) · [Native proof](../verification.json)

Observed on 4 November 2026: Rocky Linux 10.2, kernel `6.12.0-211.69.1.el10_2.x86_64`, 4 logical CPUs and 7.4 GiB guest-visible memory. systemd 257 (257-23.el10_2.2.rocky.0.1-gb237c67).

The state column is the dated native manager snapshot. Disabled and inactive states can be intentional. Vendor-managed rows are reference only. Base files and drop-ins are separate; later overrides govern the effective service.


Retained AIDE differences remain security findings in Phoenix. A native failed state for that integrity check is preserved alongside its active schedule and original evidence; it is not cleared by staging or source matching.


The active Seerr automatic-release override selects v3.5.1. Base v3.5.0 paths remain fallback inputs; the service description was corrected to stay version-neutral. The updater also requires the recorded user-runtime dependency. Keep the host egress guard ahead of request/indexer applications.

| Native fragment | Description or directive | Manager state / enablement | Source |
|---|---|---|---|
| `ElasticEndpoint.service` | ElasticEndpoint | active / enabled | [Source](../vendor-observed/ElasticEndpoint.service) (vendor reference) |
| `clamav-freshclam.service.d/daemon-recovery.conf` | StartLimitIntervalSec=0; Restart=on-failure; RestartSec=300 | active / enabled | [Source](../units/shared/clamav-freshclam.service.d/daemon-recovery.conf) |
| `daemon-aide-check.service` | Scoped enterprise file integrity check | failed / static | [Source](../units/shared/daemon-aide-check.service) |
| `daemon-aide-check.timer` | Daily scoped enterprise file integrity check | active / enabled | [Source](../units/shared/daemon-aide-check.timer) |
| `daemon-application-recovery.service` | Bounded recovery for explicitly registered failed applications | inactive / static | [Source](../../unattended-workflows/daemon-application-recovery.service) |
| `daemon-application-recovery.timer` | Check failed applications independently of Phoenix | active / enabled | [Source](../../unattended-workflows/daemon-application-recovery.timer) |
| `daemon-coverage-guard.service` | Validated and rate-limited Wazuh collection recovery | inactive / static | [Source](../units/shared/daemon-coverage-guard.service) |
| `daemon-coverage-guard.timer` | Check and recover Enterprise Wazuh collection every five minutes | active / enabled | [Source](../units/shared/daemon-coverage-guard.timer) |
| `daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf` | ExecCondition=/usr/local/sbin/daemon-update-permit | inactive / static | [Source](../units/shared/daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf) |
| `daemon-integrity-triage.service` | Read-only attribution of AIDE differences to RPM file records | inactive / static | [Source](../../unattended-workflows/daemon-integrity-triage.service) |
| `daemon-integrity-triage.timer` | Daily integrity attribution without accepting baselines | active / enabled | [Source](../../unattended-workflows/daemon-integrity-triage.timer) |
| `daemon-media-egress-guard.service` | Fail-closed outbound guard for media applications; keep local UI available | active / enabled | [Source](../units/media-ops/daemon-media-egress-guard.service) |
| `daemon-media-library-activation.service` | Activate replaced libraries in reviewed media auxiliary services | inactive / static | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.service) |
| `daemon-media-library-activation.timer` | Periodic guarded media auxiliary library activation | active / enabled | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.timer) |
| `daemon-media-navigation-health.service` | Verify media browser navigation isolation over trusted local HTTPS | inactive / static | [Source](../../../media-navigation-recovery/daemon-media-navigation-health.service) |
| `daemon-media-navigation-health.timer` | Check media browser navigation after boot and every five minutes | active / enabled | [Source](../../../media-navigation-recovery/daemon-media-navigation-health.timer) |
| `daemon-media-proton-gate.service` | Gate media request and download services on verified Proton egress | inactive / static | [Source](../units/shared/daemon-media-proton-gate.service) |
| `daemon-media-proton-gate.service.d/40-media-egress-guard.conf` | Requires=daemon-media-egress-guard.service; After=daemon-media-egress-guard.service | inactive / static | [Source](../units/media-ops/daemon-media-proton-gate.service.d/40-media-egress-guard.conf) |
| `daemon-media-proton-gate.timer` | Run media Proton fail-closed gate every 15 seconds | active / enabled | [Source](../units/shared/daemon-media-proton-gate.timer) |
| `daemon-media-provenance.service` | Compare installed media applications with checked publisher bundles | inactive / static | [Source](../../publisher-provenance/units/daemon-media-provenance.service) |
| `daemon-media-provenance.timer` | Daily media publisher-file verification | active / enabled | [Source](../../publisher-provenance/units/daemon-media-provenance.timer) |
| `daemon-plex-library-safety.service.d/anime.conf` | ReadWritePaths=/srv/media/Anime | inactive / static | [Source](../units/media-ops/daemon-plex-library-safety.service.d/anime.conf) |
| `daemon-plex-library-safety.timer` | Continue media library security checks every five minutes | active / enabled | [Source](../units/media-ops/daemon-plex-library-safety.timer) |
| `daemon-seerr-auto-update.service` | Seerr stable release check and guarded automatic update | inactive / static | [Source](../../../seerr-guarded-updates/daemon-seerr-auto-update.service) |
| `daemon-seerr-auto-update.service.d/50-daemon-update-permit.conf` | ExecCondition=/usr/local/sbin/daemon-update-permit | inactive / static | [Source](../units/media-ops/daemon-seerr-auto-update.service.d/50-daemon-update-permit.conf) |
| `daemon-seerr-auto-update.service.d/65-runtime-dependency.conf` | Requires=user@2805.service; After=user@2805.service | inactive / static | [Source](../units/media-ops/daemon-seerr-auto-update.service.d/65-runtime-dependency.conf) |
| `daemon-seerr-auto-update.timer` | Daily guarded Seerr update check | active / enabled | [Source](../../../seerr-guarded-updates/daemon-seerr-auto-update.timer) |
| `daemon-seerr-compatibility.service` | Preserve Seerr navigation recovery and internal CA access | inactive / static | [Source](../units/media-ops/daemon-seerr-compatibility.service) |
| `daemon-staging-supervisor.service` | Plex staging health and bounded worker recovery | inactive / static | [Source](../units/media-ops/daemon-staging-supervisor.service) |
| `daemon-staging-supervisor.timer` | Check Plex staging and recover eligible workers every minute | active / enabled | [Source](../units/media-ops/daemon-staging-supervisor.timer) |
| `daemon-watchlist-reconcile.service` | Reconcile removed Plex Watchlist items with unfinished Seerr requests | inactive / static | [Source](../../../maintenance/environment-update-restart/postboot-repairs/daemon-watchlist-reconcile.service) |
| `daemon-watchlist-reconcile.timer` | Check removed Plex Watchlist requests every three minutes | active / enabled | [Source](../../../maintenance/environment-update-restart/postboot-repairs/daemon-watchlist-reconcile.timer) |
| `dnf-makecache.service.d/90-daemon-bounded-retry.conf` | StartLimitIntervalSec=2h; StartLimitBurst=3; TimeoutStartSec=10min; Restart=on-failure; RestartSec=5min | inactive / static | [Source](../units/shared/dnf-makecache.service.d/90-daemon-bounded-retry.conf) |
| `elastic-agent.service` | Elastic Agent is a unified agent to observe, monitor and protect your system. | active / enabled | [Source](../vendor-observed/elastic-agent.service) (vendor reference) |
| `nginx.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / enabled | [Source](../units/media-ops/nginx.service.d/85-bounded-restarts.conf) |
| `prowlarr.service.d/40-media-egress-guard.conf` | Requires=daemon-media-egress-guard.service; After=daemon-media-egress-guard.service | active / disabled | [Source](../units/media-ops/prowlarr.service.d/40-media-egress-guard.conf) |
| `prowlarr.service.d/50-native-auto-update.conf` | ReadWritePaths=/opt/media-apps/Prowlarr; KillMode=process; TimeoutStopSec=30; RestartSec=10 | active / disabled | [Source](../units/media-ops/prowlarr.service.d/50-native-auto-update.conf) |
| `prowlarr.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / disabled | [Source](../units/media-ops/prowlarr.service.d/85-bounded-restarts.conf) |
| `radarr.service.d/20-media-store-access.conf` | SupplementaryGroups=media-store | active / disabled | [Source](../units/media-ops/radarr.service.d/20-media-store-access.conf) |
| `radarr.service.d/30-usenet-completed-import.conf` | ReadWritePaths=/srv/downloads/usenet/complete; SupplementaryGroups=usenet-import | active / disabled | [Source](../units/media-ops/radarr.service.d/30-usenet-completed-import.conf) |
| `radarr.service.d/40-media-egress-guard.conf` | Requires=daemon-media-egress-guard.service; After=daemon-media-egress-guard.service | active / disabled | [Source](../units/media-ops/radarr.service.d/40-media-egress-guard.conf) |
| `radarr.service.d/50-native-auto-update.conf` | ReadWritePaths=/opt/media-apps/Radarr; KillMode=process; TimeoutStopSec=30; RestartSec=10 | active / disabled | [Source](../units/media-ops/radarr.service.d/50-native-auto-update.conf) |
| `radarr.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / disabled | [Source](../units/media-ops/radarr.service.d/85-bounded-restarts.conf) |
| `seerr.service.d/30-internal-ca.conf` | Environment="NODE_EXTRA_CA_CERTS=/etc/daemon/seerr/internal-ca-bundle.pem" | active / disabled | [Source](../units/media-ops/seerr.service.d/30-internal-ca.conf) |
| `seerr.service.d/40-compatibility.conf` | Requires=daemon-seerr-compatibility.service; After=daemon-seerr-compatibility.service | active / disabled | [Source](../units/media-ops/seerr.service.d/40-compatibility.conf) |
| `seerr.service.d/40-media-egress-guard.conf` | Requires=daemon-media-egress-guard.service; After=daemon-media-egress-guard.service | active / disabled | [Source](../units/media-ops/seerr.service.d/40-media-egress-guard.conf) |
| `seerr.service.d/60-automatic-release.conf` | WorkingDirectory=/opt/daemon-seerr/v3.5.1-daemon-5d99cb5a9775/app; ExecStart=; ExecStart=/opt/daemon-seerr/v3.5.1-daemon-5d99cb5a9775/node /opt/daemon-seerr/v3.5.1-daemon-5d99cb5a9775/app/dist/index.js | active / disabled | [Source](../units/media-ops/seerr.service.d/60-automatic-release.conf) |
| `seerr.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / disabled | [Source](../units/media-ops/seerr.service.d/85-bounded-restarts.conf) |
| `sonarr.service.d/20-media-store-access.conf` | SupplementaryGroups=media-store | active / disabled | [Source](../units/media-ops/sonarr.service.d/20-media-store-access.conf) |
| `sonarr.service.d/30-usenet-completed-import.conf` | ReadWritePaths=/srv/downloads/usenet/complete; SupplementaryGroups=usenet-import | active / disabled | [Source](../units/media-ops/sonarr.service.d/30-usenet-completed-import.conf) |
| `sonarr.service.d/40-media-egress-guard.conf` | Requires=daemon-media-egress-guard.service; After=daemon-media-egress-guard.service | active / disabled | [Source](../units/media-ops/sonarr.service.d/40-media-egress-guard.conf) |
| `sonarr.service.d/50-native-auto-update.conf` | ReadWritePaths=/opt/media-apps/Sonarr; KillMode=process; TimeoutStopSec=30; RestartSec=10 | active / disabled | [Source](../units/media-ops/sonarr.service.d/50-native-auto-update.conf) |
| `sonarr.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / disabled | [Source](../units/media-ops/sonarr.service.d/85-bounded-restarts.conf) |
| `seerr.service` | Seerr media request service | active / disabled | [Source](../units/media-ops/seerr.service) |

Runtime prerequisites are the exact executables, accounts, groups, configurations and paths named by these files. **MISSING from this component:** application/worker installation, protected site inputs and fragment-owner base definitions not represented above. The parent runbook defines activation/stop/rollback order. No current service or schedule was started by staging.

Required fragment-owner base definitions outside this bundle: `clamav-freshclam.service`, `daemon-enterprise-security-update.service`, `daemon-plex-library-safety.service`, `dnf-makecache.service`, `nginx.service`, `prowlarr.service`, `radarr.service`, `sonarr.service`. Restore them through their OS/application or existing implementation inputs before activation.
