# Trust checks and automatic reference-verification recovery

Deployed November 5, 2026. Phoenix **R69.17 → Security → Coverage → Automation findings → affected system** exposes the native trust check and reference-verification retry state. It keeps the dated AIDE findings visible. These checks do not accept a new baseline, modify trust, approve historical changes or establish that a system is free of malware.

## What changed

The daily application reference audit ran before fresh antivirus definitions arrived. The update daemon subsequently refreshed its definitions, but a daily-only audit left the held result unchanged until the next day. The existing timer now wakes every15minutes, with up to2minutes jitter. A cheap `ExecCondition` permits the existing full verifier only when a recognized dependency failure has cleared or its evidence needs renewal after22hours. Recent evidence skips work. The existing daily calendar remains.

Permitted retries are limited to stale antivirus definitions, unavailable working capacity and protected reference-fetch failures. Unknown failures, digest mismatches and failed/incomplete scans require review. Each retry still passes the original app identity, protected-egress, official-release digest, antivirus and before/after checks. At most3starts per24hours and at least2hours between starts prevent a retry storm. Required headroom remains2560MiB available memory and4GiB free working space. Definitions must be no older than48hours. A `ready` receipt permits a run; only its completed reference result establishes verification.

The trust audit runs inside the existing daily integrity-triage service. It verifies selected trust-policy/extractor bytes against installed RPM metadata, checks local public anchors against an independently supplied public-certificate fingerprint profile, then runs native `trust extract` into a private temporary directory. Generated PEM certificates and both hash-link sets are compared with actual exports. Policy inputs and the AIDE baseline are checked before/after. There is no additional daemon, scheduler, agent, port or network request for trust checking.

![Deployed public-trust evidence](screenshots/trust-policy-desktop.png)

Actual deployed Phoenix aggregate detail, captured November5. The panel shows current-policy consistency separately from historical missing-file review. Its labels, counts and timestamps were reviewed before publication. Desktop1440px and mobile390px acceptance is recorded in [verification.json](verification.json).

## Dated acceptance

| Observation | Result |
|---|---|
| Native trust producer, three media guests | Success inside original sandbox; ten vendor files checked per guest; no export/link differences or unrecognized local anchors |
| Historical trust removals |175paths per guest, none required by current policy. Earlier signed-package retirement evidence remains a separate retained explanation |
| Application comparison after retry | Sonarr766matches; Radarr760matches; Prowlarr512matches,242missing updater files; zero differing/unreadable/unexpected installed files |
| Reference safety | Fresh official reference metadata/digest and completed antivirus scans required for all3applications; original AIDE baseline unchanged |
| Healthy-skip check | Exit1/evidence_current, one recorded attempt, no additional attempt or worker start |
| Runtime continuity | Application process IDs unchanged across deployment; no application/VM restart or trust mutation |
| Anomaly follow-up | Existing native Wazuh models running; latest confidence exceeded configured0.7review threshold.13agents configured;12per-host entities initialized, plus aggregate model. Confidence does not establish compromise |

Prowlarr's242missing updater files remain visible as `review_required`; they are not restored or suppressed. The existing native update-log/layout attribution remains separate. Version-pinned [Prowlarr update source](https://github.com/Prowlarr/Prowlarr/blob/v2.7.0.5723/src/NzbDrone.Core/Update/InstallUpdateService.cs) transfers the updater to its sandbox using move semantics. Source behavior corroborates the layout explanation; it does not independently prove who performed a historical change. No downloaded updater was executed in this work.

## Source and dependencies

| File | Purpose |
|---|---|
| [trust_policy.py](trust_policy.py) | Read-only native policy extraction and comparison; bounded public-anchor profile |
| [provenance_ready.py](provenance_ready.py) | Root-owned fixed-worker `ExecCondition`, fresh evidence skip and durable retry limits |
| [integrity_triage.py](integrity_triage.py) | Complete current native worker, retaining basic, package-context and configuration checks |
| [forwarding.py](forwarding.py) | Strict typed aggregate projections; no paths, certificate values or raw diagnostics forwarded |
| [automation_probe.py](automation_probe.py) | Complete current controller-distributed probe, retaining original findings and failing current trust checks visibly |
| [patch.py](patch.py) | Guarded collector/frontend transformation, version and release-history update |
| [install.py](install.py) | Default-check-only trust/reference deployment and owned-file rollback |
| [install_controller.py](install_controller.py) | Guarded existing-controller transformation and checkpoint |
| [RUNBOOK.md](RUNBOOK.md) | Exact placement, commands, dependencies, acceptance, stops and recovery |
| [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json) | Reviewed component hashes and dated runtime identities |

Media: RockyLinux10.2 x86_64, Python3.12, native RPM Python bindings, systemd, p11-kit/ca-certificates, ClamAV1.4.6 and the original AIDE database/report. Controller: Debian13/Python3.13, existing pinned observer transport and PhoenixR69.16 before overlay. Node is only an existing syntax-check prerequisite. Reference comparison applies to Media Ops; the trust audit applies to all three media guests. Separately protected credentials, active CA identity and existing transport authority remain site inputs.

Start with [integrity validation](../integrity-validation/README.md), [publisher verification](../publisher-provenance/README.md), [package context](../package-change-context/README.md) and [current configuration](../current-configuration/README.md). A new Phoenix build uses the updated [clean-install payload](../../phoenix-clean-install/README.md), with producers and authority commissioned separately.

## Limits and remaining acceptance

The component provides current native read-only checks and reconstruction inputs. Installation against the existing environment and negative policy tests do not prove an isolated clean-host or whole-environment rebuild. Historical finding authorization, vendor-held vulnerabilities, a complete isolated restore and sustained autonomous observation remain separate gates. Installed RPM metadata is an integrity reference, not newly verified repository-signature provenance. An independently approved public anchor profile is mandatory; do not generate approval by trusting every local anchor. No passwords, tokens, certificates or site fingerprints are supplied here.
