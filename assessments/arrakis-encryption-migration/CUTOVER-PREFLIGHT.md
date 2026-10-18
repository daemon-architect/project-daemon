# Arrakis encrypted working datasets — preflight, not deployment

Observed 2026-10-18 while the encrypted Caladan recovery copy remains active. No Arrakis encrypted working datasets have been created by this preflight, and no shares or guest state changed.

## Current evidence

- One complete 792,002,560-byte Debian ISO in the immutable migration snapshot matched SHA-256, ownership and mode between Arrakis and encrypted Caladan. This is representative content evidence, not a full restore test.
- Four completed tasks have passed metadata checks; the four larger tasks remain in progress. The independent five-minute verifier and one-minute safety guard remain active.
- Arrakis pool is healthy. Thirteen selected datasets currently allocate 12,426,624,629,496 bytes to current data and 2,536,636,095,048 bytes to snapshots. Available capacity was 16,590,373,891,040 bytes.
- A current-data-only duplicate would leave an estimated 4,163,749,261,544 bytes free. Duplicating current data and all historical snapshots would leave only 1,627,113,166,496 bytes, below the 2 TiB safety reserve. These are allocation estimates, not guaranteed encrypted-copy sizes.
- Live Forge inspection found eleven running guests, no active disks on the checked Arrakis-backed VM/ISO/BACKUP storage IDs, and seven unused disk references retained. This does not clear stopped guests, direct NAS mounts, bind mounts, shares or backup writers.
- Arrakis exposes four enabled NFS shares and six enabled SMB shares. Detailed local preflight remains inside the operations workspace.

## Preferred sequence, still gated

1. Finish all eight encrypted Caladan recovery tasks; verify snapshot history, filesystem properties, encryption, content and recovery acceptance. Recheck both pools and growth.
2. Verify and escrow new Arrakis encryption keys through the established protected recovery mechanism before production use. Explicitly test key recovery and boot/unlock dependencies. Never publish keys or their private recovery material.
3. Rehearse the exact local unencrypted-source to encrypted-target transfer and property inheritance with small synthetic data. The production copy must use distinct new datasets, not overwrite originals.
4. Stage encrypted working datasets from a current snapshot only, with current capacity and conservative growth/headroom gates. Keep historical snapshots in the encrypted Caladan recovery copy and unchanged plaintext originals. Do not duplicate all history into the new Arrakis working datasets at the cost of the safety reserve.
5. Verify the local encrypted copy. Plan a bounded final synchronization: quiesce affected writers, preserve rollback snapshots and confirm consistent application state. Source snapshots alone do not prove application consistency.
6. Switch share/export paths and dependent consumers in a coordinated maintenance window. Validate Forge NFS/storage IDs, stopped-guest references, media imports/playback, backups, logging and other clients. Keep management access and independent recovery available.
7. Retain originals and historical recovery until explicit acceptance criteria pass. Do not delete plaintext originals, release migration holds or declare full encryption merely because a replication task succeeds.

## Unresolved gates

- Remaining large transfers and full acceptance checks are not complete.
- The exact encrypted working-dataset names, key automation and local transfer commands require rehearsal and review against the installed TrueNAS version.
- Legacy iocage and the TrueNAS system dataset are outside the current copy allowlist. Assess their data and startup dependencies before any claim that all Arrakis storage is encrypted; no whole-pool retirement is authorized by this step.
- Actual copy size, new writes and safety reserve must be checked again immediately before staging. If the gate fails, stop that phase instead of deleting history or originals to make room.
- The media-host kernel activation and broader security remediation remain separate open work. They must not silently replace this migration.

RelayX/Wi-Fi redesign remains deferred until migration acceptance, as requested.

## Local encrypted-copy rehearsal — verified 2026-10-18

A disposable Arrakis-local rehearsal passed initial and incremental recursive ZFS transfers from an unencrypted source into an independently encrypted destination. Checks passed for full synthetic-file content, ownership, mode, user extended attributes, NFSv4 ACLs, read-only target state and explicit 1 MiB child record size. The synthetic datasets and ephemeral root-readable test key were removed. Production data, shares and recovery tasks were not modified by the rehearsal.

Evidence: rehearse_local_encryption.py and local-encryption-rehearsal.json. The rehearsal does not prove production key escrow, boot-time unlocking, full application recovery or final-cutover acceptance. Those gates remain required. Four production recovery tasks remain active; four are complete. Production Arrakis encryption is not yet deployed.

## Production key-recovery mechanism preflight — 2026-10-18

The existing protected CMS recipient on CTRL was rechecked: root-owned 0600 private key, private parent directory, matching certificate/public key, certificate valid for at least the next thirty days, and successful synthetic in-memory encryption/decryption round trip. No production Arrakis dataset key was generated, changed or exported. See check_recovery_recipient.py and recovery-recipient-preflight.json.

Production-key acceptance still requires generating a distinct Arrakis dataset key, retaining it through the supported TrueNAS key-management mechanism, encrypting its recovery export to this recipient, keeping protected recovery copies through the established CTRL/Forge workflow, and validating the actual key against the new encryption root. Confirm normal boot/unlock dependencies and restore access before production cutover. A synthetic envelope test does not prove those future steps. Encryption of stored data does not replace access control or protect against an already-authorized online compromise.

Current replication remains active. A later snapshot coverage check matched 251 of 346 expected snapshot GUIDs without mismatches; snapshot counts are not byte-progress percentages. Four completed datasets pass their metadata gates, while the four large tasks continue. No originals deleted, shares switched or production keys created.
