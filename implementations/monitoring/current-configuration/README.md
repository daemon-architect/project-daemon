# Current configuration checks

Current successor: [trust and reference recovery](../trust-and-reference/README.md) retains these checks and historical receipts, adds independently pinned native trust-policy comparison, and fixes the dependency-refresh/daily-verifier scheduling race. The canonical current collector includes that successor; the dated native hashes and acceptance below describe the earlier deployment.

**Deployed 3 November 2026, Phoenix R69.14 / Records E310.** Existing daily integrity jobs now validate current configuration independently of whether AIDE reported a historical difference. The final native runs passed on Plex, Media Ops and Media Download:

| Check | Measured result |
|---|---|
| Present local systemd definitions | 104 units across 137 local fragments: 26 Plex, 43 Media Ops, 35 Media Download |
| Manager state | All selected definitions loaded; no pending daemon reload |
| Antivirus updating | Three enabled, active native update daemons; official configured mirror, 12 configured checks/day and definitions within 48 hours |
| Account database metadata | 18 protected root-owned files; no extended access ACL; credential values unread |
| Boot metadata | Native environment readable and saved BLS entry present on all three guests; native success flags displayed separately |
| Existing integrity evidence | Original baseline hashes/entries and earlier signed-package/updater explanations retained |

![Actual expandable current-configuration details](screenshots/current-configuration-desktop.png)

Captured from deployed **Security → Coverage**, opening the current configuration details behind the Media Ops integrity finding. This image contains only fixed labels, counts, timestamps and states. Desktop 1440 px and mobile 390 px views were checked with all details expanded: no page overflow or JavaScript errors. [Exact dated aggregate acceptance](verification-20261103.json).

## What runs and why

[configuration_validation.py](configuration_validation.py) runs inside the existing `daemon-integrity-triage.service`, after its existing basic checks and package provenance. There is no new agent, scheduler, port or network fetch. The original daily persistent [service/timer fragments](units/) remain unchanged, including CPU/memory/I/O limits, strict filesystem protection and private temporary directory.

The unit inventory discovers present regular local `.service`, `.timer` and their drop-in `.conf` files directly below `/etc/systemd/system`, supplementing the current AIDE report. Historical removed files are ignored as runtime candidates. It checks root ownership/non-writability, stable protected file reads, actual manager load/reload state and native `systemd-analyze verify --man=no` results. It never starts the services being verified. Content hashes are compared before/after parsing; unsafe, changed, unreadable or invalid input returns review. This covers selected local regular definitions, not every vendor unit, activation symlink, socket or the intent of an arbitrary root-authored command.

An initial report-only diagnostic treated an already removed nginx entry on the downloader as an installed missing service. Current discovery resolves that distinction without reinstalling or reactivating the obsolete server. Discovery also works with a fresh/no-difference report; it does not depend on keeping old differences forever. The final scope expanded from the initial 90 changed definitions to 104 present definitions.

Antivirus checks validate the existing minimal `/etc/freshclam.conf` profile: the official mirror and a bounded configured `Checks` value. They require the native update service to be loaded, enabled and active, and parse the installed scanner's definition timestamp. Age at the check must be between 0 and48 hours. The table labels age **at check**, rather than presenting a dated sample as a current scan. This is configuration/status evidence; no whole-system antivirus scan was run. A legitimate new option, custom mirror or changed profile requires review instead of automatic normalization.

Account checks inspect metadata only for `passwd`, `group`, `shadow`, `gshadow` and optional subordinate-ID files. They require regular single-link root-owned files, protected ownership/modes, no group/world writes, no group/other access to secret databases, and no extended access ACL. No credential values are opened. Existing `pwck`/`grpck` structure checks remain separate.

