# MEDIA-DOWNLOAD-01 service wiring

[Component](../README.md) · [Bundle](../BUNDLE.json) · [Native proof](../verification.json)

Observed on 4 November 2026: Rocky Linux 10.2, kernel `6.12.0-211.69.1.el10_2.x86_64`, 4 logical CPUs and 7.4 GiB guest-visible memory. systemd 257 (257-23.el10_2.2.rocky.0.1-gb237c67).

The state column is the dated native manager snapshot. Disabled and inactive states can be intentional. Vendor-managed rows are reference only. Base files and drop-ins are separate; later overrides govern the effective service.


Retained AIDE differences remain security findings in Phoenix. A native failed state for that integrity check is preserved alongside its active schedule and original evidence; it is not cleared by staging or source matching.


This host currently has its own active acquisition tunnel. The declared tunnel/policy/guard/lease ordering keeps acquisition fail-closed. Binding input is supplied locally; application credentials and provider configuration remain separate.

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
| `daemon-encrypted-archive-cleanup.service` | Remove confirmed failed password-protected downloads | inactive / static | [Source](../units/media-download/daemon-encrypted-archive-cleanup.service) |
| `daemon-encrypted-archive-cleanup.timer` | Check failed encrypted downloads every five minutes | active / enabled | [Source](../units/media-download/daemon-encrypted-archive-cleanup.timer) |
| `daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf` | ExecCondition=/usr/local/sbin/daemon-update-permit | inactive / static | [Source](../units/shared/daemon-enterprise-security-update.service.d/50-daemon-update-permit.conf) |
| `daemon-integrity-triage.service` | Read-only attribution of AIDE differences to RPM file records | inactive / static | [Source](../../unattended-workflows/daemon-integrity-triage.service) |
| `daemon-integrity-triage.timer` | Daily integrity attribution without accepting baselines | active / enabled | [Source](../../unattended-workflows/daemon-integrity-triage.timer) |
| `daemon-media-download-cert-reload.service` | Reload media downloader after private certificate renewal | inactive / static | [Source](../../../media-certificate-renewal/units/daemon-media-download-cert-reload.service) |
| `daemon-media-download-cert-reload.timer` | Verify downloader serves current certificate | active / enabled | [Source](../../../media-certificate-renewal/units/daemon-media-download-cert-reload.timer) |
| `daemon-media-download-cert-reload.timer.d/95-certificate-calendar.conf` | OnBootSec=; OnUnitActiveSec=; OnUnitInactiveSec=; OnCalendar=; OnCalendar=*-*-* *:00/15:00; Persistent=true; RandomizedDelaySec=20s; AccuracySec=5s | active / enabled | [Source](../../../media-certificate-renewal/units/daemon-media-download-cert-reload.timer.d/95-certificate-calendar.conf) |
| `daemon-media-library-activation.service` | Activate replaced libraries in reviewed media auxiliary services | inactive / static | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.service) |
| `daemon-media-library-activation.timer` | Periodic guarded media auxiliary library activation | active / enabled | [Source](../../auxiliary-library-activation/source/daemon-media-library-activation.timer) |
| `daemon-media-proton-gate.service` | Gate media request and download services on verified Proton egress | inactive / static | [Source](../units/shared/daemon-media-proton-gate.service) |
| `daemon-media-proton-gate.timer` | Run media Proton fail-closed gate every 15 seconds | active / enabled | [Source](../units/shared/daemon-media-proton-gate.timer) |
| `daemon-proton-guard.service` | Fail-closed egress guard for media downloader UID | active / enabled | [Source](../units/media-download/daemon-proton-guard.service) |
| `daemon-proton-policy.service` | Route media downloader UID through Proton WireGuard | active / enabled | [Source](../units/media-download/daemon-proton-policy.service) |
| `daemon-proton-port-renew.service` | Renew Proton peer mapping and synchronize downloader securely | inactive / static | [Source](../units/media-download/daemon-proton-port-renew.service) |
| `daemon-proton-port-renew.timer` | Maintain short-lived Proton VPN peer mappings | active / enabled | [Source](../units/media-download/daemon-proton-port-renew.timer) |
| `daemon-sab-egress-lease.service` | Fail-closed public egress lease for SABnzbd | active / enabled | [Source](../units/media-download/daemon-sab-egress-lease.service) |
| `daemon-sabnzbd.service` | SABnzbd Usenet downloader through Proton | active / disabled | [Source](../units/media-download/daemon-sabnzbd.service) |
| `daemon-sabnzbd.service.d/85-bounded-restarts.conf` | StartLimitIntervalSec=15min; StartLimitBurst=3; Restart=on-failure; RestartSec=15s | active / disabled | [Source](../units/media-download/daemon-sabnzbd.service.d/85-bounded-restarts.conf) |
| `daemon-sabnzbd.service.d/egress-lease.conf` | Requires=daemon-sab-egress-lease.service; After=daemon-sab-egress-lease.service | active / disabled | [Source](../units/media-download/daemon-sabnzbd.service.d/egress-lease.conf) |
| `daemon-sabnzbd.service.d/known-disconnects.conf` | Environment="PYTHONPATH=/opt/daemon/sab-log-policy" | active / disabled | [Source](../units/media-download/daemon-sabnzbd.service.d/known-disconnects.conf) |
| `daemon-staging-guard.service` | Protect Plex download staging capacity | inactive / static | [Source](../units/media-download/daemon-staging-guard.service) |
| `daemon-staging-guard.timer` | Check Plex download staging capacity every 30 seconds | active / enabled | [Source](../units/media-download/daemon-staging-guard.timer) |
| `daemon-usenet-guard.service` | Fail-closed network egress for SABnzbd account | active / enabled | [Source](../units/media-download/daemon-usenet-guard.service) |
| `daemon-usenet-policy.service` | Route SABnzbd service account through Proton | active / enabled | [Source](../units/media-download/daemon-usenet-policy.service) |
| `dnf-makecache.service.d/90-daemon-bounded-retry.conf` | StartLimitIntervalSec=2h; StartLimitBurst=3; TimeoutStartSec=10min; Restart=on-failure; RestartSec=5min | inactive / static | [Source](../units/shared/dnf-makecache.service.d/90-daemon-bounded-retry.conf) |
| `elastic-agent.service` | Elastic Agent is a unified agent to observe, monitor and protect your system. | active / enabled | [Source](../vendor-observed/elastic-agent.service) (vendor reference) |
| `qbittorrent-nox@media-download.service.d/proton.conf` | Requires=daemon-proton-policy.service; BindsTo=wg-quick@proton-media.service; After=daemon-proton-policy.service wg-quick@proton-media.service; ExecStart=; ExecStart=/usr/bin/qbittorrent-nox --confirm-legal-notice; NoNewPrivileges=true; Amb | active / disabled | [Source](../units/media-download/qbittorrent-nox@media-download.service.d/proton.conf) |

Runtime prerequisites are the exact executables, accounts, groups, configurations and paths named by these files. **MISSING from this component:** application/worker installation, protected site inputs and fragment-owner base definitions not represented above. The parent runbook defines activation/stop/rollback order. No current service or schedule was started by staging.

Required fragment-owner base definitions outside this bundle: `clamav-freshclam.service`, `daemon-enterprise-security-update.service`, `dnf-makecache.service`, `qbittorrent-nox@media-download.service`. Restore them through their OS/application or existing implementation inputs before activation.
