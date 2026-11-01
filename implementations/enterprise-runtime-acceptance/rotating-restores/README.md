# Rotating isolated restore acceptance

[Original restore guide](../RESTORE-RUNBOOK.md) · [Functional checks](../../monitoring/functional-assurance/README.md) · [Phoenix source](../../phoenix-clean-install/README.md)

This worker restores an actual recent native backup, boots one owned temporary copy, checks restored applications through the guest agent or an explicitly accepted serial transport, gracefully stops it and removes only that exact copy. Production guests and backups remain intact. It refuses hardware mappings, executable hooks, stale backups, occupied VM IDs, insufficient memory/storage and active native hypervisor tasks.

The [31 October commissioning](verification-20261031.json) accepted LOG, CTRL/Phoenix, Wazuh and MON, with all owned copies removed. The daily eligibility timer is enabled and the superseded MON-only monthly timer is disabled. A daily 00:15 Eastern eligibility check supports weekly rotation without losing a week to one busy-host deferral. Each profile becomes overdue after 35 days. Current status also requires both native timers to be enabled/active with future deadlines and an expiry-guard heartbeat no older than three minutes. New tests are refused without that independent guard evidence. A failed test retry is limited to once per day.

## Isolation and ownership

- No hypervisor NICs; source addresses are provided only on guest loopback for service bind/startup guards. This does not provide production routing or upstream reachability.
- Automatic boot disabled, bounded CPU/RAM, one reserved owned test slot and a strict run marker.
- Every attached and unused writable disk must belong to the test VM on the designated local storage. Original CD-ROM references are removed before boot.
- Independent minute-by-minute expiry guard, 90-minute lease and refusal within three hours of the protected 04:00 maintenance window.
- Cleanup may cancel only the exact owned native restore task. It never force-stops a guest or bypasses ownership/lock checks.

CD-ROM ejection uses the post-restore configuration API: supplying a CD-ROM override together with `archive` is rejected by the native API before a restore starts.

The native Proxmox CLI waits for its worker. The verifier captures its output privately and discovers the real task ID instead of timing out a parent while a restore continues unattended.

## Install and commission

On the approved Forge host, edit the example with the actual backup store, local test store and source VM identities. The `source_vmid` placeholder must become an integer. Reserve the temporary VM ID and preserve the current schedule until commissioning passes.

```sh
install -d -m 0700 /var/lib/daemon/enterprise-restore-assurance
install -m 0755 enterprise_restore.py /usr/local/sbin/daemon-enterprise-restore-assurance
install -d -m 0755 /usr/local/lib/daemon
install -m 0644 serial_restore_probe.py local_service_probes.py controller_identity_recovery.py /usr/local/lib/daemon/
install -m 0600 configuration.example.json /etc/daemon/enterprise-restore-assurance.json
install -m 0644 daemon-enterprise-restore*.service daemon-enterprise-restore*.timer /etc/systemd/system/
systemd-analyze verify daemon-enterprise-restore.service daemon-enterprise-restore.timer daemon-enterprise-restore-guard.service daemon-enterprise-restore-guard.timer
systemctl daemon-reload
systemctl enable --now daemon-enterprise-restore-guard.timer
systemctl start daemon-enterprise-restore-guard.service
python3 -m unittest discover -s . -p 'test_*.py' -v
python3 /usr/local/sbin/daemon-enterprise-restore-assurance status
python3 /usr/local/sbin/daemon-enterprise-restore-assurance run log
```

Commission each configured profile explicitly. Require a new `verified` result, successful local checks and `temporary_vm_removed` before enabling `daemon-enterprise-restore.timer`. Only then disable the superseded MON-only timer. Do not infer success from a zero exit code: deferred admission is deliberately not a successful test.

On CTRL, after its pinned root SSH management path is provisioned:

The active recovery view is now reconstructed by the [restricted inventory provider](../../phoenix-clean-install/providers/inventory/RESTORE.md). Do not enable the retained standalone publisher timer on a new installation. Its source/unit/config templates are historical rollback inputs for the earlier five-minute deployment. Native Forge restore/expiry schedules are separate and remain installed as documented above.



The publisher refreshes Phoenix every five minutes and retains the actual test dates separately from the status-collection time. It exports no raw VM configuration, backup notes, task logs or credentials. Jobs & recovery opens per-profile scope and local checks. The independent monitoring registry watches its 15-minute freshness bound and current acceptance state.

## Tests and limits

