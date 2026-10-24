# Phoenix fixed-action staging broker — recovered deployed source

Phoenix's web process does not execute arbitrary commands supplied by a browser. This component sends one of three fixed action names across a Unix socket to a separate privileged service. These are the actual deployed client, broker, operation-attribution helper and systemd units collected 2026-10-24. The broker's older docstring says two operations; its executable allowlist contains three: `cleanup`, `recover`, `encrypted`.

## Request to result

1. The existing HTTP server authenticates the browser and applies its operation-header/origin policy before invoking `staging_client.request()`.
2. The client rejects other action names, sets a 30-second socket timeout, sends one newline-delimited JSON request and bounds the response to 8192 bytes.
3. `/run/phoenix-staging.sock` is root-owned, group `phoenix-web`, mode 0660. Socket activation supplies descriptor 3.
4. The broker checks Linux `SO_PEERCRED`: only UID 0 and the resolved `phoenix-web` UID are accepted. It requires exactly the `action` field, bounds requests to 256 bytes and sets a five-second socket timeout.
5. `cleanup` and `recover` call the pre-existing `staging_action.start()`. `encrypted` calls the separately [published cleanup action](../plex-orphan-cleanup/action.py), which starts a fixed coordinator unit rather than accepting a command or target from the browser.
6. Success produces a local JSON journal entry with action, peer UID and accepted outcome. Validation and availability errors return bounded generic messages. The client translates validation errors to ValueError and service errors to RuntimeError.

`operation_audit.py` is a separate server attribution helper: it validates the connection peer address, creates a request ID, uses a shared-dashboard actor label, and selects allowed action/VM fields. It does not prove individual-user identity. The supplied request context and job ID must come from trusted server code; this helper is not an arbitrary-payload sanitizer. Runtime receipts may contain sensitive connection addresses and must remain local unless independently sanitized.

## Privilege boundaries and limitations

The broker runs as root with no capabilities, NoNewPrivileges, strict filesystem protection, private temporary/device views, a 128 MiB memory limit and sixteen-task limit. Writes are allowed only to Phoenix state. Its direct IP connections are limited to the two listed media LAN destinations. These restrictions apply to the broker process, not to independent systemd services it starts; inspect the coordinator's own unit and remote workers separately.

This is a serial server. A client that stalls can occupy it until the socket timeout; it is not a high-concurrency job queue. It logs accepted requests but does not itself journal every rejection. Request validation is not a substitute for the upstream browser session policy, and application-level acceptance is not proof that cleanup removed files.

`staging_action.py` is an existing required dependency which is not included in this package. Its complete portable configuration separation remains pending. Do not replace it with a no-op stub in production. The tests use stubs only in an isolated process. The action's downstream worker and collector installations are covered separately; full Phoenix clean installation is not claimed.

## Reconstruction and acceptance

Prerequisites: Linux/systemd with SO_PEERCRED, Python 3, existing `phoenix-web` user/group, `/opt/daemon/state/phoenix`, the reviewed staging action, the [encrypted cleanup module/coordinator](../plex-orphan-cleanup/README.md), and upstream authenticated HTTP handling. Confirm role addresses against the local inventory before using the unit's IP restrictions.

After checkpointing the existing files, install the three Python modules under `/opt/daemon/phoenix/api/` and the two units under `/etc/systemd/system/`. Use root ownership, 0644 modules/units; preserve existing state ACLs and worker dependencies.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now phoenix-staging.socket
sudo systemctl show phoenix-staging.service -p User -p NoNewPrivileges -p ProtectSystem -p ReadWritePaths
sudo stat -c '%U %G %a' /run/phoenix-staging.sock
python3 -m unittest -v test_broker.py
```

Expected socket ownership/mode: root, phoenix-web, 660. Stop if any dependency, role address, service restriction or upstream authorization differs from the intended deployment. Do not trigger a deletion just to verify the socket. The approved R64 validation already observed unauthenticated POST 401, authenticated trigger 202 and a worker hold for active media processing; those are dated results, not a bypass of the guards.

Rollback restores checkpointed modules and units, reloads systemd, then stops only the broker service when no request is in progress; its socket starts the restored broker on the next authorized request. No Plex restart or VM power operation is needed. Changing the socket itself requires a coordinated maintenance window for requests.

The isolated tests simulate peer credentials and sockets; they establish parser/dispatch/error behavior, not kernel-enforced live isolation. Current deployed effective configuration is in `verification.json`.
