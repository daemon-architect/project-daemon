# Current delivery status

Reviewed **22 October 2026**, against merged implementation and dated acceptance through 21 October. This is the current documentation index, not a fresh live fleet audit. Historical receipts retain their original dates and limits. **Deployed, verified, awaiting activation, and unfinished are different states.**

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
| Media recovery and OS updates | **Complete recovery, install and coordinated activation acceptance** | Three independent recovery copies and three guarded update runs accepted. [Implementation](../implementations/media-audit-acceptance/README.md). All three media guests now have accepted activation with no current reboot requirement; [remaining-guest acceptance](../implementations/media-activation/README.md). Future unattended execution is separate acceptance. |
| Plex activation | **Complete bounded acceptance** | Changed boot identity, active service, HTTP 200, readable media path, running kernel and no reboot requirement. [Sanitized receipt](../evidence/plex-activation-2026-10-21.json). Not a full playback/transcode test. |
| Phoenix release | **R63 deployed and browser-verified** | R60 mobile sidebar labels; R61 update-result wrapping; R62 priority evidence access; R63 collected/indexed package consistency and explicit gap warnings. [R60](../implementations/phoenix-mobile-sidebar/README.md), [R61](../implementations/phoenix-update-results/README.md), [R62](../implementations/phoenix-priority-review/README.md), [R63](../implementations/inventory-consistency/README.md). |
| Priority Review empty dropdown | **Fixed** | Derived event-index access repaired without granting API write access; 845 linked observations retrieved and selectable. [Acceptance](../implementations/phoenix-priority-review/README.md). |
| Wazuh inventory and alert pipeline | **Repaired; coverage limits remain** | Remote-agent inventory indexed and controlled audit events delivered. Manager system/hardware self-inventory accepted; all 445 manager packages now indexed and identity-verified. Twelve collected/indexed counts agree; recurring consistency checks expose regressions. [Pipeline](../implementations/enterprise-security-pipeline/README.md), [manager](../implementations/manager-security-coverage/README.md). |
| Configuration hardening | **In progress** | Seven hosts pass identity-change control; seven-host scores now range 52–58% after 62 additional passed checks across two hardening batches. Audit delivery is verified, not blanket compliance. [Latest evidence](../implementations/user-action-hardening/README.md). |
| Vulnerable package remediation | **Targeted fixes complete; reassessment ongoing** | Obsolete media kernel packages removed while retaining a fallback; 19 DNS-tool/library packages fixed on seven hosts. Fresh passive reassessment shows zero available-fix matches on these seven hosts; this does not clear findings without fixes. [Kernel context](../implementations/kernel-applicability/README.md), [DNS fixes](../implementations/identity-hardening/README.md). |
| Proton profile activation | **Implemented and live accepted** | Supersedes early upload-only staging notes. [Activation](../automation/proton-activation/README.md), [recovery validation](../automation/proton-activation/RECOVERY-VALIDATION.md). |
| Range curriculum | **Pilot delivered; broader rollout unfinished** | Ten-category synthetic lifecycles and evidence controls exist; network-facing learner integration, delegated identities and remaining BSD workflows are not claimed complete. [Scope](../automation/range-exercises/README.md). |
| Repository reproducibility | **In progress — issue #58** | Substantial source/runbooks and acceptance published; clean Phoenix bootstrap, complete cross-system inputs and isolated full rebuild remain unfinished. [Implementation index](IMPLEMENTATION.md). |
| Architecture showcase | **Published** | Reviewed user-supplied October architecture map with metadata stripped and full-size access. [Map](showcase/network-map.md). It is a dated illustration, not current inventory measurement. |

## Next work that is genuinely open

1. Role-aware security-configuration remediation and fresh vulnerability reassessment.
2. Unattended update-window acceptance; the coordinated media activations are complete.
3. Remaining role-aware security coverage gaps; manager package-index recovery is accepted.
4. Complete rebuild inputs and demonstrate an isolated rebuild for issue #58.
5. Broader Range/BSD learner workflows and delegated access; outstanding historical IOC integration and capture/performance work require their own acceptance evidence.

No blanket claim of zero vulnerabilities, complete HA, full-environment restore, or currently healthy live services follows from these records. Missing evidence remains unverified rather than being marked complete.

## Keep status consistent

For each significant delivery, update this index, affected current system pages, open issue acceptance checklists, and Project status in the same publication workflow. Add a superseding link to dated implementation records without rewriting old measurements. A merged implementation PR alone does not satisfy runtime acceptance. Run `python3 tests/verify_documentation.py` before merging.


### October 22: SSH limits and unattended execution

Seven Enterprise hosts have verified pre-authentication SSH limits with existing authentication and sessions preserved. The native core update cycle passed for all five targets. Plex and downloader have matching successful timer executions; media operations post-activation unattended acceptance remains pending. Manager package indexing subsequently recovered in R63; wider configuration remediation remains open. [Implementation and evidence](../implementations/ssh-preauth-limits/README.md).


### October 22: Seerr navigation and CA repair

Deployed the regression-tested navigation preload fallback repair and minimal CA-directory traversal correction. Four simulated navigation tests pass; the patched worker, login and public-settings API are served successfully over verified HTTPS. Seerr starts without the prior CA permission warning. This is not confirmation that the reported phone connectivity incident is resolved; affected-client acceptance remains pending. [Implementation](../implementations/seerr-navigation-recovery/README.md).


### October 22: seven-host audit acceptance and inventory extension

Privilege-transition and kernel-module audit rules are deployed on seven Enterprise hosts. Every controlled module-version probe reached local audit, Wazuh alerting and its search index; manager event latency was 0.381–1.588 seconds. Vendor SCA scores remain 52–58 percent: no score increase or blanket security clearance is claimed. Fifteen-system current platform evidence is included. [Implementation, acceptance and limitations](../implementations/privilege-module-audit/README.md). Media Operations next native unattended cycle, full dependency/rebuild acceptance, scanner isolation and coordinated RelayX maintenance remain pending.


### October 23: SSH hardening and native media update acceptance

Seven Enterprise hosts now enforce at most four SSH authentication attempts and bounded peer-liveness checks, preserving existing authentication. Git/Ops existing cron directories are root-only. Independent checks passed; fresh vendor SCA scores are now 54 to 59 percent with seventeen additional passing controls, and authenticated Phoenix rendering passed. The October 23 native unattended update window completed on all three media hosts, including Media Operations at 04:58:24 UTC. Newly installed kernel boot activation remains separate and pending. [Implementation, resource inventory and measured limits](../implementations/ssh-session-guard/README.md). Broader configuration/vulnerability remediation, scan-origin isolation, coordinated RelayX maintenance and clean rebuild acceptance remain unfinished.
