# Rebuild and operation

This is a complete current producer/collector plus a guarded existing-owner overlay. It is not a bootable appliance or an accepted clean-environment reconstruction. Use a reviewed checkout of this component; protected credentials and public CA approval are supplied separately. No lab guest, edge update policy, password authentication or management-path change is part of this deployment.

## Dependency order

1. Build Rocky Linux10.2 media guests using the existing resource/network/storage inputs. Install supported packages through the approved OS repositories, including AIDE, ca-certificates, p11-kit, Python RPM bindings, systemd, ClamAV/freshclam and the original configuration-check prerequisites. Existing acceptance used Python3.12 and ClamAV1.4.6. No packages were installed by this change.
2. Commission the original [AIDE producer](../integrity-validation/README.md), original baseline/report, native [publisher worker](../publisher-provenance/README.md), [package-context](../package-change-context/README.md) and [configuration](../current-configuration/README.md) dependencies. Their `integrity_validation.py`, `provenance_context.py`, public retirement reference and `configuration_validation.py` are required by the complete worker here. The daily triage timer and its sandbox remain from current-configuration.
3. Supply independently approved public CA fingerprints, without private keys or credential values. Start from [public-trust-pins.example.json](public-trust-pins.example.json), replace its placeholder with the lowercase64hex SHA256 of DER public certificates, and place the result as a root-owned0600 file. Obtain approval from the active CA configuration/verified public chain, not an unreviewed local trust inventory. Example read-only public certificate fingerprint command:

   ```sh
   openssl x509 -in /path/to/approved-public-root.crt -outform DER | sha256sum
   sudo install -m 0600 approved-public-trust-pins.json /root/approved-public-trust-pins.json
   ```

4. On the existing controller, use its Debian13/Python3.13 environment, existing pinned observer transport, and PhoenixR69.16 for the guarded overlay. A fresh frontend uses the [normalized clean-install payload](../../phoenix-clean-install/README.md), currentlyR69.17; it still needs commissioned producers and transport authority.

## Install the trust producer

From this component on each of the three media guests:

```sh
sudo python3 -B install.py --role trust --pins /root/approved-public-trust-pins.json
sudo python3 -B install.py --role trust --pins /root/approved-public-trust-pins.json --apply
sudo systemctl start daemon-integrity-triage.service
systemctl show daemon-integrity-triage.service -p Result -p ExecMainStatus
systemctl show daemon-integrity-triage.timer -p ActiveState -p UnitFileState -p NextElapseUSecRealtime
```

Default mode checks without changing anything. The installer accepts the pinned pre-overlay triage worker or an exact fully installed component. Existing unknown destination files, unsafe ownership, a busy worker, unapproved public pins or an unexpected baseline dependency stop installation. The atomic file replacements have a protected ownership checkpoint. An interrupted multi-file operation must be finished or restored from that checkpoint, rather than forcing past an unknown-source refusal.

Fresh placement after the dependencies in step2 is also explicit:

```sh
sudo install -m 0644 trust_policy.py /usr/local/lib/daemon/trust_policy.py
sudo install -m 0600 /root/approved-public-trust-pins.json /etc/daemon/trust-policy-pins.json
sudo install -m 0700 integrity_triage.py /usr/local/sbin/daemon-integrity-triage
sudo systemctl start daemon-integrity-triage.service
```

The existing daily service runs at06:20UTC plus its original jitter. It retains `CPUQuota=50%`, `MemoryMax=256M`, low I/O priority, private temporary storage and strict system protection. The trust audit itself performs no network call. Read the current aggregate result locally without printing the detailed private file inventory:

```sh
sudo python3 - <<'PY'
import json,pathlib
v=json.loads(pathlib.Path('/var/lib/daemon/integrity/triage-current.json').read_text())
t=v['validation']['trust_policy']
print({k:t.get(k) for k in ['state','observed_at','derived_certificates','missing_paths_still_required','baseline_unchanged']})
PY
```

Expected: current_policy_verified, no currently required missing paths, unchanged baseline, native service Resultsuccess/exit0, enabled active future timer. A failure remains review; never overwrite the trust store or AIDE database to achieve acceptance.

## Add bounded reference recovery on Media Ops only

The existing `/usr/local/sbin/daemon-media-provenance` must match the exact reviewed [published worker](../publisher-provenance/source/media_provenance.py), SHA256 `a2b4920fc2376b2fee3f2c829c351e706ed4bf8a00ff0147cb4dd4058465fd82`. Its existing accounts, loopback APIs, protected egress, current application receipts, working-space and official-reference checks are prerequisites. A new installation without the existing valid3application snapshot must first run/accept the original publisher owner; an absent/unknown snapshot is not retried blindly.

