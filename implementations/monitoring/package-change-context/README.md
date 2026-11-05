# Explain package changes behind integrity findings

Current successor: [trust and reference recovery](../trust-and-reference/README.md) retains these checks and historical receipts, adds independently pinned native trust-policy comparison, and fixes the dependency-refresh/daily-verifier scheduling race. The canonical current collector includes that successor; the dated native hashes and acceptance below describe the earlier deployment.

**Current successor:** [R69.14 current-configuration source, commands and acceptance](../current-configuration/README.md). This page retains the dated E309 native worker and upgrade inputs; its shared collector follows the current pinned implementation. Use the successor guide for the complete current worker and configuration checks.

**Deployed 3 November 2026, Phoenix R69.13 / record E309.** Existing daily integrity checks now distinguish two supported explanations from unresolved findings:

- On Plex, Media Ops and Media Download, 175 retired CA paths per host correlate with the exact signed package transition. All 35 original PEM hashes match public certificate bytes from the old signed source; the 140 old hash-alias names correspond to those certificates. Total: 525 paths.
- On Media Ops, Prowlarr 2.7.0.5723 has 512 matching runtime files and 242 updater-only omissions. The exact release source moves the updater out before mirroring the remaining application. The ordered local update log records start, version transition, copy and success.

These are explanations beside the original finding. The complete archive still has missing files, AIDE differences remain visible, no trust roots were restored and no baseline was accepted. Neither an updater log nor matching reference bytes proves the exact historical actor, authorization or malware absence. Historical symlink targets were not recorded. Some retired certificates remain in the newer source for other purposes: package-path retirement is not blanket distrust.

![Actual Phoenix package-change evidence](screenshots/package-change-evidence-desktop.png)

Captured 3 November 2026 from deployed **Security → Coverage**, after expanding the retained Media Ops integrity finding. The image shows only fixed explanation text, counts and dates. It proves the deployed presentation; it is not a mockup, scan result or whole-system security certificate. Desktop 1440px and mobile 390px views passed without overflow or JavaScript errors. [Dated native/UI/reference receipts](verification-20261103.json).

## Implementation and decisions

| Source | Purpose |
|---|---|
| [provenance_context.py](provenance_context.py) | Read-only native evidence, exact pinned public reference, selected original baseline hashes, completed DNF transition, current package verification, bounded current publisher comparison and canonical ordered log parsing |
| [integrity_triage.py](integrity_triage.py) | Complete E309 triage worker: existing categories/findings plus context from this module |
| [ca-retirement-reference.json](ca-retirement-reference.json) | Only official public package identities, retired paths, certificate hashes and associated public subject hashes; no site configuration or trust installation |
| [build_ca_reference.py](build_ca_reference.py) | Regenerate that public reference from two exact signed/scanned RPMs, reading only bounded public data in temporary scratch |
| [fetch_ca_reference.py](fetch_ca_reference.py), [scan_ca_reference.py](scan_ca_reference.py) | Commissioning-only guarded official fetch and complete clean scans; no recurring download task |
| [context_forwarding.py](context_forwarding.py) | Strict whitelisted aggregate boundary; no raw paths, logs, configuration or arbitrary reason text crosses it |
| [patch_context.py](patch_context.py), [install_controller.py](install_controller.py) | Known-source R69.12→R69.13 collector/UI update, cache version and release history with rollback copies |
| [install_context.py](install_context.py) | Known-owner media upgrade, pinned reference, destination safety, exact successor identity and baseline preservation |
| [units](units/) | Exact existing sandbox/resource restrictions and daily persistent timer, unchanged by this deployment |
| [UPSTREAM.json](UPSTREAM.json) | Official source paths and verified Git blob/content identities used for the move-before-mirror explanation |
| [SOURCE-MANIFEST.json](SOURCE-MANIFEST.json) | Actual source hashes, native before/after identities and prerequisites |

There is no new agent or parallel scheduler. `daemon-integrity-triage.timer` owns recurrence, daily at 06:20 UTC plus up to five minutes of jitter, with `Persistent=true`. Its existing observer transports the result into Phoenix without a browser. AIDE and publisher reference auditing keep their own existing schedules. The acceptance measured all three native runs as `Result=success`, retained all original AIDE entries and baseline hashes, and verified enabled/active timers with future deadlines.

The worker retains its 50% CPU quota, 256 MiB memory ceiling, idle I/O priority, strict filesystem protection and private temporary directory. Only its existing integrity result directory is writable. No production application restart, network-policy change, package installation, trust-store write, baseline acceptance or media operation was needed.