CTRL checks the actual API and trusted TLS/session response; LOG checks Rsyslog configuration, service readiness and a new local marker; MON checks its monitoring processes and readiness endpoints; Wazuh checks manager components, indexer/dashboard processes and local API sockets. These tests do not establish historical NAS-log restoration, source-to-index network delivery, all external provider behavior or clean application installation.

The first LOG commissioning attempt proved boot, journal activity and new marker retrieval but failed Rsyslog readiness because the disconnected copy lacked its required IPv4 bind address. Its failed receipt and successful cleanup are retained. The harness now supplies that address on loopback; no production guard was removed. All four profiles have passed local application checks and owned-copy cleanup. Wazuh retains its original rejected predicate result alongside the separately dated corrected same-copy acceptance.

## Failure and rollback

Stop the sequence on any failed test, unaccepted native task result, mismatched disk identity, unavailable guest agent or incomplete cleanup. Preserve the bounded failure receipt. Do not manually destroy a VM based on its number alone. Do not force a shutdown to turn an incomplete test green.

To roll back scheduling, disable the new rotation timer while retaining its independent cleanup guard until no owned test remains. Restore the prior schedule from its checkpoint only if it is still intended and safe. Keep original backups and the historical acceptance evidence. Remove publisher/registry changes coherently and verify the actual deployed Phoenix result.

## Hardened guests and serial inspection

Wazuh permits guest-agent ping but intentionally disables guest execution. The first restored copy booted correctly, then the harness was refused at its first execution request and removed it safely. It did not fail its production services. That policy remains unchanged.

For this profile, `serial_restore_probe.py` checks the exact owned VM description/name and NIC-free/onboot-disabled state before using its serial terminal. It reads an existing root-only regular JSON credential file through the configured key path, keeps the password in memory and never puts it in arguments or a returned transcript. Generated probes use a root-only temporary file, disabled terminal echo and no shell history. No new credential store is copied into Git.

Source RPC capabilities are checked before copying: a policy mismatch defers the test without a long failed restore. Supply the protected reference locally before commissioning. Keep source password authentication unchanged. The guest needs its existing serial console; do not enable guest execution to bypass its hardening. The validated restore rate is configurable from 8 to 64 MiB/s; the retry uses 64 MiB/s, retaining idle I/O priority and all resource/admission/maintenance gates. Its actual serial/application acceptance and cleanup passed; the dated receipt describes the corrected required-daemon contract.

## Configured service contracts

A nonzero Wazuh status is not sufficient to reject its restored manager: the source returns 1 for disabled optional daemons. Acceptance requires the nine named core manager/API processes, all three service units and all three local sockets. A missing required process still fails. The first exit-code rejection remains dated evidence; its separately recorded same-copy inspection passed before graceful cleanup, and a revised acceptance preserves both results.

MON uses Grafana's actual configuration: bind address, port, HTTP/HTTPS, subpath, certificate DNS and trust root. Its HTTPS-only management listener must not be tested with a hardcoded loopback HTTP URL. The corrected source preflight passed with certificate verification. The first MON run had already loaded the old check; it was removed and retried with a fixed source copy. Do not apply a verifier update during a running test and then assume that process loaded it. Keep code updates between tests or explicitly record the fixed source used by that attempt.

[Current deployed panel evidence](SCREENSHOTS.md) · [Actual VM shutdown dependency](shutdown/README.md). The JSON receipt is dated commissioning evidence, not a substitute for current Phoenix/native status.


[Current controller identity recovery](IDENTITY-RECOVERY.md) adds exact native-run/backup correlation, corrected service-context key-pair checks, protected current-backup acceptance, publisher source, installation/rollback and real Phoenix desktop/mobile detail. The existing native rotation and expiry remain responsible for ownership, application checks and cleanup.


[Native controller identity integration](NATIVE-IDENTITY.md) adds the current-reference comparison and seven protected checks directly to every CTRL run. Other profiles, bandwidth, source/backup gates, rotation, independent expiry and graceful cleanup remain unchanged. Install the new helper with the worker and use the guarded upgrader for an established host. [Actual full native acceptance](native-identity-acceptance-20261101.json) passed local application/seven identity checks, owned-copy removal, automatic publication and deployed desktop/mobile details; the source guest remained running.


[Current view producer and migration](../../phoenix-clean-install/providers/inventory/RESTORE.md) retire the duplicate controller SSH publisher and keep the existing native tests/identity/cleanup unchanged. Earlier dated publisher receipts retain their original scope.
