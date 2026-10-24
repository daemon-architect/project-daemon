# Phoenix startup and authentication — recovered implementation

[Phoenix system guide](../../docs/infrastructure/phoenix.md) · [Implementation recovery](../../docs/RECOVERY-OF-IMPLEMENTATION.md)

This package recovers deployed startup prerequisites and three security helpers from CTRL. It supplies code and observed configuration, not another capability summary. Collection was read-only on 24 October 2026. It is one part of the Phoenix rebuild, **not a complete installer**.

## What the running service actually uses

The base unit declares root, but eight drop-ins override the final API identity to `phoenix-web:phoenix-web`. The running process UID/GID agrees. Effective `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, empty capability bounding set and `NoNewPrivileges=yes` were observed. See [dated effective configuration](verification.json).

The API's effective writable paths are request queues, specific submission locks, reminders and selected caches. They are not blanket write access to code or completed operation results. The base unit's old “read-only v0.1” comment is historical; the current API submits guarded actions.

```mermaid
flowchart TD
  Units[Base unit plus eight overrides] --> Prep[Privileged startup ACL helper]
  Prep --> Identity[API as phoenix-web]
  Config[Protected authentication and TLS files] --> Identity
  Identity --> Queues[Explicit writable request queues]
  Queues --> Workers[Independent workers and brokers]
  Workers --> Results[Separately owned result evidence]
  Results --> Identity
```

**Do not deploy the base unit alone.** That would restore root execution and omit the effective restrictions. The `.reference` files preserve order and structure; inline environment values are deliberately omitted, so they are not directly installable unit files.

## Exact recovered entry points and prerequisites

| Component | Deployed path / dependency |
|---|---|
| API startup | `/usr/bin/python3 /opt/daemon/phoenix/api/server.py` |
| Privileged preparation | `+/usr/bin/python3 /usr/local/sbin/daemon-phoenix-web-permissions` in `ExecStartPre` |
| Runtime | Python 3.13.5 observed on CTRL |
| API environment | `/opt/daemon/phoenix/phoenix-api.env`; keys `PHOENIX_API_HOST`, `PHOENIX_API_PORT` |
| Source imports | Application server requires local API modules and PyYAML; the three recovered security helpers use the Python standard library |
| ACL preparation | Existing `phoenix-web` account, POSIX ACL filesystem support and `libacl` resolved through ctypes |
| Authentication | Protected `/opt/daemon/phoenix/auth.json`; [documented field schema](auth.schema.json) |
| TLS | `/etc/daemon/pki/phoenix/tls.crt`, `tls.key`; issuing trust provisioned separately |
| Broker identity | Separate protected console and terminal token files under `/opt/daemon/phoenix/broker-auth/` |

Do not infer secret values from examples or reuse the synthetic credentials in tests. Original authentication files, keys and token values were not collected.

## Source behavior and limits

- [Permission helper](daemon-phoenix-web-permissions): creates/owns selected queues; grants named-user read/traverse ACLs to observations and required protected files; keeps operation result ownership root. It changes filesystem permissions and **must not be run as an inspection command**. Additional feature queues depend on their separate installers/owners.
- [Session authentication](session_auth.py): PBKDF2-HMAC-SHA256 with 310000 iterations, signed expiring cookies, eight-hour TTL, process-local session revocation and per-address failed-login tracking. Cookie flags are Secure, HttpOnly and SameSite=Strict. Restart loses the in-memory session registry and requires sign-in again. This is one admin identity, not delegated learner RBAC.
- [Broker authentication](broker_auth.py): separate service token lookup, strict format checks and constant-time comparison. These tokens are available to the authorized web identity; this reduces and attributes authority rather than making that identity harmless if compromised.
- [Transport](secure_transport.py): TLS 1.2 minimum for TLS connections, no compression, HTTP/1.1 ALPN and context refresh when certificate/key modification times change. It accepts an initial TLS handshake or passes plaintext to the request handler. **This helper alone does not prove HTTPS-only access**; the [main handler access policy](../phoenix-access-recovery/README.md) has now been recovered and tested separately; full request dispatch and live TLS acceptance remain reconstruction dependencies.

Console and terminal transports were active root services at collection. The staging socket was listening while its service was inactive; socket activation means that pair is not automatically a failure. No nginx service fragment was loaded on CTRL. Do not invent a reverse-proxy dependency for this API without tracing the deployed listener and handler.

## Commands that are safe for evidence inspection

On the controller, these commands inspect configuration without running application workers:

```sh
systemctl show phoenix-api.service --property=User,Group,ProtectSystem,ProtectHome,NoNewPrivileges,ReadWritePaths,DropInPaths
systemctl is-active phoenix-api.service
python3 --version
```

Avoid publishing raw `systemctl cat`, environment files or process environments: they can contain protected values. The collector used allowlisted properties and omitted command arguments until the five startup commands were separately reviewed.

## Offline acceptance of recovered code

From this component directory in an isolated checkout:

```sh
python3 -m unittest -v test_recovered_auth.py
```

Tests create disposable synthetic credentials, patch file locations and check successful login/logout, forged cookies, expiry, restart invalidation, rate limiting and broker separation. No production authentication, service start, ACL helper or outbound connection is used. See [test result](offline-tests.json). This does not establish handler-wide authorization, TLS handshake acceptance or full installation success. The separately [recovered handler policy](../phoenix-access-recovery/README.md) now has twelve offline boundary checks.

## Ordered reconstruction work and stop conditions

1. Recover the full version-matched server, frontend and imported modules; verify their hashes against deployment.
2. Recover the remaining feature workers, units and owners before declaring their UI controls operational.
3. Build an isolated controller with the documented OS/runtime and ACL prerequisites. Provision a dedicated service identity and directory ownership.
4. Generate unique protected authentication/broker material and obtain a certificate through the documented PKI path. Recover omitted environment and frontend-root settings as parameterized configuration.
5. Install the full reviewed unit/drop-in set and permission helper only after an isolation/rollback checkpoint. Do not copy `.reference` files as runnable units.
6. Verify anonymous denial, authenticated reads, denied unauthorized actions, accepted bounded test queues, result ownership, restart behavior and TLS identity in isolation.

**Stop:** missing imported source, incomplete environment mapping, unavailable PKI, wrong effective identity, broad writable paths, unexpected external connectivity or a missing rollback checkpoint. Full installation commands are **MISSING** until those prerequisites are recovered; a fabricated `systemctl enable --now` recipe would be unsafe.

Collection requires no production rollback. A future deployment must checkpoint its code, unit/drop-ins, ownership/ACLs and configuration, then restore them as a coherent set if acceptance fails. Private credentials and data remain outside Git.