## Inputs and trust boundaries

Media prerequisites: **Rocky Linux 10.2 x86_64 / Python 3.12**, existing RPM Python module, `rpm`, `rpmkeys`, `rpm2cpio`, OpenSSL, SQLite, systemd and original AIDE inputs. Commissioning scans additionally require existing ClamAV with definitions no older than 48 hours and a 3 GiB free-memory reserve. The [integrity-validation component](../integrity-validation/README.md) supplies its existing `integrity_validation.py`, original AIDE owner and baseline/report paths. This component does not manufacture historical evidence on a newly installed host.

The [publisher owner](../publisher-provenance/README.md) must match SHA-256 `a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82`. Its protected application accounts, local API/configuration, guard and retained release references must exist before publisher-layout context can pass. Local API secrets are read only in memory by that existing owner and never exported. The current release reference must be no older than 48 hours, carry completed scan evidence, and match the actual archive digest. The installed files are compared again, and running version/reference identity are checked before and after. Another release or reference/source change returns review, rather than applying this release's layout assumption automatically.

The CA reference is pinned by its exact SHA-256. Both original official RPM hashes and EVRs are fixed; distribution signatures and package identities were verified before payload use. Only the public p11-kit source is read from the bounded CPIO stream, without installing the RPM or running any of its scripts. Canonical public PEM bytes generate the comparison hashes. Retired paths come from the signed old/current file-list difference; the catalog is narrowed to the associated public subject hashes.

On each deployed host the original 35 selected AIDE SHA-512 values must be distinct and match that signed public data, all175 missing paths must equal the bounded reference, the exact latest old→new native transaction must have completed successfully, and current trust packages must verify against the installed RPM database. Installed-database verification is not an independent attestation against a compromised root/RPM database. No historical symlink-target proof is inferred from names.

Controller prerequisites: existing Debian13/Python3.13 Phoenix and automation observer, known R69.12 source for the upgrade, Node for syntax validation. The [fresh read-only Phoenix payload](../../phoenix-clean-install/README.md) is also updated to R69.13. That web installer alone cannot produce integrity data; reconstruct these native producers and their protected transport separately.

## Existing-owner deployment

Use a complete reviewed checkout and existing authenticated/pinned management access. Keep real keys, application API values and credential stores separate. On **each media guest**, from this component directory:

```sh
sudo python3 -B install_context.py
sudo python3 -B install_context.py --apply
sudo systemctl start daemon-integrity-triage.service
systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
systemctl show daemon-integrity-triage.timer -p ActiveState -p UnitFileState -p NextElapseUSecRealtime
```

The default installer checks and changes nothing. It accepts only the exact published original triage source or exact known installed successor. It refuses a busy native owner, unknown destination, unsafe file ownership/type or mismatched reference. The source/reference are installed atomically and the original worker plus baseline hashes are retained in a protected checkpoint under `/var/backups/daemon/provenance-context-*`. An already-installed check changes nothing.

Then, on the **controller**, from this same component directory:

```sh
sudo python3 -B install_controller.py
sudo python3 -B install_controller.py --apply
```

This accepts only the measured R69.12 files or all three exact R69.13 successors; mixed/unknown installations stop for review. It validates Python/JavaScript, preserves source ownership/modes and prior source, updates the collector/script/index, and queues only the existing read-only observer. Actual deployment used this same fixed source transformation and measured before/after hashes. The standalone helper is a rebuild input; it was not rerun merely to recreate that original deployment.

Open **Security → Coverage**, expand the media integrity finding and inspect **Package change evidence**. Native facts, dated publisher reference, unavailable/review states and original findings must all remain distinguishable. The update must not replace the original finding with a generic healthy badge. Records E309 contains the local scope and continuing work.

## Fresh component placement

First commission the prerequisites above, including original AIDE checking and `integrity_validation.py`. From this component on a new media target:

```sh
sudo install -d -m 0755 /usr/local/lib/daemon /usr/local/share/daemon
sudo install -m 0644 provenance_context.py /usr/local/lib/daemon/provenance_context.py
sudo install -m 0444 ca-retirement-reference.json /usr/local/share/daemon/ca-retirement-reference.json
sudo install -m 0700 integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo install -m 0644 units/daemon-integrity-triage.service /etc/systemd/system/
sudo install -m 0644 units/daemon-integrity-triage.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start daemon-integrity-triage.service
sudo systemctl enable --now daemon-integrity-triage.timer
```

