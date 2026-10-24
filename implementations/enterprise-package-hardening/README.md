# Guarded package cleanup and assessment freshness

> Subsequent October 24 work: [targeted library fixes and recurring runtime activation evidence](../enterprise-library-activation/README.md). This earlier cleanup/trust checkpoint retains its dated results.


Completed October 23, 2026, on the Enterprise controller and three production
media guests. This component removes an unused client and obsolete kernel
artifacts, repairs default internal certificate trust and makes the existing
passive assessor refresh its database before scanning. It adds no application
daemon, dependency stack, guest reboot or persistent kernel-retention policy.

## Changes and measured outcomes

| Change | Operator benefit | Accepted evidence |
| --- | --- | --- |
| Remove the controller's unused Telnet client | Eliminate an unnecessary plaintext client while preserving actual scanner controls | Zero executable consumers after two exact, fingerprint-bound passive metadata reviews; APT removed only `inetutils-telnet`; fresh management access and services preserved. Vendor control 33089 passed, inventory no longer contains the client, and CTRL's score changed from 56% to 57%. |
| Retire the oldest media kernel | Reduce unused vulnerable boot artifacts without sacrificing the running kernel or tested fallback | Four `211.65.1` packages removed on each of three guests. Running/default `211.67.1` and fallback `211.66.1` kernel/initramfs checksums unchanged; required services and crash-dump recovery remained active. No reboot. About 69 MiB reclaimed from each `/boot`; this is not total root-filesystem reclamation. |
| Register the existing lab root on CTRL | Standard HTTPS clients can validate internal services using the default trust store | Root fingerprint independently matched to the issuing CA. Exactly one expected authority added, every previous anchor preserved. Phoenix and six real media front doors returned HTTP 200 using native default trust and hostname validation. No password or application authentication change. |
| Order database refresh before assessment | Scheduled package assessments no longer depend on the six-hour cache refresh happening at the right moment | Reversible systemd `Wants`/`After` drop-in. Actual refresh completed before the assessment started; all eleven existing targets assessed successfully with a fresh database. The 24-hour database gate, pinned engine, service restrictions and daily timer remain unchanged. |

The initial Media Ops cleanup stopped **before any package mutation** because
`systemctl list-jobs` did not honor requested JSON output. The preflight now
uses validated plain output and has a regression test; unexpected formats still
stop execution. Cleanup proceeded only after confirming the unchanged package
state, protected boot files and all nine required services.

## What Phoenix now shows

The existing **Security → Coverage** view displays seven dated vendor scores,
the current media kernels and the new package-assessment results. Authenticated
rendering passed with zero JavaScript errors. No frontend source or release was
changed: this is new verified backend evidence in the existing R63 interface.
The tests distinguish browser rendering from separate native HTTPS trust checks.

The fresh assessment reports 72 high package matches per media guest, classified
against other installed kernels, and zero matches against the running kernel.
The retained fallback is an intentional recovery dependency, not a clean bill
of health. Earlier results had 216 matches per guest, but both kernel activation
and database versions changed between assessments. Do not attribute every delta
to this cleanup or interpret a package match as confirmed exploitable exposure.
Other Enterprise library findings remain visible for role-aware patch review.

## Source and reproduction

- `retire_obsolete_kernel.py`: exact removal-only DNF plan, running/default and
  fallback checks, boot checksums, required services, native RPM database lock,
  private checkpoint and post-transaction acceptance.
- `telnet_dependency_preflight.py` / `remove_unused_telnet.py`: consumer review,
  exact passive-file fingerprints, root-owned fresh receipt, exact APT plan,
  authentication/service preservation and package rollback metadata.
- `register_controller_root.py`: independently verified CA identity, CA validity,
  exact trust-anchor addition, default HTTPS acceptance and failure rollback.
- `order_assessment_database.py`: parent-unit fingerprint, reversible dependency
  drop-in, native unit verification and unchanged privilege/freshness boundaries.
- Three `test_*.py` files: eight tests covering destructive-plan boundaries,
  job formats, changed passive consumers and unexpected trust-anchor changes.
- `verification.json`, `assessment-comparison.json`, `phoenix-verification.json`
  and `manifest.json`: sanitized, dated receipts and source SHA-256 mapping.

See the [command-level deployment and recovery runbook](RUNBOOK.md). This
component is not a clean-room rebuild of the whole environment, a full playback
test, an active exploit scan or a malware-free assertion. Appliances, Range and
Sandbox were not patched or powered by this batch. Cerberus and RelayX retain
their manual maintenance policy.
