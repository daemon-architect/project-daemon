# Identity acceptance in every native controller restore

[Restore lifecycle](README.md) · [Current identity proof and publisher](IDENTITY-RECOVERY.md)

The existing daily eligibility/weekly rotation now performs the seven protected-identity checks as part of **each CTRL restore**. No separate observer, recurring timer, root key, provider access or manual refresh is needed. Other restore profiles retain their original inspection and acceptance. The production source guest stays running.

Before creating a restore, the fixed source CTRL guest supplies only a SHA-256 of its current public identity through the existing guest-agent policy. The reference stays in process memory. After ordinary application/TLS/session acceptance, the worker rechecks exact temporary name/owner, NIC absence, disabled boot and local disk ownership, then runs the reviewed probe inside the copy. A fixed allowlist accepts only seven booleans plus explicit `key_material_returned=false`. Failure prevents native verification; valid result metadata is saved root-only. The existing expiry/cleanup logic remains responsible for removing only the owned copy. Phoenix's existing publisher accepts the identity only after exact run/backup/timestamp/application/cleanup correlation.

## Inputs and build

Forge-01, Proxmox 9.2.24 / Debian 13 / Python 3.13, existing QEMU guest-agent policy, configured current CTRL inventory identity, existing four-profile restore worker/rotation/independent expiry, protected Caladan backup and local restore storage are prerequisites. Native checks retain the original admission headroom, bandwidth, resource, source/backup and no-force-stop rules.

`controller_identity_recovery.py` is generated from `controller_identity_recovery.py.in` and the published isolated probe. It contains code, never a populated key reference. Reproduce its exact bytes from this directory:

```sh
python3 build_native_identity.py \
  --probe ../../phoenix-clean-install/providers/inventory/verify_restored_identity.py --check
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

Fourteen new tests cover the fixed source, malformed/truncated results, exact ownership, NIC/onboot rejection, lease, complete boolean schema, reference non-disclosure, other-profile continuity and native failure propagation. The thirty prior restore/serial/local-service tests also passed locally before deployment.

## Install or upgrade

For a fresh role, install the helper before the new native worker as part of the [existing role's documented installation](README.md):

```sh
install -d -m 0755 /usr/local/lib/daemon
install -m 0644 controller_identity_recovery.py /usr/local/lib/daemon/controller_identity_recovery.py
install -m 0755 enterprise_restore.py /usr/local/sbin/daemon-enterprise-restore-assurance
```

Supply the role's protected configuration, current cohort identities, backup/storage and native units separately. Do not enable a restore schedule before its independent expiry guard and application/backup prerequisites pass. This is not a clean whole-environment reconstruction claim.

On the established Forge installation, with no current restore/candidate/native task, use the guarded upgrader from this directory:

```sh
python3 install_native_identity.py --expected-worker-sha256 '<REVIEWED_PRIOR_WORKER_SHA256>'
```

It refuses an existing helper, changed source, active work or wrong cohort; verifies the current source reference without printing it; checks that the existing encrypted archive planner selects the worker/shared modules; checkpoints the previous worker root-only; writes the helper and worker atomically with preserved protections; and requires healthy native rotation/expiry status. Failure restores the old worker and removes only the newly created helper. It does not change units, schedules, network, passwords or the original VM.

The native encrypted configuration archive already selects both `/usr/local/sbin/daemon-*` and `/usr/local/lib/daemon`. The [actual new archive verification](native-identity-backup-20261101.json) decrypted inside a protected temporary directory and verified the exact two new files, root ownership and nonwritable modes; no archive content was returned. Five encrypted copies remain. This proves input coverage/integrity, not a host restore.

## Operations and acceptance

Normal native `cycle` selection performs identity acceptance automatically for CTRL. To request the same native CTRL test manually during an eligible window:

```sh
python3 /usr/local/sbin/daemon-enterprise-restore-assurance run ctrl
python3 /usr/local/sbin/daemon-enterprise-restore-assurance status
```

The optional [date-floor wrapper](../../phoenix-clean-install/providers/inventory/recovery/launch_identity_acceptance.py) now delegates directly to that same native path; its old detached observer template is historical and is not scheduled. `--minimum-backup-created-at '<POST_PROVISIONING_BACKUP_UNIX_SECONDS>' --check` validates only source hashes/date without creating a guest. `--execute` additionally invokes the existing guarded native lifecycle. A successful preflight is not application or recovery acceptance.

Require actual native application and identity checks, current native identity receipt, exact publisher correlation, owned-copy removal, a later automatic publisher cycle and deployed Phoenix CTRL detail. [Actual full native acceptance](native-identity-acceptance-20261101.json) passed in 750 seconds: local application checks, all seven identity checks, exact current-run correlation and graceful owned-copy removal. The existing five-minute publisher exposed the new result naturally, and real desktop/mobile Phoenix details passed. The thirty prior tests plus fourteen new tests passed locally; all fifty-three tests, including the publisher correlator, passed in the repository. [Reviewed live captures](SCREENSHOTS-NATIVE-20261101.md) show the new native check as part of application acceptance. No healthy result is inferred from unit-test fixtures or a backup archive.

## Failure and rollback

Stop on changed source, missing current reference, unsupported agent policy, wrong owner/disk, any NIC, automatic boot, incomplete/mismatched result, expired lease or cleanup requiring review. Keep the native independent guard running; never substitute a forced power stop. Identity mismatch is a failed recovery result, not permission to alter credentials or accept an old identity.

For an unused failed deployment, verify the installed worker/helper digests, wait for any owned test to finish and its cleanup to pass, then atomically restore the exact checkpointed prior worker/mode/owner and remove only this helper. Native schedules and protected data remain intact. Restore the coherent Git/manual-launcher/runbook version with the worker; do not keep a newer wrapper pinned to a prior source. Historical observer/acceptance artifacts retain their original scope. Verify the native rotation/expiry status and Phoenix evidence after rollback.