A newly built host without this historical transition/baseline will correctly return review/unavailable for the historical explanation. Do not generate or accept a baseline to force the old result. Missing prerequisites, unknown package/source versions, failed package verification, altered runtime files, stale evidence, incomplete transactions or unreadable input are stop/review conditions. This is not isolated whole-host or whole-environment reconstruction acceptance.

To regenerate the public reference on the existing guarded **Media Ops** commissioning environment, with those prerequisites and adequate resources, run:

```sh
sudo python3 -B fetch_ca_reference.py /var/lib/daemon/ca-reference-review
sudo python3 -B scan_ca_reference.py /var/lib/daemon/ca-reference-review
sudo sh -c 'umask 077; python3 -B build_ca_reference.py /var/lib/daemon/ca-reference-review > /var/lib/daemon/ca-reference-review/derived.json'
sha256sum ca-retirement-reference.json
sudo sha256sum /var/lib/daemon/ca-reference-review/derived.json
```

The SHA-256 values must match exactly. No raw trust material is installed. Downloads use only the fixed official HTTPS repository and the existing protected application UID, without ambient proxies or root fallback; disabled privacy prerequisites must stop the fetch. The scanner requires a complete explicit `OK`, zero exit, enabled limit/encrypted alerts and unchanged protected bytes. Missing/stale/incomplete scan evidence stops reference derivation. If these historical RPMs disappear or differ, retain the published pinned public reference and investigate; do not substitute arbitrary mirrors or another release. Original accepted scans and source derivation were exercised natively; this assembled commissioning helper path has not been separately rerun as a fresh-host acceptance test.

## Tests, rollback and limits

From repository root:

```sh
python3 -B -m unittest discover -s implementations/monitoring/package-change-context -p 'test_*.py' -v
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
```

Thirty policy tests exercise wrong/missing/duplicate baseline hashes, unrelated paths, incomplete/different transactions, traversal, runtime differences, misleading or reordered logs, unsafe files, stale/future evidence, missing verification and arbitrary collector fields. The source-manifest test checks every included build input and actual pins. Hosted CI runs these alongside existing contracts. Native sandbox execution and actual desktop/mobile display are separately recorded; offline tests are not represented as isolated rebuilding.

For a media rollback, pause only `daemon-integrity-triage.timer`, check the exact current worker/module/reference hashes against the manifest and restore only the checkpoint's original worker atomically with its original owner/mode. Remove this owned module/reference only after verifying their hashes. Run the original native triage service, confirm the original finding remains, and restore the timer's prior enabled/active state. Never restore or regenerate an AIDE baseline. The old result will lack the explanation; that is an honest unavailable context.

For a controller rollback, compare the three current source hashes with `install_controller.py`/the checkpoint, then restore only `probe.before`, `script.before` and `index.before` from the corresponding `/var/backups/daemon/phoenix-package-context-*` checkpoint to their manifest paths with the preserved owner/modes. Queue `daemon-autonomy-observer.service`; the restored index supplies its earlier cache version. No application restart or VM restore is required. Do not roll back an unknown successor or restore unrelated configuration. A power loss between separate atomic file replacements can leave a mixed installation; the helper intentionally refuses to guess, so finish/revert using that protected checkpoint before reapplying.

Site unit/configuration provenance, older application asset removals, vendor work within existing authority, remaining reconstruction producers and sustained unattended/isolated-rebuild acceptance remain in progress. This component narrows two recurring review questions without concealing the rest.

The final reference-collection window also raised three custom segmentation alerts. The latest exactly matches the installed fifteen-minute boundary probe receipt, whose positive DNS control passed and all five expected-deny endpoints timed out. The two older alerts fit its cadence/destinations, without independently retained process identity. All three exact Zeek flows show SYN-only history, zero server packets/bytes and no payload; no successful administration was observed. No rule was suppressed or firewall exception added. This scoped review is separate from a network-wide malware certification.

## Collector source reconciliation

The final rebuild comparison found that the published collector copy omitted an existing native safeguard. The deployed collector was correct: dated AIDE differences stay visible even when current metadata/configuration checks pass, incomplete validation adds an evidence warning without hiding that finding, and merging avoids duplicate same-unit/same-kind findings. The current [full collector source](../publisher-provenance/source/automation_probe.py) now matches the accepted native SHA-256 exactly, recorded in the manifest. Five regression tests cover that policy and native/source identity. This is a Git reconstruction-input correction; production source, services and UI were not changed. Component tests now total 36, with 163 distinct tests across the existing publication checks. Previous isolated and sustained acceptance limits remain.
