# Recovering the controller management identity

[Native restore lifecycle](README.md) · [Collector bootstrap](../../phoenix-clean-install/providers/inventory/README.md) · [Deployed detail](SCREENSHOTS-20261101.md)

The native rotating-restore worker owns the temporary guest, timeout, local-storage restore, application acceptance and cleanup. The supplementary identity observer performs local reads inside that exact NIC-free CTRL copy; it never provides another route into production. The source VM is neither restarted nor modified. A matching recovered key is useful recovery evidence, but does not establish a live remote authentication or clean installation.

## Actual acceptance

The current post-provisioning CTRL backup on encrypted Caladan storage was restored on 1 November. Native application/TLS/session checks passed; seven protected-identity checks passed; no NIC was configured; automatic boot was disabled; the worker removed its owned copy. [Acceptance](../../phoenix-clean-install/providers/inventory/identity-recovery-20261101.json) contains no key material, public-key fingerprint or run identifiers. [Publisher](identity-publisher-20261101.json) and [deployed desktop/mobile checks](identity-ui-20261101.json) prove different parts of the path.

The first probe incorrectly invoked `ssh-keygen` as root against a correctly group-readable service key. The corrected probe runs derivation as `phoenix-inventory`, retaining the existing access policy. The original rejection was preserved locally and the current-backup restore was repeated successfully. The UI verification also exposed missing freshness context in its click handler; the real deployed modal and independent functional panel now pass. No broad credential or source-access exception was added.

## Publisher installation and prerequisites

Use the accepted Debian 13 controller and existing native restore worker/units on Forge. Python 3, OpenSSH, the already authorized pinned root management transport and a root-only configuration are required. This publisher uses that existing management identity; it is **not** the limited inventory RPC key. Keep that authority separate from the web process. Review this prerequisite locally rather than copying a root SSH identity into Git or a clean test guest.

For a fresh accepted controller with the fixed management transport already provisioned, run from this directory as root:

```sh
install -d -m 0755 /usr/local/lib/daemon
install -m 0644 restore_identity_status.py /usr/local/lib/daemon/restore_identity_status.py
install -m 0755 restore_publisher.py /usr/local/sbin/daemon-restore-assurance-publisher
install -d -m 0755 /etc/daemon
install -m 0600 publisher.example.json /etc/daemon/restore-assurance-publisher.json
# Set the actual private Forge host locally in the root-only file.
install -m 0644 daemon-restore-assurance-publisher.service daemon-restore-assurance-publisher.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now daemon-restore-assurance-publisher.timer
systemctl start daemon-restore-assurance-publisher.service
systemctl show daemon-restore-assurance-publisher.service -p Result -p ExecMainStatus
```

Checkpoint an existing publisher, helper, units and permissions before applying the coherent update. The production deployment changed only the existing publisher/helper and UI sources; its five-minute timer, native restore worker and remote authority were retained. A later automatic cycle must advance the real status file. Read `/opt/daemon/state/phoenix/restore-assurance-current.json` using a bounded allowlist, then inspect Operate → Isolated restore verification → CTRL.

The wrapper reads only native curated status plus three fixed, bounded protected receipt files. `restore_identity_status.py` requires the exact native run and backup point, timestamps inside the accepted run, successful application result, disconnected network, disabled auto-boot and completed owned-copy removal. It forwards only seven named booleans and dated scope. Wrong, stale, missing or incomplete identity evidence cannot leave a current verified CTRL label. Failure of the transport makes the whole status explicitly unavailable; no synthetic success is generated.

## Repeat the owned-copy identity test

Use the [inventory recovery launcher](../../phoenix-clean-install/providers/inventory/recovery/launch_identity_acceptance.py) only on Forge root after installing the documented native worker and independent expiry guard. Copy the probe and `.in` observer beside their published paths. Record the Unix time of the **post-identity-provisioning** backup locally, inspect eligibility/capacity, then:

```sh
cd implementations/phoenix-clean-install/providers/inventory
python3 -B -m unittest test_identity_probe -v
python3 recovery/launch_identity_acceptance.py \
  --minimum-backup-created-at '<POST_PROVISIONING_BACKUP_UNIX_SECONDS>' --execute
```

The launcher pins the currently accepted worker hash/cohort, rejects existing test IDs, requires healthy independent expiry, three hours of admission headroom, no active Proxmox tasks, at least 150 GiB local space and 24 GiB available RAM, and a recent current CTRL backup. The current public identity digest remains in protected process memory and the guest inspection request, never the JSON result; no detached observer is needed. The current native hook rechecks owner/name/description, disk ownership, NIC absence and disabled boot before guest execution. The native worker owns cleanup; do not replace a failed graceful stop with a force stop. The current date-floor wrapper delegates to the same identity-integrated native worker; the old detached observer is retained as historical source. See [native integration and operations](NATIVE-IDENTITY.md) for current setup and acceptance.

Require native verified application state, seven true checks, `key_material_returned=false`, current run/backup correlation and confirmed owned-copy removal. A missing digest reference is unverified, never pass. Any historical rendered observer file and every identity reference remain inside the lab. None belongs in an export, Git or screenshot.

## Tests, stop conditions and rollback

```sh
python3 -B -m unittest discover -s . -p 'test_identity_status.py' -v
```

Nine correlator tests cover wrong run/backup, cleanup/isolation, timestamps, missing/failed booleans, unknown-field confidentiality and nonmutation. Six probe tests cover service identity, caller denial and reference checks. The UI module includes four browser contracts and deployed desktop/mobile acceptance.

Stop on changed worker hash, unknown ownership, network attachment, stale backup, unexpected service account, missing configuration, key mismatch or cleanup requiring review. Do not change key permissions to make the probe pass. Restore the exact publisher/helper/unit and matching frontend checkpoint set if a deployment fails, keep the existing native rotation/expiry worker intact, and verify a later native publication and real modal again. A current restore does not prove recovery of newer application changes made after the selected backup.


The [native integrated path](NATIVE-IDENTITY.md) supersedes the one-shot detached observer for recurring CTRL acceptance. Current identity comparison is part of each eligible native run; no additional schedule or external model is used. Its dated full test remains separate from the earlier one-shot receipt above.
