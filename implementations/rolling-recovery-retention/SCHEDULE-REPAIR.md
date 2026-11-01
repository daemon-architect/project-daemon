# Deploy and operate the schedule-aware recovery check

Target: existing Caladan TrueNAS installation with Python 3, `truenas_api_client`, zettarepl and ZFS CLI. No package installation or service restart is required. Existing eight automatic recovery jobs and thirteen expected production filesystems must already be configured, along with unlocked encrypted destinations and the protected source transport. This is a component repair, not a clean NAS bootstrap.

## Prerequisites and configuration

The deployed checker and root-readable immutable property manifest reside in `/mnt/caladan/enterprise/operations/arrakis-migration/`. The manifest is intentionally not exported: it is site-specific evidence and can contain private paths. Its schema is `migration_snapshot` (historical string), `snapshots` (historical path to GUID records), and `properties` (normalized source dataset path to `acltype`, `aclmode`, `aclinherit`, `recordsize`, `xattr`, `casesensitivity`). Retain its provenance and preserve it; do not manufacture an old baseline from current values. A new environment needs an explicitly accepted property baseline before enabling this checker. Production source paths use `Datastore00/encrypted/`; destinations use `caladan/enterprise/arrakis-recovery/production/`. The existing middleware cron description is `Arrakis migration metadata acceptance check`, enabled every five minutes. The existing native transport supplies secrets in memory; Git supplies none.

Run on a review workstation from this directory:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -v
sha256sum completion_verifier.py install_verifier.py migration_status.py
```

Stage reviewed files through your existing protected administration path. On Caladan, use a root shell and an explicitly selected installation directory. First inspect the installed checksum; it must match the version you reviewed. Stop on unexpected drift.

```sh
sha256sum /mnt/caladan/enterprise/operations/arrakis-migration/completion_verifier.py
python3 install_verifier.py --source ./completion_verifier.py --expected-current-sha256 '<VERIFIED_CURRENT_SHA256>'
python3 /mnt/caladan/enterprise/operations/arrakis-migration/completion_verifier.py
python3 install_verifier.py --check --source ./completion_verifier.py --expected-current-sha256 '<REVIEWED_NEW_SHA256>'
```

The installer keeps prior source and cron command under a root-only `verifier-before-scheduled-overlap-*` directory, writes mode 0600 atomically, changes only the cron integrity pin, and verifies that the enabled policy and schedule remain unchanged. A failed pin update restores both. It never starts replication, changes retention, unlocks storage or approves cutover. Deployment here used the established hash-checked privileged middleware wrapper; the standalone installer's transactional behavior has six isolated tests. Its existing-install `--check` is read-only. Do not treat deployment as metadata acceptance: inspect the next naturally generated `/var/run/daemon-arrakis-verification.json`.

## Acceptance and failure handling

- During 01:00–01:50 New York time, active jobs with bounded native timestamps may report IN_PROGRESS. Prior completed-window snapshot presence is still mandatory. Source/destination GUID and filesystem-property acceptance is deferred.
- Once jobs finish, require RECOVERY_METADATA_VERIFIED, scheduled PASS, thirteen expected snapshots, zero missing/mismatched GUIDs and no property issues. The 01:50 deadline selects the new day's midnight snapshot. Day selection uses absolute timestamps so the repeated November hour cannot regress to yesterday's snapshot.
- Disabled schedules, native errors, missing snapshots, stale/future completion or activity past the deadline remain FAIL. Unexpected checker exceptions remain CHECK_FAILED; its error class is forwarded without raw middleware output.
- Neither metadata result proves file-content correctness or application restore readiness. Retain the separately dated isolated restore evidence.
- If current jobs fail, inspect native task state, pool capacity, encryption/key availability and resumable receive state. Do not delete snapshots, clear receive tokens, reset evidence or retry transfers blindly.

The adapter at `/home/truenas_admin/migration_status.py` forwards only bounded verification fields, including reason code, error category and verification mode. Preserve its existing mode/ownership and forced SSH access policy when replacing it. The controller observer reads it through the existing authorized path; the model refreshes automatically. Phoenix's current source and provenance are under the linked clean-install package. Live desktop/mobile GET-only acceptance is separate from the earlier R69.10 isolated cold-build receipts; a new whole-environment rebuild is not claimed.

## Rollback

Use the exact checkpoint printed by the installer, not an arbitrary wildcard. Restore its prior source with a newly matching pin through the same transactional installer:

```sh
python3 install_verifier.py --source '/mnt/caladan/enterprise/operations/arrakis-migration/<EXACT_PRINTED_CHECKPOINT_DIRECTORY>/completion_verifier.py' --expected-current-sha256 '<VERIFIED_DEPLOYED_SHA256>'
python3 /mnt/caladan/enterprise/operations/arrakis-migration/completion_verifier.py
```

 From a local root Python session, load that checkpoint's `cron-command.json`, verify its cron ID/description and prior script checksum, then restore both source and pin together using `install_verifier.atomic` and `Client.call('cronjob.update', ID, {'command': PREVIOUS_COMMAND})`. Keep the schedule and enabled policy intact. Re-run the restored checker and inspect its dated result. The previous source can legitimately reproduce the overlap bug; do not call it healthy merely because rollback succeeded.

Phoenix files were checkpointed under `/var/backups/daemon/recovery-evidence-*`, with the release-identifier follow-up under `recovery-version-*`. Restore only the explicitly changed files from their own checkpoint, preserve modes/owners, then verify the source inspector and displayed release. The model module is reloaded by its recurring job; static files need no API restart. This rollback does not change data or replication policy.


## Repeated-hour native jobs — 1 November 2026

TrueNAS reran the 01:00 task after the daylight-saving clock moved back; that native job succeeded. The checker keeps the current midnight snapshot day and recognizes a second bounded 01:00–01:50 window only for active jobs whose native `job.time_started` belongs to that repeated hour. A first-hour job carried into the repeated hour remains overdue, even if its progress heartbeat is fresh. Missing job-start proof is not accepted. Missing snapshots, native errors, disabled schedules and clock failures still block. The original first-window deadline is not extended for a carried-over job.

The checker and native pin were updated together with rollback, leaving the five-minute cadence and every replication job unchanged. [Dated observed scheduler behavior and deployment](verification-clock-change-20261101.json). Twenty-six verifier/installer tests now pass, including fresh repeated-hour runs, old carried jobs and missing-start evidence. This remains metadata verification; no content/application restore readiness is claimed.
