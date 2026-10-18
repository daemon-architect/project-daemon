# Arrakis encryption migration — readiness stage

Status on 2026-10-18: preparation complete; production migration is NOT ready for cutover. No production dataset, share, key, quota, replication task, pool feature or service was changed by this stage. No data copy or scrub was started.

## Recommendation

Use native encryption for sensitive data after recovery and copy-verification gates pass. Encrypting at rest helps protect removed/lost disks; it does not prevent ransomware or an authenticated attacker from accessing unlocked shares. Locally stored auto-unlock keys trade unattended availability against protection when an entire functioning server is stolen. Encryption is not a substitute for backups and access control. No zero-risk or zero-data-loss guarantee is justified.

Existing unencrypted datasets cannot be encrypted in place. Prefer dataset-by-dataset migration into new encrypted datasets on the existing Arrakis pool, with separate verified copies on Caladan. Do not rebuild or upgrade the pool to accomplish this. Keep source datasets until destination acceptance and rollback coverage are established. Sensitive backups, logs and VM data are higher priority than replaceable media, but live VM storage requires a coordinated maintenance window.

## Verified facts

- Both systems report TrueNAS 25.10.7 and ONLINE healthy data pools.
- Arrakis root dataset reports approximately 13.6 TiB used and 15.1 TiB available. Root usage includes child datasets; do not sum parents and children.
- Caladan's Enterprise parent has approximately 23.0 TiB available under its existing quota. Existing backup child quota is only 4 TiB; its present share is not automatically a suitable destination for the whole Arrakis copy.
- Caladan's pool encryption is AES-256-GCM and it is unlocked. Its most recent recorded scrub finished with zero errors.
- Arrakis reports no known data errors. Its warning is about supported pool features not enabled, not a reported disk failure. Do not run zpool upgrade for this migration. Its last recorded scrub was canceled; that is not a completed integrity validation.
- Arrakis has active SMB media and Time Machine shares, plus NFS BACKUP, VM, ISO and logging paths. These are service dependencies requiring consumer checks and coordinated cutover.
- Native replication task lists are empty on both systems. Custom backup jobs can exist separately. This is not proof of no backups, but a complete current verified Arrakis data copy has not been established.
- The current Arrakis configuration backup receipt is approximately seven hours old and records encrypted archive integrity, decryption round-trip, secret seed inclusion and no retained plaintext. It does not represent a full data backup or full-system restore test.
- Caladan's existing recovery escrow successfully decrypted in memory and yielded the expected 256-bit key representation. Its encrypted Forge replica matched. No key was printed, persisted outside its existing protected locations or published. Matching this escrow to Caladan's current live encryption root is still UNVERIFIED.
- The prior bounded benchmark measured median write/read reductions of 18.0%/7.5%; live-pool variability prevents a universal overhead claim. See ../arrakis-encryption-benchmark/.

## Ordered execution stage and gates

1. Validate the existing Caladan escrow against its current encryption root through a supported non-disruptive native check. Do not lock or unmount the live pool. Verify the recovery decryption key has an independently usable protected recovery path; the two encrypted escrow files alone are insufficient. No new offline-device requirement is imposed, but disclose the limits of only-online copies.
2. Identify every Arrakis dataset's actual consumers, including Forge attachments, live VM disks, media imports and active file clients. Inventory ACLs, ownership, properties, descendant datasets, snapshots and relevant application-consistency requirements. Existing share inventory is a starting point, not complete dependency proof.
3. Size the intended ZFS transfers including retained snapshots and future writes. Confirm a destination budget under Caladan's Enterprise parent with headroom and no reservation conflicts. Stage a dedicated, unshared migration dataset instead of filling the existing 4 TiB backup share. Review inherited snapshot/retention policies so temporary migration copies do not silently persist or expire. No capacity change has been applied yet.
4. Produce an encrypted configuration backup including the secret seed immediately before changes. Create Arrakis encryption keys through supported TrueNAS management, independently escrow and verify recovery before placing production data under them. Use Arrakis-specific key custody, not Caladan's pool key. Prevent a circular dependency in which the only recovery key resides on storage that requires that key to unlock.
5. Copy a consistent source snapshot to Caladan without deleting or replacing the source. Validate transfer completion, intended snapshots, properties, ACLs, ownership and content. Perform an isolated representative restore and verify application/file access. A configuration backup or on-pool snapshot alone does not pass this gate.
6. Rehearse the supported unencrypted-to-encrypted dataset replication workflow on disposable data, preserving required metadata and descendants. Create the corresponding TrueNAS-managed encrypted Arrakis destination only after recovery/capacity checks pass. Do not use a shell-created production encryption root without validated middleware key custody.
7. Migrate one dataset at a time. Preserve sufficient pool headroom; duplicating every dataset at once would consume most available space and is not the preferred plan. Schedule the final write freeze and incremental copy per consumer. Stop if checksums, ACLs, ownership, quotas, snapshots or key validation differ unexpectedly. Never force a receive that overwrites existing production data.
8. Cut over share paths/mounts only after validation, with explicit consumer recovery and rollback steps. Coordinate Forge for live NFS consumers. Do not reboot hosts or interrupt Plex merely for staging. Confirm media playback/imports, VM disk access, logging, backups and monitoring as applicable.
9. Keep the original dataset and Caladan copy until acceptance. Confirm native key retention and planned startup order. Schedule a controlled reboot/unlock validation separately; a running unlocked dataset is not proof of successful recovery after a boot-disk loss.
10. Remove original plaintext copies only after acceptance and the agreed retention period. ZFS dataset deletion is not secure erasure of old disk blocks: an in-pool migration does not guarantee historical plaintext is unrecoverable on the underlying disks. Whole-drive sanitization/rebuild would be a separate destructive project if that protection is required.

## Outstanding gates

- Current Caladan key-to-pool match and independent decryption-key recovery.
- Full per-dataset dependency/consistency inventory.
- Exact transfer sizes and destination retention/quota plan.
- Verified full data copy and representative restore.
- Supported migration rehearsal and Arrakis-specific key escrow.
- Accepted downtime and post-cutover boot/unlock verification.

These are reasons to hold production cutover, not claims that encryption is unsuitable. The operator requested staging and a candid recommendation; no certainty is fabricated.

## Evidence

`arrakis.json` and `caladan.json` contain allowlisted API metadata only. `recovery-check.json` contains boolean recovery checks and selected backup receipt fields. `pool-review.json` explains Arrakis's warning. `inspect.py` is the read-only metadata collector and contains no credentials. Secret stores, database backups, key files and personal file contents are excluded.

References: [TrueNAS dataset encryption](https://cdn.truenas.com/docs/scale/datasets/encryption/encryptingdatasets/) and [TrueNAS backup guidance](https://cdn.truenas.com/docs/scale/gettingstarted/configure/setupbackupscale/).
