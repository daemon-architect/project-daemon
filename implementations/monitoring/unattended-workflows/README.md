# Unattended workflow observation

> **November 3 current observer:** [Actual fresh-install provider, explicit identity/host-key configuration, native evidence and rollback](../../phoenix-clean-install/providers/automation/README.md) supersede this dated observer source/placement. The [accepted November 2 maintenance](../../maintenance/environment-update-restart/README.md) supersedes earlier pending host/kernel activation statements; earlier roster, candidate and service measurements below retain their original dates. The existing supervision and shared classifier retain their own acceptance. No seven-day or whole-environment rebuild is claimed.

> **31 October failure-path follow-up:** [Bounded cache recovery, durable native acceptance and cross-failure security counts](../cache-and-finding-resilience/README.md). Fresh integrity counts now remain exported during unrelated workflow/schedule failures. Real cache refreshes passed; no finding/baseline was suppressed.

> **31 October service-activation follow-up:** [Bounded auxiliary worker, native units, exact commands, 32 tests and dated acceptance](../auxiliary-library-activation/README.md). All twelve media retained-library processes are cleared; the existing observer discovered the three schedules automatically. Four kernel-activation warnings and the three integrity findings remain.

> **31 October consumer follow-up:** [Phoenix R69.8 source and acceptance](../phoenix-evidence-review/README.md) preserve producer timestamp/stale semantics, page scope and focused controls. Existing observer schedules, source registry and retained findings are unchanged. Earlier version-specific receipts below are historical.

> **Publisher-file follow-up — 31 October 2026:** [Native daily audit, guarded reference fetches, strict forwarding and R69.7 acceptance](../publisher-provenance/README.md). The existing observer discovers the new timer. Three app roots now have actual publisher-byte evidence; missing files and original AIDE findings remain visible. No application or baseline was replaced.

> **Account-state follow-up — 30 October 2026:** [Actual guard, native boot rule, eight tests and end-to-end acceptance](../rpc-account-state/README.md). The three missing-home warnings are resolved without enabling RPC or accepting an integrity baseline. Current Linux observer scope remains 12 hosts; three AIDE findings remain review work.

> **Native evidence follow-up — 30 October 2026:** [Current worker, probe, strict forwarding, R69.6 overlay and deployment/rollback](../integrity-validation/README.md). The existing daily job now produces bounded native validation; nginx is tested through the existing management probe without loosening the daily sandbox. Original baselines/findings remain intact. This supersedes the earlier attribution-only presentation.


> **Current overlay — 29 October 2026:** [Deployed observer, shared contracts, guardian supervision, metrics and evidence](../collector-autonomy/README.md). The current registered Linux scope is 12 hosts. Successfully reported integrity findings remain security attention; workflow execution is classified separately. The independent metric contract includes 19 sources, including expected-offline state. Old roster counts and findings-as-execution-failure descriptions below are retained history, not current acceptance.


