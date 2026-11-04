# Activate already installed vendor updates

This is a one-time maintenance runbook and read-only evidence toolkit. It does not add an automatic switch updater, change credentials or reboot anything on a schedule. November 4 explicitly authorized the staged RelayX RouterOS activation and Argus installed-kernel activation. See [the actual aggregate result](verification.json); older held and early-startup failures remain dated evidence rather than being rewritten.

## Scope, prerequisites and dependencies

RelayX is the core MikroTik CRS354. The approved staged package was 7.25.1; the prior installed release was 7.24.2. Restarting it briefly interrupts switching, including management, storage and capture paths. Argus is the Enterprise Security Onion VM on Forge-01; its authorized restart activates the selected installed kernel after the native application update. Restart them sequentially: accept switch forwarding and management return before restarting the sensor. Preserve the existing management VPN and all other power choices.

Required: existing authorized SSH identities and independently established host-key trust; OpenSSH and Python 3 on the operator host; RouterOS native JSON serialization and read/reboot authority; the protected native configuration checkpoint; Argus root access, `grubby`, `needs-restarting`, `systemctl`, `findmnt`, `so-status` and `so-elasticsearch-query`. The Argus native transaction must already have completed, with no resume marker, and its protected vendor completion timestamp must be after the actual recorded start. Use [the existing native transaction verifier](../security-onion-vendor-update/README.md) for that separate gate. Do not restart during an in-progress vendor transaction.

Keys, before-boot UUID, management addresses, raw switch snapshots/exports, recovery archives and original logs stay in root/operator-private storage. Supply site-specific values locally; none are supplied by this repository. A hidden-secrets RouterOS export still contains sensitive site information and must not be published. These tools verify an existing installation; they do not provision a new switch or an independent complete sensor restore.

## 1. Capture switch intent before maintenance

On the operator host, set existing local values and create a new protected evidence directory:

```bash
umask 077
mkdir -m 700 ./activation-evidence
python3 implementations/maintenance/vendor-activation/capture_switch.py \
  --host "$RELAYX_SSH_TARGET" --identity "$OPERATIONS_IDENTITY" \
  --known-hosts "$OPERATIONS_KNOWN_HOSTS" \
  --output ./activation-evidence/relayx-before.json
```

The collector is derived from the actual native JSON reads used for this maintenance. It uses explicit identity and host trust, no global SSH configuration and no mutation. It refuses unsafe local trust files and overwrite of an existing snapshot. It exports resource/updater/RouterBOARD state, bridges, ports, VLANs, bonds, interfaces and logging. Save a native configuration export privately as well, through the same strict SSH path. The existing recovery export and staged updater were verified before the actual reboot; an update package need not appear as a user-visible file.

Native read-only terminal commands:

```text
/system resource print
/system package update print
/system routerboard print
/interface bridge print detail
/interface bridge port print detail
/interface bridge vlan print detail
/interface bonding print detail
/interface print detail
/system logging print detail
```

Stop if the target or staged release differs, boot/storage requirements are missing, another upgrade is active, the management path is not understood, or baseline evidence is incomplete. Do not substitute `install`, `download`, `check-for-updates` or a permission change for the approved activation. This account's `check-for-updates` was denied; the user separately authorized restarting to apply the package already downloaded.

## 2. Approved RelayX activation and trust handling

Only after the explicit approval and preflight above, the command used was:

```text
/system reboot
```

Confirm its native prompt once. A closed connection is not proof of failure or permission to repeat the reboot. Probe from the established operator path and check the receipt/native uptime before considering another action. The actual restart activated RouterOS 7.25.1; RouterBOOT remained at 7.24.2 with 7.25.1 offered. No `/system routerboard upgrade` or second switch reboot was performed. RouterBOOT is a separate deliberate maintenance decision.

The upgrade rotated this switch's weak RSA host key. The old public key used exponent 3; the candidate used exponent 65537. [MikroTik documents automatic regeneration of weak-exponent keys](https://manual.mikrotik.com/docs/management-tools/ssh/). The candidate was initially untrusted. Its exact fingerprint matched the independently received native rekey event at the log receiver after the controlled upgrade. That receiver uses server-authenticated TLS, not mutual client authentication; the log is corroborating evidence, not independent cryptographic proof of client identity. In an ambiguous situation, stop and obtain independent console/management fingerprint evidence.

Only the one matching obsolete RSA entry was atomically replaced after corroboration, with private rollback and original ownership/mode/other entries retained. Strict checking was never disabled. The controller root trust file had no matching entry and was unchanged. Do not apply a blanket `ssh-keygen -R`, blind `accept-new`, delete the whole file or alter any Mac's trust. Do not reuse the old pin as a rollback while the new server key remains active.

Collect a new post-return snapshot using the same command with `--output ./activation-evidence/relayx-after.json`, then run:

```bash
python3 implementations/maintenance/vendor-activation/compare_switch.py \
  --before ./activation-evidence/relayx-before.json \
  --after ./activation-evidence/relayx-after.json --expected-version 7.25.1
```

Expected: exit 0, exact intended resource/updater version, all configured-intent comparisons true and no previously running physical link missing. Missing/empty required baselines, changed VLAN/port/bond/logging fields, changed version or lost carrier fail. The comparator does not equate carrier with throughput, an end-to-end client test, clean certificate trust or log delivery. Check those affected consumers separately. Do not blindly restore an old full switch export over newer settings. If a real forwarding regression appears, stop dependent changes and use the protected native checkpoint through a verified recovery path; firmware downgrade and coordinated bond restoration require their own reviewed recovery plan.

## 3. Argus boot prerequisite and activation

On Argus, privately capture the current boot identifier before restarting:

```bash
umask 077
install -d -m 700 /var/lib/daemon/vendor-maintenance
cat /proc/sys/kernel/random/boot_id > /var/lib/daemon/vendor-maintenance/before-boot-id
uname -r
grubby --default-kernel
needs-restarting -r
findmnt -T / -n -o TARGET,FSTYPE,OPTIONS
findmnt -T /nsm -n -o TARGET,FSTYPE,OPTIONS
systemctl --failed --plain --no-legend
so-status
```

Check that the exact selected image and matching initramfs exist, root/NSM are read-write and no unhandled manual unlock is required. Confirm VM identity and protected configuration checkpoint. Do not print or export crypttab contents or archive material. The actual running kernel was `6.12.0-207.111.5.6.el9uek.x86_64`; the installed/default target was `6.12.0-208.112.5.el9uek.x86_64`; native reboot advice was 1. A root-private receipt recorded the old boot ID and selected kernel before the approved command:

```bash
systemctl reboot --no-block
```

Only Argus was restarted; Forge and other guests were not restarted by this action. Check native receipt/boot change before any retry. A temporary closed transport must not cause a duplicate reboot.

## 4. Readiness after Argus returns

Place this reviewed reader temporarily in a protected directory on Argus and use the retained before-boot file:

```bash
python3 /root/activation-read/verify_argus_boot.py \
  --before-boot-id-file /var/lib/daemon/vendor-maintenance/before-boot-id \
  --expected-kernel 6.12.0-208.112.5.el9uek.x86_64 --expected-so 3.4.0
```

The actual equivalent run used a temporary root-private directory, supplied the retained boot identifier in memory, and removed its temporary files. Exit 0 requires a changed boot ID, exact target kernel/SO release, no resume marker, zero reboot advice, native readiness, no failed units, read-write mounts, green indexing/zero unassigned shards and a complete non-partial query with postboot Zeek and Suricata records. The output has aggregates only. The query starts at the native boot timestamp; it does not establish every-source delivery or ingestion latency. Separately check naturally refreshed Fleet registrations, source-delivery and functional/workflow sources and the switch's actual logging consumers.

The early postboot read was correctly rejected: native readiness was false, 482 shards were unassigned and the detector's native query failed. The next sample showed 81 unassigned/411 active and four active recoveries. Native convergence reached green and the existing detector schedule recovered without intervention. No index, container, volume or data was deleted; no failed unit was cleared to manufacture a pass. Preserve these transitions. If recovery stops progressing or storage/kernel errors appear, stop and diagnose native status, recovery and logs privately. Do not run a second upgrade/reboot or force a full Salt convergence to hide the cause.

Kernel fallback is a separate approved boot selection with a verified recovery path; a retained old image/config archive does not prove a successful VM/data restore. This run performed no rollback and makes no independent restore claim.

## 5. Phoenix, Git and recurring checks

Reconcile the current maintenance record, three parent tasks, six-gate ledger and Git panel. Keep earlier approval-held/startup failures as dated history. The application/vendor transaction and activation snapshots can pass while wider security, complete reconstruction/restore and sustained-autonomy gates remain in progress. Observe the existing seven-day policy naturally; outages may reset continuity. Never seed, shorten or manually clear its counter or original security findings.

Read-only browser checks must use deployed data, record actual views/widths and avoid triggering operational controls. This package is not a new UI release or a scheduled update agent. Preserve appliance manual-update policy and affected trust/access paths. See [the current six-gate ledger](../../../docs/runbooks/autonomy-phase-results-20261104.md).

```bash
python3 -B -m unittest discover \
  -s implementations/maintenance/vendor-activation -p 'test_*.py'
```

The failure tests exercise missing baseline/carrier/configuration, target disagreement and all boot/index gates. The [manifest](SOURCE-MANIFEST.json) pins the reviewed implementation. Native acceptance and browser evidence are dated; source tests alone do not prove full lab autonomy.
