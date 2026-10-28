# Hypervisor configuration backup coverage and Phoenix R69.4

The configuration exporter saved the main network file but omitted its include directory, shared automation modules and service drop-in directories. The older controller check verified only the main network file and Proxmox storage configuration. It could not establish that these other reconstruction inputs existed in the archive.

Forge-01 now exports those inputs inside the existing encrypted archive. The controller checks an explicit coverage manifest before publishing success or applying the existing five-copy retention. Phoenix distinguishes this expanded coverage from old archive-integrity proof. Its dependency evidence now opens in a dialog at the current position, including the reason behind an unknown state.

[Actual source and hashes](SOURCE-INDEX.json) · [Installed runtime versions](platforms.json) · [Native/UI acceptance](verification.json) · [Capture](screenshots/README.md) · [Forge-01](../../../docs/infrastructure/forge-01.md) · [Forge-02](../../../docs/infrastructure/forge-02.md)

![Actual Forge-01 backup evidence](screenshots/backup-evidence.png)

## Implementation and dependency path

| Owner | Source | Effect |
|---|---|---|
| Forge-01 | [Exporter](forge01-config-export.py), [coverage helper](config_archive_coverage.py) | Plan original inputs plus `/etc/network/interfaces.d`, `/usr/local/lib/daemon` and owned service drop-ins; archive with an explicit manifest; encrypt locally using the existing CMS recipient certificate before SSH transfer |
| CTRL | [Forge-01 worker template](daemon-forge01-config-backup.py), [Forge-02 template](daemon-forge02-config-backup.py) | Existing forced-command, pinned SSH fetch → local decryption check → archive/coverage validation → durable receipt → five retained encrypted copies |
| CTRL | [Backup interpretation](hypervisor_backup_view.py), [guarded model upgrade](install_model_coverage.py) | Both host backup sources become dependency nodes. Old/missing/stale proof remains unknown; explicit native failure remains failed. No restore success is inferred |
| Phoenix | [Exact UI upgrade](install_node_dialog.py) | Reuse the existing escaped node-detail renderer in the existing evidence dialog; preserve unknown-state reasons as last recorded findings; close control and backdrop dismissal remain local UI operations; shared version constant advances R69.3 → R69.4 |

The old network include directory on Forge-01 was empty at inspection; this is a completeness fix, not evidence that missing files caused Forge-02's outage. Two actual Forge-01 service drop-in directories and a small shared automation module were outside the old input selection. Python cache files are excluded. Unexpected network include locations or linked automation inputs stop export for review. Validation checks declared paths, required files/directories, duplicate/unsafe member names and schema. It inspects archive members and never extracts host configuration onto the controller filesystem.

The network configuration, SSH identity, passwords, CMS keys, production storage and schedule policy are unchanged. Failed validation cannot rotate a good backup out. Receipts use private temporary files, flush/fsync and atomic replacement, retaining the original public metadata mode for existing readers. Neither archive integrity nor expanded input presence proves a bootable host restore or a consistent snapshot of the entire running system.

## Deployed acceptance and limits

Twenty isolated synthetic tests passed. Forge-01's actual native job then produced a 128,539-byte encrypted archive with 220 members, passed decryption/integrity/coverage checks, verified both selected service drop-in directories and retained five copies. Its normal timer stayed active. Forge-02's owned recovery hold stayed effective and its timer stayed inactive.

The refreshed deployed model reports Forge-01 coverage verified and Forge-02 expanded coverage unknown. Authenticated desktop/mobile-width checks opened and closed both evidence dialogs, retained the unknown reason, showed R69.4 and reported no JavaScript errors. The screenshot captures only the reviewed standard backup panel. The browser's explicit TLS exception is recorded separately from certificate trust.

Forge-02's controller validator is upgraded, but its offline exporter is not. Do not resume that backup timer until the host returns, its source/inputs are inspected, its matching exporter is upgraded and a real encrypted archive passes the new check. Its previous integrity receipt remains dated historical evidence. The existing restart hold is provided as historical installed unit structure, not authorization to remove it.

The controller is a guest on Forge-01. A configuration archive on that guest alone is not independent protection against loss of Forge-01. Separate replication/recovery-copy acceptance and the recipient recovery key are required. No bare-metal restore, whole-environment rebuild, new reboot or network failure test was performed here.

## Prerequisites and order

Observed platforms: Forge-01 and CTRL run Debian 13, Python 3.13.5, OpenSSL 3.5.7 and GNU tar 1.35. New helpers use the standard library. No new guest, package installation or OS upgrade is required. `/run` must have enough temporary space for both the compressed plaintext archive and encrypted output; plaintext staging remains on the source/controller's native protected runtime filesystem and is removed by the temporary-directory context.

