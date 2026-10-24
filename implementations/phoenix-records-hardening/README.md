# Phoenix R65 task-record durability and edit conflict enforcement

Supersedes the persistence limitations recorded in [the historical source recovery](../phoenix-records-recovery/README.md). R65 is deployed; seventeen isolated checks and live authenticated HTTP/mobile checks passed on 2026-10-24. Live task content is excluded.

## Changes and dependencies

`reminders.py` now opens its temporary task file with O_NOFOLLOW, enforces mode 0640, flushes and fsyncs its contents before atomic replacement, then fsyncs the parent directory. Audit appends flush/fsync the journal and parent directory. Failed writes before replacement preserve the previous task file. A flush failure after replacement says that the file was replaced but durability is uncertain. An audit failure says the task was saved and tells the operator to refresh before retrying. This prevents falsely presenting every post-save error as an uncommitted task.

The HTTP handler requires a string `expected_updated_at` for update/complete/reopen; the existing module rejects mismatched values. Browser editing already supplied this value, so no UI workflow change was needed. Local automation calling the Python module directly retains its existing optional-version behavior. It remains responsible for locking/conflict semantics appropriate to its use.

Data schema, replace-style field updates, separate release metadata, task permissions and network authorization are unchanged. Durability depends on the operating system and storage honoring flush requests; it is not a guarantee against all hardware failures. A failure to append an audit record is explicitly reported but not automatically repaired. No transactional outbox or new background repair service is claimed.

## Installation and rollback

This is a checkpointed module/handler change on the Phoenix controller, not a clean-server installer. Before applying, verify the currently deployed reminder module matches the [prior manifest](../phoenix-records-recovery/manifest.json), inspect active consumers and preserve the existing module, server, release metadata and web release path. Do not copy operational task data to Git.

Install the new `reminders.py` over `/opt/daemon/phoenix/api/reminders.py` with existing ownership/mode. Apply the exact [handler excerpt](http-boundary.txt) while retaining upstream access checks. Compile both files before activation:

```sh
python3 -m py_compile /opt/daemon/phoenix/api/reminders.py /opt/daemon/phoenix/api/server.py
sudo systemctl restart phoenix-api.service
sudo systemctl is-active phoenix-api.service
```

The API restart expires memory-held browser sessions; sign in again. Console/terminal transports and Plex services are not restarted by this change. The actual deployment also checkpointed and promoted the web release metadata to R65. If API startup or authenticated acceptance fails, restore both Python files and previous release metadata/web symlink from the checkpoint and restart only the API. Do not roll task data backward merely to revert code.

## Acceptance and evidence

```sh
python3 -m unittest -v test_reminders.py
```

Seventeen unique tests cover normal persistence plus simulated file flush, directory flush and audit failures, symlink rejection, conflict preservation and prior schema behavior. Temporary directories are used exclusively. Live tests observed 401 for unauthenticated cleanup, 400 for missing and stale task revisions, unchanged task records after rejected writes, R65 metadata, a rendered work queue, zero JavaScript errors and no mobile horizontal overflow. See [live receipt](live-verification.json). Browser verification used a certificate-trust exception and does not validate client CA installation.

Full frontend/collector recovery and an isolated clean Phoenix build remain separate unfinished work. This change improves the existing deployment; it does not prove complete environment reproducibility.
