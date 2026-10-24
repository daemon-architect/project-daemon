# Deployment, acceptance and recovery

These are reviewed component inputs for the dated environment, not commands to
run blindly against a different inventory. Establish OS, target identity,
management access, application dependencies, recovery material and current
maintenance state first. Keep all operational checkpoints inside the network.

## Tests

Python 3.11 or newer is required for the kernel checksum helper; deployed media
guests use the distribution Python 3.12 and installed DNF Python API. Tests use
the standard library and do not execute package transactions:

```sh
python3 -m unittest discover -s . -p 'test*.py' -v
```

Expected: eight tests pass. Package lists, current/default kernels, unexpected
dependencies, job parsing, metadata content drift, executable inventory data
and unauthorized trust-anchor changes must stop rather than silently bypass a
guard.

## Controller client cleanup

Requires Debian/DPKG/APT, the existing management path and working SSH. This
rollout reviewed only two passive matches: the scanner's description metadata
and a non-executable captured package inventory. Their exact paths and hashes
are in `REVIEWED_PASSIVE`. Do not add a blanket exclusion for descriptions,
inventory files, Telnet strings or scanner directories. Review changed content
and its consumers before updating a fingerprint.

As root, from the component directory:

```sh
umask 077
mkdir -p /var/lib/daemon/security-hardening
preflight_file=$(mktemp /var/lib/daemon/security-hardening/client-preflight.XXXXXX)
python3 telnet_dependency_preflight.py > "$preflight_file"
python3 remove_unused_telnet.py --preflight-file "$preflight_file"
/usr/sbin/sshd -t
systemctl is-active ssh auditd wazuh-agent rsyslog
```

The preflight must be root-owned, inaccessible to other users, younger than
180 seconds and contain zero active consumers. The only removal may be
`inetutils-telnet`; installations/upgrades/dependency removals are not allowed.
The worker checks the plan again immediately, records the package version,
preserves authentication settings/active services and never purges or
autoremoves. Confirm a fresh management session and actual
`phoenix-api.service`, then check trusted HTTPS. An invented service name is
not availability evidence.

Refresh the controller's existing native Wazuh assessment/inventory after
validating its agent configuration. In this acceptance only the controller
agent was restarted; application and Wazuh manager services were not restarted.
Confirm fresh control 33089 is passed and indexed/collected inventory no longer
contains the removed client. The native score, not a locally redefined policy,
is the reported score.

Rollback, only if a real reviewed consumer requires the client: use the exact
version recorded in the private checkpoint with configured trusted APT
repositories. Exact-version rollback depends on repository availability; the
worker does not promise an offline package archive. Do not reinstall just to
undo a passing security check.

## Media kernel retirement

Requires Rocky Linux 10.2, mutable RPM state and the installed DNF Python API.
The reviewed oldest build is `6.12.0-211.65.1.el10_2`; the only eligible package
names are `kernel-core`, `kernel-modules`, `kernel-modules-core` and
`kernel-modules-extra`. The running/default kernel must be
`6.12.0-211.67.1.el10_2.x86_64` and the tested fallback
`6.12.0-211.66.1.el10_2.x86_64` must retain all four components, a real kernel
image, initramfs and module dependency file.

On one verified guest at a time, choose only its actual role:

```sh
python3 retire_obsolete_kernel.py --role plex
python3 retire_obsolete_kernel.py --role plex --apply
```

Use `--role media` or `--role download` on their respective verified guests.
The first command is a preflight. The second resolves the plan again using
installed packages only and takes DNF's native RPM database lock. Any extra
removal, installation, missing required service, concurrent package job,
unexpected running/default kernel or missing recovery artifact stops it.
No repository is queried or package downloaded for this removal. The worker
does not change `installonly_limit=3`, kernel headers/tools, rescue images,
network rules, mounts, passwords, library data or update timers.

