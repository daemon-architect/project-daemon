# Enterprise security assurance — 18 October 2026

System context: [wazuh](../../docs/infrastructure/wazuh.md) · [argus](../../docs/infrastructure/argus.md) · [phoenix](../../docs/infrastructure/phoenix.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

> **Current source, October 23:** [delivery-proof workers and acceptance](../../implementations/enterprise-delivery-proof/README.md) extend the older guard/collector snapshot here. [Package cleanup, default trust and assessment/database ordering](../../implementations/enterprise-package-hardening/README.md) provide the subsequent source and runbook. The implementation narrative and then-pending requests below are historical checkpoint material; consult [current status](../../docs/CURRENT-STATUS.md) for live delivery.


> **Status reconciled 22 October 2026:** Later Wazuh inventory and audit repairs, targeted package remediation and current score receipts supersede the initial remediation checkpoint; see the current index. Unaccepted browser/platform-specific checks are not silently marked passed. [Current delivery status](../../docs/CURRENT-STATUS.md).

This increment follows the navigation and evidence work in PRs 17 and 18. It records deployed capabilities and their limits. It does not certify that the Enterprise is vulnerability-free.

## Operator requests captured

- Continue security coverage checks and bounded automatic remediation.
- Investigate missing Enterprise Elastic agents; exclude Range and Sandbox from this Fleet rollout.
- Keep Phoenix detail views within the current viewport, dismissible without losing position.
- Assess Enterprise vulnerabilities, prioritize the Git host's Trivy findings, remediate safely and rescan.
- Make recurring checks, notifications, safe updates and verification run without an interactive assistant.
- Upgrade Wazuh through the supported component sequence.
- Publish today's meaningful implementation, evidence, screenshots and outstanding requests to the established private repository after sanitization.

## Deployed and verified

### Autonomous collection recovery

Ten Enterprise Linux hosts run `daemon-coverage-guard.timer`: CTRL, Forge, LOG, MON, Issuing CA, Git, daemon-ops, Plex, Media Ops and Media Download. Checks run every five minutes with up to sixty seconds of jitter. All ten were healthy at verification; initial deployment required no agent restart.

The guard binds policy to the local machine identity, validates Wazuh XML and the log collector, and checks service startup. Its only configuration repair is restoring the four approved LOG subscriptions. It can start a stopped agent and restore disabled boot startup. Attempts are separated by thirty minutes and capped at three per day. Invalid configuration is retained for investigation, not replaced with guessed defaults. Masking and `/etc/daemon/coverage-maintenance` are respected. Failed configuration repair restores the saved file.

It does not change passwords, firewall policy, routes, guest power, application services or OS versions. Cerberus and the Wazuh manager are monitor-only for this guard. Elastic service repair is not claimed as part of this Wazuh-specific worker.

Receipts are collected every five minutes into Phoenix. Evidence includes state, last observation, reason, changes and recent recovery attempts. Local configuration backups remain protected on their source host and are excluded from this repository.

### Daily vulnerability assessment

`daemon-enterprise-vulnerability-monitor.timer` runs at 05:15 in the controller's system timezone, with up to fifteen minutes of jitter and persistent missed-run recovery. The initial complete run assessed eleven Enterprise Linux systems: the ten above plus Argus. Package collection and scanning are sequential and resource-limited. The scanner runs on CTRL, not on the media hosts.

The worker collects only fixed OS identification files and package databases. RPM databases are copied consistently, compressed for transport and removed from the scan workspace after successful analysis. Database copies and full results stay inside the lab. SSH host keys remain pinned; Git and daemon-ops use the established Forge guest-agent path. No exploit scripts or guest power actions are performed.

The reviewed Trivy executable digest is checked before scanning. Its vulnerability database must be less than twenty-four hours old. Zero enumerated packages, failed transport, missing database evidence and scanner failures never become clean results. Each host receives package counts, severity counts, distinct advisories, fix availability and changes since its previous successful assessment. Retention is thirty days. `/etc/daemon/vulnerability-scan-maintenance` pauses scheduled scans.

Scope gaps remain explicit: the Wazuh manager uses a separate access path; TrueNAS, OPNsense and RouterOS require vendor-specific assessment; application dependencies and embedded runtimes require additional artifact scans. A passing worker does not mean every finding was fixed.

### Notifications

Coverage and vulnerability notifications use separate state files and alert identities through the existing local Alertmanager receiver. Persistent issues wait five minutes before notification. Stable labels deduplicate repeats; recovered conditions resolve automatically. No email delivery was enabled.

A labeled coverage delivery probe was observed in the receiver journal and resolved. The vulnerability integration subsequently submitted eleven per-host review warnings through the same local route. Package findings are review signals, not assertions of malware or compromise.

### Elastic visibility

The audit found ten Enterprise endpoints already online. Wazuh was the missing Linux endpoint. The existing Security Onion installer was transferred over pinned SSH using a source-restricted forced-command key with a short expiry; that temporary key was revoked after transfer. Installer digest verification matched the previously reviewed bundle. Enrollment-bearing material stayed inside the lab and was removed after installation.

Wazuh's Elastic Agent is running, Fleet reports it online, and indexed events were verified. It was assigned to the existing DAEMON Enterprise policy. Security Onion's native endpoint firewall allowance was extended only for that host. No Cerberus routing or management-path changes were needed. Appliances remain agentless where supported remote logging is the appropriate integration. Historical offline Fleet Server registrations are not counted as missing Enterprise machines.

### Remediation already verified

GitHub CLI on the Git VM was upgraded from 2.46.0-3 to the official 2.102.0 package after publisher digest, checksum and antivirus checks. Only that package changed. Repository access and private visibility were verified afterward. The package rescan dropped from 1,069 to 1,061 matches; CVE-2026-48501 is no longer matched. This does not resolve every Git-host advisory.

Signed distribution fixes were installed on Plex, Media Ops and Media Download for the selected kernel, keyboard, SSH-library and Python dependency packages. Their package findings dropped from 449 to 393 per host. Existing kernels were retained and no reboot or Plex application restart was performed. Remaining results include retained older kernels and a deferred RPC service update. Running-kernel exposure is not fixed merely by installing a new kernel.

### Phoenix interaction and evidence

Focused system context persists between inventory, coverage and network events. DNS, connection and firewall samples are filtered by that system's known addresses; an unknown system does not fall back to showing the entire network. Stream selection persists in the route.

Inspector panels overlay the current viewport without resizing the workspace. Evidence drawers use a modal, preserve scroll, support outside-click and Escape dismissal, and restore focus. Desktop and mobile bounds were verified. Evidence tables use a wider desktop dialog rather than truncating columns.

Per-appliance indexed-alert counts use fixed source paths for Arrakis, Caladan, RelayX and Argus rather than attributing every alert to LOG. Counts refresh every five minutes. Zero alerts is not proof of failed collection.

Scheduled package assessment is integrated into the existing Security coverage table and Evidence & gaps dialog. It shows advisory/package/version evidence and clearly distinguishes unassessed, failed, stale and current results. It does not label a connected agent or an SCA percentage as compliant.

## Historical work and requests at this checkpoint

- Wazuh 4.14.9 central-component upgrade: completed for indexer, manager and dashboard. The index is green, Filebeat output was verified, protected configuration was preserved, and no reboot was performed. A service-consistent VM checkpoint is retained. Post-upgrade browser and fresh-event validation remain pending.
- Patched Nuclei build: compilation succeeded and malware/dependency review reduced its candidate findings to one unknown-severity advisory without a listed fix. Signed-template validation and a restricted controller TLS scan passed as an unprivileged user; production promotion remains pending.
- Finish exposure triage for advisories without distribution fixes. Do not remove required system libraries or suppress findings solely to reduce counts.
- Activate media kernel fixes during an appropriate idle maintenance window; confirm playback and download/import health afterward. RPC update remains deferred to avoid live storage disruption.
- Extend assessment to Wazuh's native package path and vendor-managed appliances, then complete the wider Enterprise remediation sweep.
- Extend safe automation only after its health checks, recovery gates and maintenance behavior are verified. Cerberus and RelayX remain excluded from automatic OS updates.
- Keep prior Range, scanner and project backlog entries tracked separately; this increment does not mark unrelated projects complete.

## Reproduction and operations

The deployed paths are `/usr/local/sbin/daemon-coverage-guard`, `/usr/local/sbin/daemon-coverage-receipts`, `/usr/local/sbin/daemon-enterprise-vulnerability-monitor`, and the existing Phoenix collector under `/opt/daemon/phoenix/execution/`.

Use `systemctl status daemon-coverage-guard.timer` on an eligible host and `systemctl status daemon-enterprise-vulnerability-monitor.timer` on CTRL to inspect scheduling. Use `systemctl start daemon-enterprise-vulnerability-monitor.service` for an on-demand passive assessment. Read current evidence in Phoenix > Security coverage > Evidence & gaps. Protected raw results are under `/var/lib/daemon/enterprise-vulnerability-monitor/`; never publish that directory directly.

`coverage/install_host.py` expects a reviewed worker, approved role and system name as JSON on standard input; it derives the identity binding locally. Never copy another machine's generated policy. `vulnerabilities/patch_media_packages.py` is the bounded one-time remediation used here, not the recurring updater. Existing daily media security-update timers and the guarded Debian update cycle remain separate.

To disable these new scheduled actions, stop and disable only their named timers. To restore a UI version, use the local deployment checkpoint and matching source revision. Do not restore an outdated security package merely to eliminate a display warning. The Wazuh upgrade uses a separate full-VM rollback checkpoint and requires coordinated service validation.

## Evidence and sanitization

31 focused unit tests passed, plus authenticated desktop/mobile overlay checks. The screenshots show the deployed Git-focused view and a populated vulnerability detail overlay; they intentionally retain real unresolved findings. They were visually reviewed. No WAN/VPN addresses, credentials, API keys, enrollment material, session cookies, private keys, raw alerts or protected configuration backups are included.

Source patches describe the implementation relative to the preceding published context-flow work. The small helper files and receipts are allowlisted; this is not a dump of the operations workspace. Public upstream references: [Wazuh compatibility and upgrade guide](https://documentation.wazuh.com/current/upgrade-guide/index.html), [GitHub CLI advisory](https://github.com/cli/cli/security/advisories/GHSA-8xvp-7hj6-mcj9), [Debian LMDB advisory context](https://security-tracker.debian.org/tracker/CVE-2019-16224).
