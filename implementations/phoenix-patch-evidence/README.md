# Phoenix R59 — Current patch evidence

> **Status reconciled 22 October 2026:** R59 is a historical release; R62 is the latest recorded deployed release. The controller headroom blocker below was resolved and all five core update targets completed. See [successful rollout](../controller-update-headroom/README.md) and [controller replacement](../controller-lvm-replacement/CUTOVER.md). Journal deletion was not used. [Current delivery status](../../docs/CURRENT-STATUS.md).

Deployed and authenticated-browser verified on 21 October 2026. Operate → Updates (`/#updates`) distinguishes installation eligibility from dated installation outcomes. Historical reboot flags no longer imply a current pending reboot. Current observations must be less than thirty minutes old; absent core-group evidence is explicitly unknown. Inventory uses the last synchronization timestamp rather than a package-record change date. Maintenance holds show the current reason instead of hardcoded migration text.

## Implementation and dependencies

`ui.patch` is the exact reviewed command.js delta against deployed R58. It consumes existing authenticated improvements data, `internet_updates.hosts[].reboot_status`, and inventory `last_sync_at`/`sync_healthy`. No new listener, browser authority, service restart or package installation is introduced by this UI patch. Existing storage R58 panels are preserved. Missing evidence is not a successful result. Per-host installed/candidate version coverage remains incomplete; this release does not claim complete patch compliance.

## Deployment and rollback

On the controller, copy the current R58 web release into a new R59 directory; apply `patch --dry-run command.js ui.patch` followed by `patch command.js ui.patch`. Run `node --input-type=module --check < command.js`. Update index.html version and release link to R59, add the release history entry, and update cache identifiers. Verify the source hash still matches the inspected R58 before switching. Preserve release metadata and the old web symlink target. Atomically replace the web symlink only after syntax validation; update the release manifest hashes and version metadata together. Authenticate at `/#updates`, check desktop/mobile, current versus historical reboot evidence, and `/#storage`. Roll back by atomically pointing web to the retained R58 release and restoring its release metadata. Do not alter updater guards to roll back a display change.

Production checkpoint: `/var/lib/daemon/patch-evidence-R59`; retained web release: `/opt/daemon/phoenix-next/releases/phoenix-R58`. The browser receipt records actual live acceptance. No secrets or runtime screenshots are included.

## Recovery and update execution

The three media VM backup copies completed and verified. The coordinator now passes all four configured owner recovery gates. The previous core update attempt failed before installation because recovery copies were not verified. After repairing that prerequisite, the existing sequential security updater was retried with MON canary and service checks. Completion of that retry must be verified separately; eligibility is not successful installation. No automatic reboots; Cerberus and RelayX firmware remain manual.

## Verified rollout outcome

The retry completed one security-package update each on MON, LOG and Issuing CA with healthy service checks and no reboot requirement reported. CTRL stopped before installation because free space was below the updater's 4 GiB minimum; Forge was not attempted. The safety gate remains intact. Proposed cleanup of archived local journals was not executed because explicit approval to discard forensic history is pending. Phoenix records and current receipts carry this blocker. These outcomes do not establish complete Enterprise patch compliance.