Expected: exactly four oldest-version removals per guest; current/fallback
kernel and initramfs hashes unchanged; unchanged boot identity/default kernel;
required applications, SSH, audit, Wazuh, rsyslog and kdump active; loaded crash
kernel preserved. Downloader protection units must remain active. Read the
private checkpoint/result before moving to the next host. A package or
postcondition failure is a stop, not permission to retry broadly or reboot.

Recovery uses the retained previously tested fallback through the established
console/boot recovery path in a deliberate maintenance window. No rollback boot
was performed in this batch. The removed oldest build was not cached as RPMs;
reconstructing that exact retired build requires trusted repository availability
or the existing system recovery copy. There is no claim of automatic reversal
of an RPM removal. Preserve both retained boot choices and investigate a failed
postcondition before any additional operation.

## Default controller certificate trust

Obtain the root fingerprint through the established authenticated issuing-CA
management path, never from an unverified HTTPS response. On the CA, this
prints a public-certificate digest without exposing a private key:

```sh
openssl x509 -in /etc/step-ca/certs/root_ca.crt -outform DER | sha256sum
```

On CTRL, independently compare that digest with the existing logging root.
The following placeholder must be replaced with the full reviewed SHA-256:

```sh
python3 register_controller_root.py --verified-fingerprint '<INDEPENDENTLY_VERIFIED_SHA256>'
```

The worker requires the exact fingerprint, a valid CA certificate and no
existing destination override. It adds only
`/usr/local/share/ca-certificates/daemon-enterprise-root.crt`, regenerates the
native trust store and requires the anchor set to equal the previous set plus
that one authority. It verifies default-trust Phoenix HTTPS with hostname
checking enabled. No verification bypass, leaf-as-root substitution or internet
certificate download is accepted. Existing public authorities must remain.

On acceptance failure it removes only its new input and rebuilds trust,
restoring the checkpointed bundle if needed. For deliberate rollback, first
verify the destination still contains this managed certificate, remove only
that file and run `update-ca-certificates`. Expect standard internal HTTPS to
need its explicit CA again. Preserve unrelated trust inputs and retained public
anchors; no application/password change is part of this rollback.

## Assessment/database dependency

The existing `daemon-scanner-database.service` runs as `phoenix-scanner` with
its existing cache-only write paths, resource limits and native six-hour timer.
The passive assessor remains root because it uses existing authorized package
inventory access; its engine hash, offline scan arguments, 24-hour database
gate and daily timer are unchanged.

Inspect the parent unit and all overrides. This rollout used parent SHA-256
`0044f4dc77c1865fd01e319bb0feb687c98b3becf97d692d4a08a80b7cd526f3`.
Review drift; do not treat a newly observed hash as inherently trusted.

```sh
python3 order_assessment_database.py --parent-sha256 0044f4dc77c1865fd01e319bb0feb687c98b3becf97d692d4a08a80b7cd526f3
systemctl show daemon-enterprise-vulnerability-monitor.service -p Wants -p After
systemctl start --no-block daemon-enterprise-vulnerability-monitor.service
```

The added `database.conf` drop-in requests and orders database refresh before
assessment. `Wants`, rather than a hard requirement, lets the existing assessor
write an explicit unavailable result if the database is stale after a failed
refresh. A still-fresh valid cache can be used. A failed refresh never permits
a stale database or unreviewed scanner binary to pass. This is an offline
installed-package assessment, not an exploit scan or automatic patch command.

Verify database freshness, updater completion before assessor start, successful
assessment of all eleven intended targets and newly dated Phoenix data.
Updates can change finding counts independently of local remediation. Keep
vendor applicability, available repository fixes, running-kernel matches and
retained rollback artifacts distinct. Never delete the only working recovery
kernel or suppress findings just to obtain zero.

Rollback removes only this managed `database.conf` after reviewing its contents,
then runs `systemctl daemon-reload`. The original six-hour refresh and daily
assessment schedules remain; the old scheduling gap can recur. Retain the
parent-unit checkpoint and dated results. Do not erase scan history or cache
databases to make a result appear clean.