Establish the native Proxmox host and controller first. Existing SSH source restrictions, the forced exporter command, pinned host key, root-only transport key and CMS recipient certificate/private key are external protected prerequisites. They are not in Git. The controller secret directory is `/opt/daemon/secrets/<HOST>-backup`; render each host template's `<FORGE01_ADDRESS>` / `<FORGE02_ADDRESS>` locally. Source encryption uses `/etc/daemon/<HOST>-config-backup/recipient.crt`. Do not copy keys into the publication tree or disable host-key checks.

Use the actual provided units and existing policy. Forge-01's daily calendar is 03:25 local with up to fifteen minutes jitter; Forge-02 is 03:45 and currently held; model collection keeps its existing thirty-second schedule. No cadence changed. The model-service template retains its read-only filesystem and network sandbox: all four `<MODEL_ALLOWED_NETWORK_N>` values must be rendered from reviewed local policy. Never remove `IPAddressDeny=any` to make a template start.

## Upgrade the recorded existing versions

Stop on a failed command. These are narrow one-time upgrades, not generic overwrite installers. Unexpected digests, existing new modules, active backup passes or changed patch locations require review.

```sh
set -e
python3 -B -m unittest discover -s . -p 'test_*.py'
```

On Forge-01:

```sh
python3 make_payload.py forge | sudo python3 install_component.py
```

Then on CTRL:

```sh
python3 make_payload.py ctrl | sudo python3 install_component.py
python3 make_payload.py model | sudo python3 install_model_coverage.py
sudo python3 install_node_dialog.py
sudo systemctl start daemon-phoenix-model.service
```

The installers preserve original workers in private `/var/backups/daemon/config-coverage-*` checkpoints, create only their declared helper files, and do not start backups or change timer states. The UI upgrade checkpoints only its two actual deployed web files and does not restart the API. Live deployment ran the tests successfully before mutation.

If Forge-01's normal schedule is active and its maintenance prerequisites permit collection, run its existing native job for acceptance:

```sh
systemctl is-active daemon-forge01-config-backup.timer
sudo systemctl start daemon-forge01-config-backup.service
systemctl show daemon-forge01-config-backup.service -p Result -p ExecMainStatus
```

Read only the relevant proof fields from `/opt/daemon/state/phoenix/forge01-backup-current.json`: `success`, `encrypted`, `decryption_verified`, `archive_integrity_verified`, `coverage_schema`, `network_includes_verified`, `shared_modules_verified`, `unit_dropin_directories_verified` and `system_restore_tested`. A successful old receipt without the v2 fields is not acceptance. Verify receipt time advances and five encrypted copies remain. Do not force-start held jobs.

In Phoenix open Environment controls → Traffic paths → Forge-01 encrypted configuration backup → Inspect. Verify the evidence dialog opens in place, names coverage, distinguishes restore acceptance, and closes without losing your tab. Repeat at mobile width. Inspect Forge-02 separately: it must retain unknown expanded coverage until actual new native proof exists.

## Prepared-base rebuild inputs

The three full worker templates, shared helper and exact native units reconstruct this backup component on an already provisioned host/controller with protected transport/encryption prerequisites. Install the appropriate helper under `/usr/local/lib/daemon/` and the rendered worker under `/usr/local/sbin/`, root mode 0750. Create private archive/secret directories with mode 0700; do not fabricate credentials or reuse another host's identity. Install reviewed unit files under `/etc/systemd/system/`, render sandbox placeholders, run `systemd-analyze verify`, then `systemctl daemon-reload`. Enable only the approved schedule after a native encrypted archive passes. Preserve the current Forge-02 hold until its recovery acceptance.

The guarded model/UI upgrades reconstruct these exact changes on the recorded compatible Phoenix base. MISSING from this component: a standalone clean Phoenix/model installer, its complete base dependency bundle and separate bare-metal restore acceptance. The existing collector imports `firewall_evidence`, `audit_delivery`, `policy_context`, `operations_intelligence` and the separately published migration adapter. The scope here is the exact compatible upgrade, not an assertion that the full application can yet be rebuilt independently from this directory. [Broader rebuild coverage](../../../docs/IMPLEMENTATION.md) remains authoritative.

## Stop conditions and rollback

Stop on unknown source revisions, unreviewed include directives, symlinked automation inputs, missing shared modules, invalid manifest/member paths, decryption or archive failure, insufficient temporary space, active backup mutation, unknown key ownership or a held schedule. A held Forge-02 job is not repaired by removing its condition.

Wait for any running backup pass. Restore its checkpointed workers first, then remove only the newly installed `config_archive_coverage.py` when no worker still imports it. Retain archives, recipient keys, historical receipts and the five-copy policy. Old-format backups remain distinct from new coverage; do not relabel them. Restore the model worker before removing `hypervisor_backup_view.py`. Refresh only the existing model collector. To roll back the UI, restore both checkpointed `environment.js` and `command.js` together, then verify the restored shared version and actual browser behavior. Do not restart hosts, reload network interfaces, restore an old cluster database, rewrite key stores or clear real security failures as part of this rollback.