Boot checks use native read-only `grub2-editenv list`, bounded variable parsing and protected saved BLS entry metadata. The success flag is shown as metadata; zero is not treated as failed application availability. The indeterminate value is not reinterpreted as a health score. No GRUB flag, kernel selection, loader entry or boot configuration is written. Red Hat documents [user-session boot-success updates as a source of AIDE grubenv differences](https://access.redhat.com/solutions/7099376); this component does not mask that mechanism or approve historical changes.

## Trust boundaries and files

| Source | Role |
|---|---|
| [configuration_validation.py](configuration_validation.py) | Fixed read-only native checks and bounded review states |
| [configuration_forwarding.py](configuration_forwarding.py) | Strict aggregate projection; no filenames, raw diagnostics, account identities or credentials |
| [integrity_triage.py](integrity_triage.py) | Complete current native worker with existing provenance plus configuration results |
| [patch_configuration.py](patch_configuration.py) | Exact R69.13→R69.14 collector/UI transformation and current-review finding policy |
| [install_configuration.py](install_configuration.py) | Known native source/module installation, protected checkpoint, baseline preservation and no-change check |
| [install_controller.py](install_controller.py) | Known three-file controller update, syntax checks and rollback copies |
| [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json) | Actual worker/module/controller pins and prerequisites |
| [Current complete collector](../publisher-provenance/source/automation_probe.py) | Exact accepted production collector; preserves dated findings/deduplication and flags current configuration failure |

Projection accepts finite nonfuture observations no older than 36 hours, exact types/bounds, approved state names and explicit unchanged-baseline/unapproved-history flags. Missing or malformed proof stays unavailable/review. A current configuration failure produces a security review even if basic native checks pass or no original AIDE difference exists. Successful conformance does not hide dated findings or authorize accepting an AIDE baseline.

## Rebuild inputs and order

Media acceptance: **Rocky Linux 10.2 x86_64, Python 3.12**, systemd/systemd-analyze, native ClamAV/freshclam daemon, GRUB/BLS tools and protected account databases. Use Python 3.11+ for the existing provenance dependencies. The media host must already have:

1. The [integrity-validation producer](../integrity-validation/README.md), valid native AIDE report and original baseline, with `/usr/local/lib/daemon/integrity_validation.py`.
2. The [publisher owner](../publisher-provenance/README.md) and [signed-package context](../package-change-context/README.md), including `provenance_context.py`, public reference and separately protected application/transport inputs. No secrets are supplied by this package.
3. Its approved local units, native antivirus owner, current boot entry and existing protected management transport.

Controller acceptance: Debian 13/Python 3.13, current Phoenix R69.13 and its existing observer. Node is used for installer syntax validation on that controller; no new runtime was installed on the Git workstation. The [fresh read-only Phoenix payload](../../phoenix-clean-install/README.md) now includes the R69.14 interface. Its collector and native producers still need their own configuration/authority; installing the web page alone does not produce healthy observations.

## Existing-owner deployment

Copy a complete reviewed component through established pinned management access. On each media guest, from this directory:

```sh
sudo python3 -B install_configuration.py
sudo python3 -B install_configuration.py --apply
sudo systemctl start daemon-integrity-triage.service
systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
systemctl show daemon-integrity-triage.timer -p ActiveState -p UnitFileState -p NextElapseUSecRealtime
```

Default installation checks and changes nothing. The installer accepts only the pinned original worker, the known current worker with matching module, or the explicitly pinned commissioning predecessor module. Unknown versions, unsafe ownership/type, busy native owner and unexpected destinations stop the operation. It checkpoints previous worker/module when present, installs atomically, preserves modes and verifies the original baseline hashes. The known-module upgrade does not change the already accepted worker bytes. Both native stages were executed without application restarts; final sandboxed runs passed with all 104 definitions.

On the controller from the same directory:

```sh
sudo python3 -B install_controller.py
sudo python3 -B install_controller.py --apply
```

The helper checks exact before/after identities and refuses mixed/unknown source. It validates Python/JavaScript, preserves prior source/ownership, updates only collector/script/index, and queues the existing read-only observer. Actual commissioning used that same guarded transformation and recorded exact native hashes. Unknown future successors must not be overwritten.

## Fresh component placement

After commissioning the dependencies above, from this component on the media target:

```sh
sudo install -d -m 0755 /usr/local/lib/daemon
sudo install -m 0644 configuration_validation.py /usr/local/lib/daemon/configuration_validation.py
sudo install -m 0700 integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo install -m 0644 units/daemon-integrity-triage.service /etc/systemd/system/
sudo install -m 0644 units/daemon-integrity-triage.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start daemon-integrity-triage.service
sudo systemctl enable --now daemon-integrity-triage.timer
```

The complete worker still imports the earlier two integrity/provenance modules. Do not omit them. Current unit discovery is independent of historical differences, but valid native report/schema and approved local configuration remain prerequisites. Historical package-retirement proof on a newly built host may correctly be unavailable; do not manufacture it or accept a baseline to reproduce this lab's old findings. This component provides reconstruction inputs, not accepted isolated whole-host rebuilding.

## Acceptance, failure and rollback

```sh
python3 -B -m unittest discover -s implementations/monitoring/current-configuration -p 'test_*.py' -v
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
```

Twenty-five policy tests reject stale/future proof, boolean counts, unsafe units/files/ACLs and arbitrary failure reasons, path traversal, wrong antivirus options and missing boot entries; they cover fresh unit discovery and zero-marker interpretation. Three finding-policy tests preserve originals and make current failures visible. The source-manifest test checks actual source and consumer pins. Existing regression consumers are updated with the current collector hash, preserving dated E309 acceptance separately.

Expected dated acceptance: all four current check groups pass on all three media guests; definitions 26/43/35, 18 account files, 12 configured antivirus checks/day; original baselines/findings retained, actual native service result success, persistent future deadlines, current desktop/mobile evidence. Unknown source/profile, daemon drift, pending manager reload, unsafe metadata, stale definitions or missing boot data must remain review. The worker does not install packages, loosen policy, change authentication or rewrite unknown configuration as an automatic repair.

Checkpoints are under `/var/backups/daemon/configuration-validation-*` and `/var/backups/daemon/phoenix-package-context-*`. Pause only the relevant triage timer and require the owner to be idle before rollback. Verify current source matches the checkpoint's expected successor. Restore `worker.before` atomically with its recorded owner/mode; if `module.before` exists, restore it too. Remove the added module only when the checkpoint proves it did not exist before and the restored worker does not import it. Never restore/reset an AIDE baseline. Run the restored native owner and restore the timer's prior state.

For controller rollback, compare all three source hashes, then restore only the owned collector/script/index before-images from the matching manifest and queue the read-only observer. The restored index controls its earlier asset version. No VM/application restart is required. A power loss between file replacements can leave mixed versions; the installer refuses to guess, so finish/revert from the protected checkpoint before retrying. Whole-environment producers, isolated rebuilding, historical authorization and sustained autonomy acceptance remain in progress.
