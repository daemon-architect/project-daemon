# Build, deploy, verify and roll back

This is an existing-install overlay. Stop if the original files do not match `overlay-manifest.json`. Do not apply a dated overlay to an arbitrary newer release.

## Prerequisites and dependency order

Target: existing Phoenix controller, Debian 13 x86-64, Python 3.13.5 and Node 20.19.2 at acceptance. Python uses only its standard library for the JSON contract tests; the inherited YAML reader still requires the existing PyYAML installation. Tests need no downloaded dependencies. Existing Phoenix API authentication, producer files, frontend dependencies, service identity, PKI, reverse routing and systemd unit must already work. Resource allocation and these site prerequisites are not provisioned by this component.

Existing paths:

- `/opt/daemon/phoenix/api/`: server, recovery and alert modules; new `evidence_time.py`.
- `/opt/daemon/phoenix-next/web/`: API helper, command, environment, investigation and index files.
- `/etc/daemon/pki/phoenix/root-ca.crt`: existing public trust anchor, not a private key.
- `phoenix-api.service`: existing API unit; no unit/timer changes in this overlay.

Trace producer field/availability → API metadata → consumer state → page dependency list before deployment. Check API helpers before importing callers; install shared/dynamic UI modules before command/index. The installer enforces all nine hashes and that order. Protected site files and candidate output stay inside the network; never upload a generated full bundle.

## Inspect and test from Git

From this component's `source` directory:

```sh
python3 -B -m unittest -q test_evidence_time.py test_api_contracts.py test_deployment.py
node --test test_ui_helpers.mjs test_interactions.mjs test_source_dependencies.mjs test_bootstrap.mjs
```

Expected: 38 Python tests and 36 JavaScript tests. The server and interaction excerpts contain actual deployed function bodies; address strings in the legacy server excerpt use explicit placeholders. These excerpts are test inputs, not a server. Native production acceptance used the actual full candidate/deployed files for 66 contract tests; the eight extra deployment tests run only against isolated temporary files.

Build on the authorized controller with a checkpointed R69.7 source installation. Choose a new root-readable output location; it must not already exist:

```sh
sudo python3 -B build_overlay.py \
  --api-root /opt/daemon/phoenix/api \
  --web-root /opt/daemon/phoenix-next/web \
  --output /var/backups/daemon/phoenix-r69.8-candidate
```

This writes only the local candidate, verifies its nine final hashes and reruns 66 actual contract tests/syntax checks; it installs nothing. A mismatch stops. Current deployed R69.8 is expected to reject this R69.7 build precondition. For reconstruction acceptance, the exact same operation against the retained original R69.7 tree produced all nine final deployed hashes. This does not demonstrate a clean installation without that base.

## Deploy

Schedule a short Phoenix API interruption; keep the established management session and original files available. No media restart is necessary. Replace the HTTPS placeholder locally with the existing canonical Phoenix URL; do not use an IP/hostname absent from the certificate. Do not bypass TLS verification.

```sh
sudo python3 -B apply_overlay.py \
  --candidate /var/backups/daemon/phoenix-r69.8-candidate \
  --url 'https://PHOENIX_FQDN:9400' \
  --ca /etc/daemon/pki/phoenix/root-ca.crt
```

The tool rechecks source/candidate hashes, runs contract checks, saves a root-owned mode-0700 checkpoint, preserves modes/ownership, installs by atomic replacement, restarts only `phoenix-api.service` and probes trusted `/api/v1/session` with bounded attempts. No credentials enter command arguments. HTTP 200 and an `authenticated` boolean establish the session metadata contract; they do not establish underlying system health. Installation failure or failed readiness invokes a guarded rollback. Unexpected destination drift or corrupt backup stops rollback for manual review rather than overwriting unknown work.

The published build and rollback helper passed reconstruction/safety tests. The live deployment used the locally checkpointed equivalent sequence; the new published `apply_overlay.py` CLI was not re-executed against production solely to claim acceptance. Record the actual returned checkpoint locally. Do not treat an intermediate failed candidate as the original rollback target.

## Acceptance

```sh
systemctl is-active phoenix-api.service
curl --fail --silent --show-error \
  --cacert /etc/daemon/pki/phoenix/root-ca.crt \
  'https://PHOENIX_FQDN:9400/api/v1/session'
```

Without authentication, session metadata should return 200 and protected health/inventory/operations should return 401. Sign in through the ordinary existing login; never paste credentials/cookies into commands or records. Inspect Overview, Atlas observed/design/checks/rollout, Services, Security coverage, Updates, Operations and Records at desktop/mobile widths. Confirm R69.8, readable content, no script errors, and actual per-source times. A loaded page is not a healthy-system attestation.

Open an existing detail panel and use read-only Refresh: new data should leave it open with a deferred-view notice. Closing controls permits the deferred render while preserving both scroll positions. In isolated tests, copied old files, explicit unknown values, future clocks, malformed flags and upstream stale evidence must never become current. Do not alter production timestamps to manufacture those cases. Verify independent MON freshness alarms, source count and native collector timers; original security findings must remain visible.

Stop for unexpected auth changes, unavailable API, missing source dependencies, contract/hash mismatch, management loss or any changed operational gate. Do not execute controls or restart workloads to make this view review pass. Actual device/browser certificate trust remains a separate client acceptance requirement.

## Rollback

Use only the tool's original root-owned checkpoint whose paths/hashes match the current deployment:

```sh
sudo python3 -B apply_overlay.py \
  --rollback '/var/backups/daemon/PHOENIX_REVIEW_CHECKPOINT' \
  --url 'https://PHOENIX_FQDN:9400' \
  --ca /etc/daemon/pki/phoenix/root-ca.crt
```

All current and backup hashes are checked before any restore. Original caller/UI files are restored in reverse order before removing the newly introduced helper. Only that originally absent helper is removed. API restart/readiness follow. If any file has changed since deployment, stop and reconcile that change rather than forcing a historical rollback.

For the dated live review, use its original pre-review nine-file manifest and originals, with the recorded final hashes from this component for drift checks. Later intermediate bootstrap/frontend/time checkpoints are incremental history, not a complete pre-review checkpoint. No rollback or cold-boot exercise was run on the live environment after acceptance.