```sh
sudo python3 -B install.py --role reference
sudo python3 -B install.py --role reference --apply
sudo systemctl start --no-block daemon-media-provenance.service
systemctl show daemon-media-provenance.service -p Result -p ExecMainStatus -p ExecCondition
systemctl show daemon-media-provenance.timer -p ActiveState -p UnitFileState -p TimersCalendar -p TimersMonotonic -p NextElapseUSecMonotonic
```

The three owned files are `/usr/local/libexec/daemon-provenance-ready` and the service/timer `40-dependency-recovery.conf` drop-ins. Existing unit dependencies, limits, daily calendar and full verifier are preserved. No additional timer/daemon is created. The condition writes root-readable `readiness-current.json` and a durable bounded attempt history inside `/var/lib/daemon/app-provenance`. It returns0to permit work,1for a supported skip/wait, and255for unsafe/malformed/unexpected failure. Never replace its fixed worker pin merely because a new unknown file exists; review/version the worker and dependent consumers together.

The existing timer checks readiness every15minutes with up to120seconds jitter. A recent success skips the expensive comparison; permitted dependency failures retry only after definitions/headroom/egress recover, within the documented budget. Both a budget exhausted state and a security-review state remain visible. Reference archives are compared/scanned but never installed or executed by this workflow.

## Controller/Phoenix

From this component on the existing controller:

```sh
sudo python3 -B install_controller.py
sudo python3 -B install_controller.py --apply
```

The transformation updates only the current complete probe, command.js and index.html. It validates Python/JavaScript, retains before-images and queues the existing read-only observer. No Phoenix/application restart is required. Unknown source versions stop; a verified currentR69.17installation is a no-change result. The same transformation updates the normalized Git frontend, preserving site substitutions outside the repository. Full native sources are not exported from production.

For a new controller using a current frontend rather than the overlay:

```sh
sudo install -m 0644 automation_probe.py /usr/local/lib/daemon/automation_probe.py
sudo systemctl start daemon-autonomy-observer.service
```

This alone does not create observer targets, SSH authority, scheduled producers or a complete Phoenix installation. Follow the linked clean-install/observer prerequisites. The collector is distributed through the established observer to targets; no separate media-side probe daemon is introduced.

Open **Security → Coverage → Automation findings → affected system**. Current trust and retry details must appear behind the retained finding. Trust expires after36hours and must match the same underlying AIDE report; readiness expires after1hour. Clock, state, types, finite bounds, policy flags and count consistency are validated before forwarding. No paths, fingerprints, identities, raw output or credentials are forwarded. Failed current trust creates review while keeping the original integrity finding.

## Acceptance and troubleshooting

From the repository root:

```sh
python3 -B -m unittest discover -s implementations/monitoring/trust-and-reference -p 'test_*.py' -v
python3 -B tests/verify_documentation.py
python3 -B tests/verify_system_documentation.py
python3 -B tests/verify_rebuild_manifests.py
```

Dated deployment evidence is in [verification.json](verification.json). Require all native producers successful, exact projected current values, retained original AIDE findings/baselines, timer persistence, unchanged app processes and real desktop/mobileR69.17views. The healthy-skip acceptance must not consume another retry or start the verifier. Repeated readiness checks are not repeated full scans.

If held, inspect the fixed readiness state/dated receipt and actual systemd result. Restore official definition updates or working capacity through their existing owners. Do not hide checksum failures, extend age limits for green, suppress malware findings, disable AIDE or turn an incomplete scan into success. Current policy consistency and earlier signed-package context answer different questions. Check both before attributing a historical removal. Native updater layout remains separately explained and its missing-file counts remain visible.

## Rollback

The component installer writes `/var/backups/daemon/trust-reference-<timestamp>/ownership.json`. Use the actual checkpoint emitted during deployment, with its matching role:

```sh
sudo python3 -B install.py --role trust --rollback /var/backups/daemon/trust-reference-<timestamp>
sudo python3 -B install.py --role trust --rollback /var/backups/daemon/trust-reference-<timestamp> --apply
```

Substitute `reference` for that role's checkpoint. Rollback stops only its timer, requires its worker idle, refuses changed successors, restores only recorded before-images or removes only owned paths proven originally absent, reloads systemd and restores the prior timer state. AIDE baselines and dated evidence are retained. Commissioning used equivalent guarded scoped deployment with separately named `trust-policy-*` and `reference-readiness-*` checkpoints; their manifest names/ownership records are the authority, and they must not be passed to an incompatible checkpoint parser.

For the controller, pause the observer timer only during restoration; require its owner idle. Compare the current3hashes with the checkpoint's installed hashes, verify each before-image hash, then restore only its3recorded paths atomically with recorded ownership/modes. Queue the restored observer and restore its previous timer state. Do not restore unrelated files or replace the sanitized payload with a raw production export. Recheck the actual deployed version and evidence. Full isolated environment restore remains an independent unfinished acceptance gate.
