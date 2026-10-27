# Delivery history

These are dated checkpoints, preserved in order. Later entries can supersede earlier results. Use [Status](CURRENT-STATUS.md) for the current summary.

Reviewed **24 October 2026**. Latest accepted work activates replaced libraries across Forge services and nine Enterprise guests, verifies new sudo audit evidence through Wazuh indexing, and refreshes scanner/log-delivery acceptance. The operations guest still requires an independent restart path. Full rebuild and broader configuration remediation remain open.

[Project home](../README.md) · [Private delivery board](https://github.com/users/daemon-architect/projects/1) · [Implementation index](IMPLEMENTATION.md)

| Workstream | Latest verified status | Evidence and remaining scope |
|---|---|---|
| Arrakis encrypted production migration | **Complete** | Production cutover, scheduled encrypted recovery and isolated controller restore accepted. [Migration evidence](../assessments/arrakis-encryption-migration/PRODUCTION-RECOVERY.md), [restore](../assessments/arrakis-encryption-migration/POST-MIGRATION-VERIFICATION.md). |
| Original plaintext retirement | **Complete** | Eight original trees / thirteen filesystems removed after accepted gates; encrypted targets and sharing remained healthy. [Worker and acceptance](../implementations/verified-original-retirement/README.md). This is not an instruction to rerun destructive migration scripts. |
| Backup retention | **Deployed** | Five active Enterprise/production DMZ copies, three weekly Range, two monthly Sandbox, five monthly offline CA; protected copies handled separately. [Policy](../implementations/workload-backup-retention/README.md). |
| Rolling NAS recovery verification | **Deployed; 21 October acceptance recorded** | Thirteen matching source/destination GUIDs; SOURCE retention follows the existing 30-day source policy. Future expiry behavior is not yet verified. [Evidence](../implementations/rolling-recovery-retention/README.md). |
| Core recovery copy chain | **Complete acceptance** | Seven selected archives verified locally and on Caladan; obsolete migration hold released. [Recovery acceptance](../implementations/media-update-recovery/README.md). |
| Controller expandable filesystem | **Complete** | Production controller promoted to 64 GiB local disk, 56 GiB ext4 LVM root and approximately 7 GiB reserve; recovery copies verified. Old root retained inactive. [Cutover](../implementations/controller-lvm-replacement/CUTOVER.md). |
| Five-host Enterprise security rollout | **Complete recorded execution** | MON, LOG, CA, controller and Forge passed service checks. No automatic reboot. [Outcome](../implementations/controller-update-headroom/README.md#completed-acceptance). |
| Media recovery and OS updates | **Recovery, native unattended window and current kernel activation accepted** | October 23 timers completed naturally on all three media guests; all three now run the installed `211.67.1` kernel after sequential guarded reboots. [Current source, runbook and acceptance](../implementations/media-kernel-remediation/README.md), [natural window](../implementations/ssh-session-guard/README.md). Earlier receipts remain historical; future cycles require their own results. |
| Plex activation | **October 23 bounded acceptance complete** | Changed boot identity, active Plex, HTTP 200, actual standard-library virtiofs mounts, selected running kernel and no current reboot requirement. [Native collector and receipt](../implementations/media-kernel-remediation/README.md). Not a full playback/transcode stress test. |
| Phoenix release | **R63 deployed and browser-verified** | R60 mobile sidebar labels; R61 update-result wrapping; R62 priority evidence access; R63 collected/indexed package consistency and explicit gap warnings. [R60](../implementations/phoenix-mobile-sidebar/README.md), [R61](../implementations/phoenix-update-results/README.md), [R62](../implementations/phoenix-priority-review/README.md), [R63](../implementations/inventory-consistency/README.md). |
| Priority Review empty dropdown | **Fixed** | Derived event-index access repaired without granting API write access; 845 linked observations retrieved and selectable. [Acceptance](../implementations/phoenix-priority-review/README.md). |
| Wazuh inventory and alert pipeline | **Repaired; coverage limits remain** | Remote-agent inventory indexed and controlled audit events delivered. Manager system/hardware self-inventory accepted; all 445 manager packages now indexed and identity-verified. Twelve collected/indexed counts agree; recurring consistency checks expose regressions. [Pipeline](../implementations/enterprise-security-pipeline/README.md), [manager](../implementations/manager-security-coverage/README.md). |
| Enterprise log delivery | **Sixteen-source test accepted; ten-host recurring proof deployed and scheduled acceptance passed** | Source identity matched for every one-time marker. Three media audit probes reached Wazuh manager/index. Native timers now expose missing/stale Security Onion delivery in Phoenix, preserving bounded agent repair. [Source, command-level runbook, tests and measured limits](../implementations/enterprise-delivery-proof/README.md). Other event types and appliance recurring probes remain separate scope. |
| Configuration hardening | **In progress; seven-host scores 54–60%, CTRL now 57%** | Five unused Telnet-client removals accepted across two dated batches; controller control 33089 passed and collected inventory no longer includes the client. Authentication/services preserved. [Current source, native scores and trusted HTTPS acceptance](../implementations/enterprise-package-hardening/README.md), [earlier SSH work](../implementations/ssh-session-guard/README.md). Git/operations sudo controls now pass with indexed audit delivery; Git is 56%, operations 54%. [Current acceptance](../implementations/enterprise-runtime-acceptance/README.md). Broader role-aware hardening remains. |
| Vulnerable package remediation | **Installed fixes and nine guest activations accepted; operations guest remains** | Forge replaced-library processes fell from 23 to 1; controller from 1 to 0. Existing observers remain active. Eleven-host passive assessment completed after restart. [Source, gates, 24 tests and receipts](../implementations/enterprise-runtime-acceptance/README.md). Other package/configuration findings remain tracked. |
| Assessment freshness and controller trust | **Repaired and accepted** | Native database refresh is ordered before passive assessment; fresh eleven-host run passed. Existing lab CA independently verified and registered in CTRL default trust; Phoenix and six media HTTPS front doors passed. [Workers, commands, rollback and evidence](../implementations/enterprise-package-hardening/README.md). |
| Proton profile activation | **Implemented and live accepted** | Supersedes early upload-only staging notes. [Activation](../automation/proton-activation/README.md), [recovery validation](../automation/proton-activation/RECOVERY-VALIDATION.md). |
| Range curriculum | **Pilot delivered; broader rollout unfinished** | Ten-category synthetic lifecycles and evidence controls exist; network-facing learner integration, delegated identities and remaining BSD workflows are not claimed complete. [Scope](../automation/range-exercises/README.md). |
| Repository reproducibility | **In progress — issue #58** | Substantial source/runbooks and acceptance published; clean Phoenix bootstrap, complete cross-system inputs and isolated full rebuild remain unfinished. [Implementation index](IMPLEMENTATION.md). |
| Architecture showcase | **Published** | Reviewed user-supplied October architecture map with metadata stripped and full-size access. [Map](showcase/network-map.md). It is a dated illustration, not current inventory measurement. |

## Next work that is genuinely open

1. Role-aware security-configuration remediation and current vulnerability applicability.
2. Extend event-type-specific source-to-index proof beyond the accepted sixteen-source syslog test and three media audit probes; validate sustained delivery and appliance recurring checks separately.
3. Complete rebuild inputs and an isolated rebuild for issue #58.
4. Retention-expiry acceptance and remaining legacy dependency review.
5. Coordinated manual RelayX security maintenance with protected management/storage access.
6. Maintained scanner-artifact/feed acceptance and isolated origins.
7. Broader Range/BSD learner workflows, delegated access and other dated backlog acceptance.

The previously pending native unattended media window and its newly installed
kernel activation are now accepted; see the current media row above.

No blanket claim of zero vulnerabilities, complete HA, full-environment restore, or currently healthy live services follows from these records. Missing evidence remains unverified rather than being marked complete.

## Keep status consistent

For each significant delivery, update this index, affected current system pages, open issue acceptance checklists, and Project status in the same publication workflow. Add a superseding link to dated implementation records without rewriting old measurements. A merged implementation PR alone does not satisfy runtime acceptance. Run `python3 tests/verify_documentation.py` before merging.


### October 22: SSH limits and unattended execution

Seven Enterprise hosts have verified pre-authentication SSH limits with existing authentication and sessions preserved. The native core update cycle passed for all five targets. Plex and downloader have matching successful timer executions; media operations post-activation unattended acceptance remains pending. Manager package indexing subsequently recovered in R63; wider configuration remediation remains open. [Implementation and evidence](../implementations/ssh-preauth-limits/README.md).


### October 22: Seerr navigation and CA repair

Deployed the regression-tested navigation preload fallback repair and minimal CA-directory traversal correction. Four simulated navigation tests pass; the patched worker, login and public-settings API are served successfully over verified HTTPS. Seerr starts without the prior CA permission warning. This is not confirmation that the reported phone connectivity incident is resolved; affected-client acceptance remains pending. [Implementation](../implementations/seerr-navigation-recovery/README.md).


### October 22: seven-host audit acceptance and inventory extension

Privilege-transition and kernel-module audit rules are deployed on seven Enterprise hosts. Every controlled module-version probe reached local audit, Wazuh alerting and its search index; manager event latency was 0.381–1.588 seconds. Vendor SCA scores remain 52–58 percent: no score increase or blanket security clearance is claimed. Fifteen-system current platform evidence is included. [Implementation, acceptance and limitations](../implementations/privilege-module-audit/README.md). Media Operations next native unattended cycle, full dependency/rebuild acceptance, scanner isolation and coordinated RelayX maintenance remain pending.


### Earlier on October 23: SSH hardening and native media update acceptance

Seven Enterprise hosts now enforce at most four SSH authentication attempts and bounded peer-liveness checks, preserving existing authentication. Git/Ops existing cron directories are root-only. Independent checks passed; fresh vendor SCA scores are now 54 to 59 percent with seventeen additional passing controls, and authenticated Phoenix rendering passed. The October 23 native unattended update window completed on all three media hosts, including Media Operations at 04:58:24 UTC. Newly installed kernel boot activation remains separate and pending. [Implementation, resource inventory and measured limits](../implementations/ssh-session-guard/README.md). Broader configuration/vulnerability remediation, scan-origin isolation, coordinated RelayX maintenance and clean rebuild acceptance remain unfinished.

### October 23: subsequent media boot and client-removal acceptance

Three media guests booted the installed security kernel sequentially, with idle/recovery gates, actual API/storage/egress checks and no forced stop. Six internal HTTPS front doors passed CA trust/hostname verification and HTTP 200. Four unused Telnet clients were removed; fresh vendor checks passed and protected authentication remained unchanged. Phoenix shows zero confirmed pending reboots and current scores. [Source, component runbook and dated limits](../implementations/media-kernel-remediation/README.md).

### October 23: recurring source-to-index delivery acceptance

Focused privilege/module auditing is extended to the three media guests; each harmless probe reached Wazuh alerting and its index. Sixteen Enterprise sources delivered identified test logs to Security Onion. Ten existing Linux guards now emit rate-limited local markers and the read-only collector checks arrival; native scheduled runs and Phoenix rendering are accepted. Missing/partial/stale evidence cannot appear healthy, and missing test logs never trigger restarts. [Source, runbook and exact scope](../implementations/enterprise-delivery-proof/README.md). Vendor scores are not redefined by these probes.

### October 23: package cleanup, native trust and fresh assessment

Controller Telnet removal passed dependency review, fresh vendor assessment and management/service acceptance; score is now57%. Three media guests lost only their oldest kernel components while both protected boot options remained unchanged. CTRL default certificate trust now includes exactly the independently verified existing lab root. A reversible assessment dependency refreshes the database first; the fresh eleven-target run and actual Phoenix rendering passed. [Implementation, commands and dated limits](../implementations/enterprise-package-hardening/README.md). New library advisories and retained fallback matches remain visible for supported role-aware remediation; the changed database prevents attributing every count delta to this batch.

### October 24: installed libraries versus running processes

Existing scheduled owners had already installed the supported core-host fixes; exact guarded Brotli updates completed on the Git and operations workstations. A recurring read-only process probe now identifies activation debt across the actual eleven-host Enterprise Linux inventory. Phoenix desktop/mobile attention panels and local notification delivery passed. Nineteen tests and a production read-only installer match check passed. Wazuh manager-collected patched versions now pass identity-matched verification for both workstations; direct native assessment independently collected installed versions. Search-index package document acceptance remains outside this check. [Implementation and command-level deployment/recovery](../implementations/enterprise-library-activation/README.md).

### October 24: runtime, audit and restore acceptance

Nine staged guest shutdown/start cycles and Forge management-service activation passed. No host reboot or force-stop was used. Protected sudo logging on Git/operations now passes two SCA controls and real events reached Wazuh manager and search index with TLS identity verification. Ten scheduled delivery checks and eleven passive package assessments passed. Added a source-grounded restore runbook and read-only isolation verifier; a fresh isolated restore with that wrapper remains pending. [Implementation, limitations and rollback](../implementations/enterprise-runtime-acceptance/README.md).


### October 25: NAS retention and focused security remediation

Arrakis backup snapshots now use seven days separately from the general 30-day policy. Existing five recent snapshots were preserved; no immediate space reclamation is claimed. Caladan rolling metadata verification passed with zero GUID mismatches and SOURCE retention on eight jobs. Git/Operations GRUB files are root-only with post-kernel-install/removal protection; services and boot identities were unchanged. [Sources, exact commands, evidence and remaining limits](../implementations/storage/retention-hardening/README.md). Next scheduled expiry acceptance and broader security/rebuild work remain pending.


### October 25: resource inventory and applicability follow-up

Published both hypervisors, 41 guest configurations, storage/bridge dependencies, eleven running OS versions and actual Forge-02 carrier state. Added Phoenix AppArmor diagnostic tools through an exact three-package native plan; profile enforcement was not changed. Protected recovery backup exceptions remain untouched and the first new retention cycle is still pending. [Evidence, commands and limitations](../implementations/proxmox/rebuild-inventory/README.md).


### October 25: recovery-name exceptions resolved

The previously held backup candidates had ordinary notes matching only current/original VM names, not separate protection instructions. Removed 21 redundant archives (102.4 GB logical) while retaining five successful copies for each recovery guest and verifying matching source/recovery snapshot fallback. No immediate physical reclamation is claimed. Two read-only Phoenix collectors gained kernel/module/cgroup/clock/SUID restrictions and passed fresh-output acceptance without restarting interactive services. [Source, tests and evidence](../implementations/storage/recovery-prune/README.md). Scheduled snapshot expiry and broader security/rebuild work remain pending.


### October 25: reporting isolation and retired templates

Two more Phoenix reporters now restrict kernel, cgroup, clock and SUID changes and passed fresh-output checks without API or console restarts. Two redundant retired CA-template archives were removed, leaving five verified successful copies. Kali archives remain intact because pruning would remove a distinct configuration. Recovery metadata verification passed for 13 datasets with zero GUID mismatches. Physical reclamation awaits snapshot expiry; full rebuild acceptance remains pending. [Source and evidence](../implementations/storage/reporting-template-retention/README.md).


### October 25: monitoring recovery and dependency repairs

Expanded scheduled supervision to 15 evidence sources. Fixed a stranded Plex usage timer, restored downloader DNS, selected the correct storage node for content queries, and distinguished healthy ZFS messages and an intentionally stopped Range scanner. Scheduled acceptance shows 14 active sources current, scanner explicitly expected offline, no inventory errors and all four media HTTPS checks healthy. Genuine media application warnings remain visible. [Source, limits and receipts](../implementations/monitoring/evidence-recovery/README.md).


### October 25: independent monitoring and critical replica restored

MON now independently checks controller endpoint availability and supervisor freshness. Six metric tests and healthy/three-failure Prometheus scenarios passed. Expanded the dedicated critical-replica filesystem from 160 to 256 GiB after checking physical thin-pool headroom; the guarded 45.3 GB seven-VM copy passed checksum/VMA validation, retained two sets and preserved its reserve. Capture loss remains real: a larger-buffer trial did not improve it and was reverted; one worker saturates during bulk traffic. No inspection bypass or rule removal was used. [Implementation and dated receipts](../implementations/monitoring/independent-supervision/README.md).


### October 25: Caladan replica verified; readback pacing installed

Seven critical VM copies passed destination checksums and representative native archive verification; local originals remain. The next-run worker now limits copying and verification input to 20 MiB/s. Four unit tests and deployed byte/decompression checks passed. Full next-run acceptance remains pending. Capture loss persisted after the prior copy completed; the sensor issue remains open and its alerts remain enabled. [Evidence, implementation and limits](../implementations/monitoring/replica-pacing/README.md).


### October 25: SSH message-authentication hardening

MON, LOG and the issuing CA now permit three strong encrypt-then-MAC algorithms. Fresh authorized connections passed and forced SHA-1 MAC negotiation was rejected on each host. Password authentication and all other effective SSH settings were preserved; application services remained operational. [Commands, implementation and evidence](../implementations/security/ssh-macs/README.md).


### October 25: SSH hardening extended; CA dump limits locked down

Extended the guarded MAC policy to Forge-01, Argus and Wazuh, preserving all other effective SSH settings. Fresh authorized management access, cluster peer access/quorum and monitored services passed. Fixed a reload-state race with three regression tests. The issuing CA now has zero live and persistent soft/hard core-file limits, verified HTTPS health and unchanged PID; its soft limit was already zero before this change. [SSH evidence](../implementations/security/ssh-macs/README.md) and [CA implementation](../implementations/security/ca-core-limit/README.md).


### October 26: unattended operation remains the primary acceptance objective

Deployed a five-minute independent workflow observer for 13 Enterprise Linux hosts and repaired nine stranded recurring collector schedules. Twelve regression tests pass. Certificate renewal passed live served-certificate acceptance. Seerr update execution now reaches its security audit, which rejected the candidate; it was not installed. Three integrity reviews and the Wazuh inspection transport remain unresolved. MON and Phoenix expose these findings; seven-day observation and recovery acceptance are not complete. [Implementation, evidence and limits](../implementations/monitoring/unattended-workflows/README.md).


### October 26 follow-up: Wazuh inspection gap resolved

All 13 registered Enterprise hosts now return workflow inspection through authorized transports. A controller-only forced command closes the Wazuh gap and rejects arbitrary commands. Daily bounded integrity attribution runs independently on the three media hosts and exposes aggregate evidence in Phoenix. Twenty regression tests pass. Three integrity reviews and the security-blocked Seerr candidate remain; no baseline was accepted and seven-day autonomy is not yet verified. [Source and operating procedure](../implementations/monitoring/unattended-workflows/README.md#automated-integrity-attribution).


### October 26: bounded failed-application recovery enabled

Seven media services now have independent, rate-limited failed-service recovery. Healthy processes and effective dependencies were unchanged at deployment. The isolated native failure/manual-stop/budget tests and 28 regression tests pass. Recovery decisions are visible in Phoenix. This does not yet resolve integrity review, a security-rejected update or all application-level fault classes. Whole-repository accuracy reconciliation is queued after full autonomy acceptance. [Implementation and limits](../implementations/monitoring/unattended-workflows/README.md#bounded-application-recovery-deployed-october-26).


### October 26: durable recovery receipts

Automatic recovery now retains bounded attempt/outcome history instead of losing it on the next healthy poll. Phoenix shows recent actions, and the observer checks recovery-policy completeness. Thirty regression tests pass. All 13 hosts inspect, 244 schedules are registered, and recovery receipts from three hosts are current. Four security/integrity findings remain visible. [Audit implementation and limits](../implementations/monitoring/unattended-workflows/README.md#durable-recovery-history).


### October 26: verify the age of underlying integrity scans

The unattended observer now rejects stale underlying scans even when their attribution summary was generated recently. Required missing/invalid attribution is actionable attention. Thirty-three regression tests pass; the deployed read-only check returns all 13 hosts, with three integrity reviews and one blocked application update still visible. No application restart or baseline acceptance occurred. [Current checkpoint and rebuild inputs](../implementations/monitoring/unattended-workflows/README.md#current-checkpoint-october-26-source-freshness-validation).


### October 26: full infrastructure reboot exercise prepared

A one-time staged reboot has been prepared for both network appliances, both NAS systems and both Forge hosts with the running guests. Execution remains pending; RelayX reboot permission is a preflight blocker. The coordinator refuses a partial reboot when that permission is absent. [Implementation, dependency order, cancellation and verification limits](../assessments/full-infrastructure-restart/README.md).


### October 26: runtime validation after deferred reboot

The scheduled full reboot stopped before changes because switch reboot permission was absent. It was retired with failure evidence retained, and current runtime checks passed within their documented limits. This is not boot-recovery acceptance. Three integrity reviews and one blocked application update remain. A newly running guest on Forge-02 invalidates the historical empty-host assumption; future reboot planning must account for it. [Verified outcome and limits](../assessments/full-infrastructure-restart/README.md#current-outcome-runtime-checks-completed-reboot-not-performed).


### October 26: autonomy security-remediation staging

The observer still reports three integrity reviews and the application update security gate. A separately staged Seerr dependency graph now reports zero production audit findings without suppressions; full build/native-runtime checks and deployment acceptance are not yet complete. Production remains unchanged. [Commands and evidence](../implementations/monitoring/unattended-workflows/DEPENDENCY-REMEDIATION.md).

Retention correction: after the earlier reboot checkpoint, the operator requested removal of redundant failed-run artifacts. Those artifacts were removed; a brief skipped-reboot record and runtime-validation evidence remain. No reboot or boot-recovery acceptance is claimed.