System context: [phoenix](../../../docs/infrastructure/phoenix.md) · [mon](../../../docs/infrastructure/mon.md) · [wazuh](../../../docs/infrastructure/wazuh.md) · [media](../../../docs/infrastructure/media.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

Deployed and checked October 26, 2026 UTC. This extends the existing Phoenix coverage view and MON metrics; it is not an autonomous repair engine or proof that the lab can already operate unattended for seven days.

## Historical checkpoint: October 27 evening boot recovery

[Persistent Enterprise boot/archive recovery and Phoenix R69.2](../enterprise-boot-recovery/README.md) supersede the old Forge thirty-minute boot window and add native receipt validation to this directory's canonical probe. They include exact deployment, explicit maintenance-resume commands and dated native completions. At that checkpoint, infrastructure-restart acceptance was incomplete. The later accepted maintenance supersedes that pending-restart status; isolated reconstruction and unattended acceptance remain separate. Earlier availability/schedule counts below are historical checkpoints, not a claim that every system is currently reachable. [Reporting calendar repairs](../observer-calendar-recovery/README.md) supersede the earlier completion-relative scheduling workaround for those eleven collectors.

## Historical checkpoint: October 27 requester acceptance

The ordinary observer reports thirteen available registered hosts, 245 schedules and three remaining media integrity reviews. Seerr 3.5.1 passed its audited build and native update; [actual updater source, guarded state transaction, fresh scan, database/config checks and limits](../../seerr-guarded-updates/README.md) are published. Full seven-day absence/recovery acceptance is still incomplete.

## Historical checkpoint: October 27 automatic schedule discovery

The normal observer cycle now checks 245 timers on thirteen registered hosts, including newly enabled system timers without a registry edit. Four existing findings remain visible. All 41 component tests and actual desktop/mobile UI checks pass. [Source, exact upgrade commands, scope, failure handling and rollback](SCHEDULE-DISCOVERY.md). This adds observation only; full unattended acceptance remains pending.

## Historical checkpoint: October 26 source-freshness validation

All 13 registered hosts remain inspectable across 244 schedules. The seven supervised applications are active, and their recovery receipts are current. The overnight AIDE and attribution schedules ran independently. Three integrity reviews and the Seerr candidate security gate remain unresolved; unattended acceptance is not complete.

The observer now validates the underlying AIDE report timestamp as well as the attribution worker timestamp. A newly generated summary cannot make an old scan fresh. Missing, malformed, future-dated or older-than-36-hour scan/attribution evidence produces an integrity-evidence finding for hosts with the required triage schedule. Failed triage status and nonfinite timestamps fail closed. The report date and computed source age accompany the aggregate evidence; raw file paths and contents remain local.

Thirty-three regression tests pass. Both deployed probe copies were updated with rollback checkpoints; a live collection returned all 13 hosts and the same four genuine findings. No production application was restarted. Rollback restores the checkpointed probe on the controller and restricted Wazuh endpoint, then verifies the next observer receipt. The earlier milestones below are historical measurements, not conflicting current totals.

## Why this exists

Fresh dashboard collectors concealed failed underlying scheduled jobs. The observer inspects registered Enterprise Linux timers, required services and failed service units independently of browser sessions. It preserves security findings instead of making the dashboard green by accepting new integrity baselines.

The first live inventory contains 13 hosts, 238 enabled schedules and 26 required services. Twelve hosts returned inspection data; Wazuh's guest-execution transport is deliberately disabled. At initial deployment Wazuh was unknown for this additional inspection. The restricted transport described below has since resolved that gap. Existing Wazuh service monitoring is separate.

## Source and dependencies

| File | Target / purpose |
|---|---|
| automation_probe.py | Host-side read-only systemd inspection; returns states, not logs or environment variables |
| autonomy_observer.py | Controller orchestration, bounded parallel collection, atomic receipt and eight-day aggregate history |
| daemon-autonomy-observer.service / .timer | Controller execution budget and five-minute completion-based schedule |
| targets.example.json | Private inventory schema; replace placeholders locally; never publish real access configuration |
| autonomy-panel.js | Deployed Phoenix panel function; depends on existing escaping, status and clock helpers |
| watchdog.patch | Existing freshness supervisor integration; fresh findings do not trigger repeated recovery |
| metrics.patch | Existing monitoring exporter source allowlist integration |
| readiness.py | Bounded listener acceptance helper used by certificate renewal |
| test_*.py | Schedule, integrity, observation-window and readiness regression checks |

Dependencies: Python 3, Linux systemd, established pinned SSH trust and authorized access. Optional Proxmox guest-exec transport requires an already-authorized enabled guest agent. Do not enable guest execution just to turn an unknown result green. Appliance and application acceptance require their own collectors.

## Rebuild the observer

On an authorized controller, review these files and the installed versions before executing. Do not replace an existing inventory with the example. Record a root-readable checkpoint of every existing destination first.

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
sudo install -d -m 0755 /usr/local/lib/daemon /etc/daemon
sudo install -d -m 0700 /var/lib/daemon/autonomy
sudo install -d -m 0755 /opt/daemon/state/phoenix
sudo install -m 0644 automation_probe.py /usr/local/lib/daemon/automation_probe.py
sudo install -m 0644 autonomy_observer.py /usr/local/sbin/daemon-autonomy-observer
sudo install -m 0644 daemon-autonomy-observer.service daemon-autonomy-observer.timer /etc/systemd/system/
```

Build `/etc/daemon/autonomy-targets.json` privately from the example, owned root with mode 0600. Each host requires its actual required timers/services. Omit `address` for the controller. For an already-authorized Proxmox guest transport, use its hypervisor address and numeric `guest_id`. Pin SSH host keys through the established trust process; never disable verification.

```sh
sudo systemd-analyze verify /etc/systemd/system/daemon-autonomy-observer.service /etc/systemd/system/daemon-autonomy-observer.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-autonomy-observer.service
sudo systemctl show daemon-autonomy-observer.service -p Result -p ExecMainStatus
sudo systemctl enable --now daemon-autonomy-observer.timer
sudo systemctl list-timers daemon-autonomy-observer.timer
```

Review the local receipt `/opt/daemon/state/phoenix/automation-current.json`. Verify each registry entry, required service and expected schedule. Stop on unknown transport, missing required units or malformed evidence; preserve those findings. Do not weaken authentication. The registry must evolve with inventory changes; it cannot discover a host omitted from its own inventory.

For existing Phoenix, review the two narrow integration patches against the exact installed files before applying. Prepend `autonomyPanel` to the existing command module and render it in the security coverage view using `data.freshness_watchdog.automation`. Preserve existing helpers and escaping. The existing API already passes through that receipt. Update the command asset cache version and validate the ES module. The metric exporter must include the same `automation` source as the freshness supervisor. Reload only the exporter after validating Python; no application restart is required. These integration snippets are not a standalone Phoenix installer.

## Historical scheduling repair

The later [persistent calendar repair](../observer-calendar-recovery/README.md) supersedes this initial workaround for its eleven named collectors. Preserve the following as implementation history, not the current deployment recipe.

Nine recurring controller collectors were stranded in elapsed state with no running worker. After reviewing their sources and consumers, each received a timer drop-in retaining its original 30- or 60-second interval:

```ini
[Timer]
OnUnitActiveSec=
OnUnitInactiveSec=60s
OnActiveSec=5s
```

Use the actual previous interval, not an arbitrary universal value. Clearing the monotonic trigger also removed the previous boot trigger in the observed configuration; the explicit activation trigger was necessary. Reload systemd and restart only the affected timers. Verify two successive native cycles and updated consumer receipts; do not repeatedly start the workers manually to simulate scheduling success.

Affected collectors: argus-decision, argus-observer, arrakis-metrics, security-impact, security-pattern-reasoning, security-pattern-synthesizer, security-pattern-trend, security-pipeline-integrity (all daemon-prefixed), and phoenix-argus-evidence. These collect or derive evidence; they do not authorize automated actions against targets. The current controller inspection reports no schedule failures following repair.

## Other repaired dependencies

Plex certificate renewal now waits for the actual served certificate fingerprint and active service within a bounded deadline instead of immediately failing while the listener starts. Existing active-session deferral, certificate validation and rollback remain. The live renewal receipt reports installation and served-certificate match on October 26. The helper has delayed-listener, wrong-certificate and deadline regression coverage; the entire certificate deployment worker is not included in this component.

The Seerr updater now requires its native user manager, sets HOME/runtime/bus variables after runuser, uses a writable non-root working directory, and uses Podman's supported CPU period/quota options. Rootless runtime validation passed. The candidate then failed the dependency security audit and was not installed. Its structured outcome is security_blocked; service failure remains visible. No audit bypass or automatic dependency rewrite was applied. This component does not include the complete application updater.

## Verification and limits

Twelve regression tests passed. Live inspection recovered controller scheduling and continued to report three AIDE integrity findings, one rejected application-update candidate and one unavailable host probe. AIDE exit codes 1–7 mean differences requiring investigation, not proof of malware and not permission to accept a new baseline. The Seerr candidate audit reported high/critical dependencies; that does not establish the installed application's exact affected package set.

MON returned `daemon_monitoring_source_healthy{source="automation"}` equal to zero while findings remained. This is intentional. A fresh failing result must not be shown as healthy or repeatedly restarted as if stale. Phoenix presents host/unit/reason and the observation window. Continuous observation resets on faults, unknown hosts or gaps over 15 minutes. Seven healthy days are necessary but not sufficient: end-to-end application and restore acceptance remain distinct requirements.

Remaining work: attribute integrity differences to verified packages or authorized changes; assess the rejected update candidate; validate recovery scenarios and complete the observation window. No claim of complete autonomy, full application recovery or a passed seven-day observation is made.

## Rollback

Disable the new observer timer first. Restore only checkpointed observer files, inventory, supervisor/exporter integrations and the affected UI asset; preserve unrelated subsequent changes. Restore the nine timer drop-ins individually if needed, then daemon-reload and rearm the affected timers. Verify downstream freshness and MON after rollback. Do not reset integrity baselines, clear security findings, reboot guests or replace whole historical configurations as part of rollback.


## October 26 follow-up: all registered hosts inspectable

The Wazuh gap is resolved with a dedicated controller-only SSH key. The key is restricted to one forced read-only command, `autonomy-probe`, with forwarding and interactive use disabled. The host public key was pinned through the previously authenticated console. A live arbitrary-command test returned 126, while the intended probe reported four schedules and three core services healthy. Password policy and disabled QEMU guest-exec were preserved. All 13 registered hosts now return data; after adding the daily attribution jobs, the registry contains 241 schedules.

`restricted_probe.py` is the actual forced-command wrapper. Install it as `/usr/local/sbin/daemon-autonomy-read-only`, root-owned mode 0755, with the probe at `/usr/local/lib/daemon/automation_probe.py` and its fixed local inventory at `/etc/daemon/autonomy-probe.json` (root 0600). The wrapper rejects every original command except the literal `autonomy-probe`; it does not execute client-supplied arguments. It requires the same Python probe revision as the controller.

Create the dedicated identity on the controller with `ssh-keygen -t ed25519`; keep its private key root-readable locally. Through existing authorized target access, append only its public key with this options prefix (replace the explicit placeholder):

```text
from="<CONTROLLER_ADDRESS>",restrict,command="/usr/local/sbin/daemon-autonomy-read-only" <PUBLIC_KEY>
```

Pin the target public host key obtained through the established trusted channel in a dedicated known-hosts file. Set `forced_probe: true`, `identity_file`, `known_hosts` and `address` in this target's private observer inventory; remove `guest_id`. A transport test must show intended-command success and arbitrary-command rejection before changing the active registry. Do not restart SSH or weaken existing authentication. Rollback restores the previous registry and removes only this dedicated public-key entry and wrapper. The deployment checkpoint contains the original authorized_keys; do not overwrite later unrelated key changes.

## Automated integrity attribution

`integrity_triage.py` reads the latest timestamped AIDE report and compares its listed regular files against installed RPM digest records. It checks parsed counts against report totals, refuses symlink traversal, checks for file replacement/modification during hashing, and accepts only SHA-256/384/512 for byte attribution. Generated RPM ghost files, directories, files without recorded hashes, removed/unowned paths and true digest differences remain distinct review categories. Matching package bytes do not prove metadata integrity or the authenticity of the RPM database.

Install on each participating RPM-based Enterprise host:

```sh
sudo install -m 0700 integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo install -m 0644 daemon-integrity-triage.service daemon-integrity-triage.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/daemon-integrity-triage.service /etc/systemd/system/daemon-integrity-triage.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-integrity-triage.service
sudo systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
sudo systemctl enable --now daemon-integrity-triage.timer
```

Prerequisites are the existing AIDE report layout, Python RPM bindings, and a protected `/var/lib/daemon/integrity` directory. The timer runs daily at 06:20 UTC with up to five minutes of jitter and persistent catch-up. It is independent of Phoenix. The service has a 30-minute deadline, 256 MiB memory limit, 50% CPU quota, idle I/O priority and read-only system protection except its result directory. Add its timer to the required host inventory. Rollback disables only this timer and restores its checkpointed files; no baseline restoration is necessary because the process never modifies baselines.

The summary and detailed attribution remain root-readable on the target. The observer exports aggregate counts only. Phoenix displays checked-file count, package-content matches, byte differences and receipt time beside the integrity finding. Reports older than 36 hours are explicitly stale. No raw file inventory or content is exported in this component.

The first successful triage covered 1,377 entries on Plex, 7,185 on Media Ops and 3,861 on the downloader. Package-byte matches numbered 425, 3,278 and 2,710 respectively; remaining digest differences numbered 6, 14 and 10. Other entries require metadata/generated/local-file review. These are dated observations, not permanent totals. The inspected differing Media Ops package files included no non-configuration executable under `/usr/bin` or `/usr/sbin`; that limited check is not a malware-free certification.

The failed Seerr updater now reports the specific security-gate outcome only when its structured blocked receipt is at least as recent as the failed execution. An old blocked receipt cannot relabel a newer unrelated failure. Attention remains asserted. The installed version was 3.5.0 and rejected candidate v3.5.1; [upstream release notes](https://github.com/seerr-team/seerr/releases/tag/v3.5.1) identify the candidate's Node.js certificate-trust security fix. This makes resolving the candidate audit important; it does not justify bypassing it.

Twenty regression tests pass after the transport, parser and classification additions. Live checks still report three integrity reviews and the blocked updater. No inspection hosts are unknown. The observation window has not passed and application recovery acceptance remains outstanding.


## Bounded application recovery: deployed October 26

The existing native restart settings could retry indefinitely on several media applications because restart delay and rate-limit window were both ten seconds. A separate allowlisted recovery worker now supervises seven services on three hosts: Plex; Seerr, Radarr, Sonarr, Prowlarr and their HTTPS proxy; and SABnzbd. It does not restart healthy applications, reboot machines, run commands from dashboard input or start manually stopped services.

`application_recovery.py` accepts only registered **failed** systemd services with recognized failure results. It waits at least two minutes after failure, checks update/maintenance state, requires active native storage/VPN dependencies (or successful completed oneshot prerequisites), and requires 512 MiB available memory plus 5 GiB free on the configured local filesystems. A missing dependency, uncertain failure age, disabled service, future-dated retry history, corrupt history, or active updater blocks action. This is deliberately narrower than attempting to repair arbitrary faults.

Each application has a fifteen-minute recovery cooldown and at most three supervisory starts per rolling day. The attempt is written and fsynced before resetting the unit's failed state and requesting a start. Restart failure, timeout or worker crash cannot erase the attempt. The existing unit's ExecStartPre checks and dependencies still execute. A successful systemd start remains separate from application/API and playback acceptance.

The timer runs three minutes after boot, then five minutes after each completion with up to thirty seconds of jitter. It needs no Phoenix browser or assistant session. The service has a ten-minute deadline, 128 MiB memory limit and 20% CPU quota. The worker skips expensive dependency/capacity checks when an application is healthy. The three daily retries are in addition to the native unit's bounded immediate restart attempts, not a claim that only three process starts total can occur.

### Deployment and operation

Use the provided host-specific policy only on its matching host. Inspect the native service names, updater units, local storage paths and current health before enabling recovery. Keep policy root-owned and non-writable by other users. Checkpoint existing destinations; never overwrite unrelated existing recovery controls.

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
sudo install -d -m 0700 /var/lib/daemon/application-recovery
sudo install -m 0700 application_recovery.py /usr/local/sbin/daemon-application-recovery
sudo install -m 0644 daemon-application-recovery.service daemon-application-recovery.timer /etc/systemd/system/
# Example for the media application host only:
sudo install -m 0600 media-recovery-policy.json /etc/daemon/application-recovery.json
sudo systemd-analyze verify /etc/systemd/system/daemon-application-recovery.service /etc/systemd/system/daemon-application-recovery.timer
sudo systemctl daemon-reload
sudo systemctl start daemon-application-recovery.service
sudo systemctl enable --now daemon-application-recovery.timer
```

Use `plex-recovery-policy.json` or `download-recovery-policy.json` on those respective hosts instead. Apply `85-bounded-restarts.conf` as a drop-in to the media host's five listed services and the downloader service. Plex already had three native attempts per minute and was left unchanged. The media HTTPS proxy previously had no native automatic restart; it now receives the same on-failure bounded policy. Reload systemd; do not restart healthy applications to apply rate-limit configuration.

Add `daemon-application-recovery.timer` to each matching observer registry and `nginx.service` to the media host's required services. Update both copies of `automation_probe.py` (controller and restricted Wazuh probe), update the Phoenix panel function and asset cache version, then verify the actual observer output. The probe reports missing, malformed or older-than-fifteen-minute recovery receipts as attention. Phoenix displays each application's last recovery decision at its existing security coverage panel.

To pause supervisory recovery without stopping applications:

```sh
sudo touch /etc/daemon/application-recovery.pause
```

Remove that specific pause file to resume. Native systemd restart policies remain separate. Read `/var/lib/daemon/application-recovery/current.json` and `attempts.json` locally for receipts and retry budgets. Do not delete the attempt history merely to clear a warning. For rollback, disable the new timer, restore checkpointed scripts/configuration and remove only the added restart-policy drop-ins; daemon-reload and verify service state and consumer freshness. Do not stop the applications or restore an entire older host configuration.

### Actual acceptance

Twenty-eight regression tests pass. The root-only standalone `native_recovery_acceptance.py` deliberately fails a temporary isolated systemd unit, observes the two-minute settling window, verifies recovery, verifies a manual stop stays stopped, and verifies an exhausted daily budget prevents another start. It takes approximately four minutes and cleans up only its own test unit and files. It must not be substituted with a real application failure merely to obtain evidence.

The isolated native test passed all three checks. Production deployment then verified all seven application PIDs and effective dependency sets unchanged, with no recovery start attempted because the applications were healthy. An order-sensitive dependency-string comparison initially stopped deployment; the check was corrected to compare parsed sets before resuming. No storage/VPN dependency was removed. Recovery timers and aggregate receipts are integrated into the existing observer.

This closes a failed-process recovery gap, not all fault classes. A process that is active but functionally hung, a failed NAS, authentication failure, hardware outage or rejected security update needs its respective guarded recovery path and acceptance evidence. Full autonomy remains in progress. Once that acceptance completes, the visible work queue requires a whole-repository audit against the live environment, including diagrams, versions, rebuild procedures and evidence. Routine sanitized Git updates continue during the work.


### Durable recovery history

Recovery now records an `attempt_reserved` event before requesting a start and an `attempt_result` afterward. An interrupted attempt can therefore remain explicitly unconfirmed instead of being inferred successful. Both the retry budget and audit files use atomic replacement with file and directory fsync. Audit records are kept for up to thirty days, capped at 2,000 events; corrupt audit history fails closed rather than being erased. No credentials, command lines, media titles or network addresses are stored in these events.

Phoenix receives only the last ten allowlisted event summaries per host alongside current checks. A subsequent healthy poll does not delete recovery history. The probe also verifies that the receipt covers every entry in the host's recovery policy. Missing, malformed or stale evidence remains attention. The latest live verification reports all 13 hosts inspectable, 244 registered schedules and current recovery receipts from all three participating hosts, with the same four unresolved security/integrity findings. No recovery start was needed on healthy production applications.

Thirty regression tests now pass, including durable audit retention and preservation of corrupt evidence. This follow-up did not repeat a disruptive production test or reset any baseline. The existing isolated native recovery acceptance remains identified separately from the new audit unit tests.


### October 26: isolated dependency remediation

The rejected Seerr candidate has been reproduced and a proposed production dependency graph re-audited with zero findings. Build and runtime acceptance remain pending; this is not a deployed application update. [Reproduction commands, evidence and acceptance boundaries](DEPENDENCY-REMEDIATION.md).
