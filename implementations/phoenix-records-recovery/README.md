# Phoenix task-board persistence — deployed source recovery

This is the actual `/opt/daemon/phoenix/api/reminders.py` collected from the controller on 2026-10-24 and matched byte-for-byte against the earlier protected recovery. It stores operator tasks independently of infrastructure execution: adding or completing a task does not run a VM or service operation. No live task contents are included.

## Data and consumers

`read()` loads `items.json` from `/opt/daemon/state/phoenix/reminders` and attaches separate `release.json` metadata. Missing items produce an empty list; missing or malformed release metadata produces a null release. Corrupt task JSON raises an error rather than silently replacing records.

`submit()` accepts `add`, `update`, `complete` and `reopen`. Fields are bounded: title 180, notes 4000, due date 40 characters. Status is one of open, next, in_progress, deferred, completed or cancelled; priority is high, normal or low. Dates require a timezone and normalize to UTC. IDs are UUID hex strings and timestamps are UTC.

A local file lock serializes writes. `items.tmp` is set to mode 0640 and atomically replaces `items.json`. Release metadata is never copied into the task store. The append-only audit records action, ID, time, status and priority, not task titles or notes. The HTTP handler and frontend remain separate dependencies; this module itself does not authenticate a caller.

## Important observed semantics

- `update` replaces the editable field set. Omitted notes/date become empty, priority becomes normal and status becomes open. A client must submit the full intended record, not a partial patch.
- `expected_updated_at` prevents stale writes only when supplied. It is optional; this module does not guarantee every caller uses conflict protection.
- Atomic rename protects readers from partial JSON, but the code does not fsync data/directories. Power-loss durability is not established by these tests.
- Audit append occurs after the state replacement. An audit I/O error can therefore report failure after the task state changed. Inspect persisted state before retrying an add.
- Audit retention is not implemented in this module. Directory ownership, ACLs, backup/restore, upstream access policy and log rotation must be supplied by deployment.

These are documented implementation limits, not newly deployed fixes. No task data or production configuration changed during source recovery.

## Rebuild and acceptance

Prerequisites: Linux with flock, Python 3 standard library, existing Phoenix HTTP integration and effective service account `phoenix-web`. Recover that service's actual ACL setup from [startup recovery](../phoenix-startup-recovery/README.md), and its HTTP policy from [access recovery](../phoenix-access-recovery/README.md). Do not initialize an empty store over an existing deployment.

For a new empty installation, after confirming the service identity:

```sh
sudo install -d -o phoenix-web -g phoenix-web -m 0750 /opt/daemon/state/phoenix/reminders
sudo install -o root -g root -m 0644 reminders.py /opt/daemon/phoenix/api/reminders.py
python3 -m unittest -v test_reminders.py
```

Restore task and release files from a trusted local backup if migrating an existing installation. Preserve owner/ACL and 0640 task-file access. Use the existing server deployment process to load the module; this package does not supply a complete API installer or authorize an automatic restart.

Twelve isolated tests passed: persistence/permissions, complete/reopen, stale-update rejection, replacement-update behavior, date handling, input bounds, missing targets, separate release metadata, content-minimal audit and fail-closed corrupt JSON. Tests patch ROOT to a temporary directory and never read real tasks. Stop if source/schema or permissions differ from the intended version. Full frontend-to-backend clean-install acceptance remains pending.

Rollback restores the checkpointed module and matching task/release data using the established Phoenix maintenance procedure. Restoring older task data loses subsequent edits; preserve a current copy first. A module rollback alone does not undo task changes.

## Superseded by R65

This file and source preserve the original recovery checkpoint. The [deployed durability and HTTP conflict remediation](../phoenix-records-hardening/README.md) is current. Its storage flushes and mandatory HTTP revision checks supersede the corresponding limitations above; direct-module callers and remaining audit-recovery limits are documented there.
