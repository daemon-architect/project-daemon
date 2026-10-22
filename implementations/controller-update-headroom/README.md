# Controller update headroom recovery

> **Status reconciled 22 October 2026:** The cache repair and successful rollout are completed historical work. The controller now uses the [promoted 64 GiB LVM layout](../controller-lvm-replacement/CUTOVER.md), not the old 32 GiB layout described below. [Current delivery status](../../docs/CURRENT-STATUS.md).

The controller security updater correctly refused installation below its 4 GiB free-space minimum. The system disk is 32 GiB, with a swap partition after the root partition; online root expansion would require separate planning. Rather than remove forensic logs, inspect reproducible scanner caches and their consumers.

The legacy default Grype cache consumed 3,211,538,432 bytes. Current Seerr review tooling explicitly uses its own database under `/opt/daemon/security-review/seerr-v3/db`; that database was preserved. There was no active Grype process. Earlier review scripts using defaults can regenerate the vendor database on their next update; historical review findings were preserved.

## Exact guarded procedure

`cache_cleanup.py` is the actual controller-side implementation. Run on the controller with administrative authority only after reviewing current consumers. It checks expected legacy files and size, verifies the separate current database exists, checks no Grype process is running, and records legacy import metadata before removal. It refuses unexpected contents. It does not remove any logs, scan results, backups or rollback releases. It is a one-time repair, not an indiscriminate scheduled cache purge. The receipt records about 3.2 GB reclaimed and about 6.7 GB free afterward.

If an older review needs its vendor database, its existing Grype `db update` step can download a fresh database. Cache deletion cannot reconstruct an identical historical vendor database; preserved scan findings remain the historical evidence. Stop rather than delete if a scan is running, consumer paths differ, or database checks fail.

Retry the existing `daemon-enterprise-update-cycle.service` only after recovery and headroom gates pass. Its sequential MON canary, per-host service checks, signed Debian-Security source selection and no-reboot safeguards remain unchanged. Cerberus and RelayX firmware remain manual.

## Completed acceptance

All five core hosts completed the guarded rollout with healthy service checks. MON, LOG and Issuing CA each received one security package in the initial attempt; the retry found none remaining on those three. CTRL and Forge each installed two security packages on the successful retry. No automatic reboot occurred and no reboot requirement was reported. The attached final receipt covers the successful retry. The recovery/update task is completed in Phoenix. This does not certify all packages or appliances as vulnerability-free.
