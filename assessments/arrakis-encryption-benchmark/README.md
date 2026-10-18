# Arrakis native ZFS encryption comparison

Requested 18 October 2026 to measure performance before deciding on encryption migration. This is a bounded test on the existing storage pool, not a production conversion or an isolated laboratory benchmark.

## Method

Two disposable datasets on the same healthy pool: encryption off versus AES-256-GCM. Identical 128 KiB records, LZ4 compression, standard sync semantics, metadata-only primary caching, no secondary caching, and 4 GiB quotas. Dataset execution, setuid and devices are disabled. No shares were created. A randomly generated raw encryption key stays root-readable on Arrakis and is removed after cleanup; it is never exported.

Fio performs three alternating passes per dataset. Each pass writes then reads 2 GiB using 1 MiB operations, one synchronous worker, direct I/O requested, incompressible/refilled buffers and final fsync. Reported wall throughput includes process startup and final flush. Fio's own bandwidth and userspace/system CPU counters are also retained. Those CPU counters are for the fio process, not total ZFS worker consumption.

The worker requires a healthy pool, over 100 GiB available space, no active pool maintenance and host one-minute load under 16 at each job boundary. Each fio process has a 120-second timeout. The wrapper service has a thirty-minute maximum. A high load stops subsequent jobs; it does not continuously abort an already-running job. Only explicitly created benchmark datasets are destroyed in cleanup. Existing shares, files, caches and services are untouched; no global ARC flush is used.

## Measured result

Three passes per configuration completed. Median write throughput was 69.63 MiB/s unencrypted versus 57.13 MiB/s encrypted (18.0% lower). Median read throughput was 432.20 versus 399.57 MiB/s (7.5% lower). Write ranges were 63.33–76.76 versus 42.33–67.24 MiB/s; read ranges were 386.46–497.45 versus 396.46–440.56 MiB/s. The broad overlap and live-pool variation prevent assigning the entire difference solely to encryption.

Both disposable datasets were destroyed, the temporary key was removed and no benchmark datasets remained. The storage pool remained healthy. This test changed no production dataset encryption and restarted no production service.

## Interpretation limits

A small single-worker sequential test cannot establish maximum pool throughput, sustained whole-pool performance, VM latency, network throughput or Plex playback capacity. Data caching is disabled on the test datasets, but drive/controller caching and concurrent production I/O remain possible influences. Direct-I/O behavior is determined by the installed OpenZFS implementation; requesting it is not proof that every operation bypassed all cache layers. These short passes are directional evidence, not a guaranteed percentage for all workloads.

See `hardware.json` for current hardware and TrueNAS/OpenZFS versions, `result.json` for raw sanitized trial measurements and cleanup, and `summary.json` for medians and ranges. Do not infer an encryption migration has been authorized or performed from this test.

## Operations

`worker.py` is an operational benchmark, not a periodic maintenance job. It runs only after explicit authorization. The recorded deployment used a transient systemd unit named `daemon-encryption-benchmark`; no recurring timer was installed. Its working directory is `/var/tmp/daemon-encryption-benchmark`. Review prerequisites and resource limits before any subsequent use. If interrupted outside normal exception handling, inspect only the specifically named benchmark datasets and temporary key before cleaning them up; do not destroy datasets by an unrestricted wildcard.

## Sanitization

Only this runbook, benchmark source, hardware description, numerical results and derived summary are published. No real WAN/VPN addresses, credentials, encryption key material, share contents or production data are included.
