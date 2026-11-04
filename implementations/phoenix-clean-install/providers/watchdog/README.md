# Independent guardian supervision

Phoenix's existing minute watchdog now checks the freshness guardian before API liveness. A failed or inactive API no longer skips guardian supervision. A supervision error is logged and does not suppress the existing API recovery path.

[Supervisor](watchdog_supervision.py) · [Wrapper](phoenix-watchdog.sh) · [Fresh placement](install.py) · [Known-source upgrade](upgrade_existing.py) · [Native acceptance](accept_native.py) · [Tests](test_watchdog.py) · [Source pins](SOURCE-MANIFEST.json) · [Dated evidence](verification.json)

## Recovery policy

The former supervisor could restart an enabled but deliberately stopped guardian timer. It also converted unreadable recovery history into an empty budget. The fix holds disabled/masked, inactive/stopped and unverified schedules. Deliberately enabled and runtime-enabled active/failed schedules are eligible only when evidence is stale, the worker is not already running, maintenance is not paused and the protected profile permits recovery.

The existing allowance remains three attempts in 24 hours with a 15-minute cooldown. The fixed guardian timer and service are the only recovery targets. There is no enable/reset command. Timer submission must succeed before the service request. Budget reservation uses the guardian's exact shared atomic write helper: private temporary file, fsync, replacement and directory fsync before manager submission. Malformed/unsafe/future-dated history produces attention with no recovery and is not erased. Submission is not successful fresh evidence; a later original producer observation must establish that.

A current guardian with security findings is a working workflow, not a clean security assessment. Existing findings, observation history and baselines are independent. This release does not assert that an operator hold was overridden previously; it corrects an inspected source path.

## Boundaries and dependencies

| Component | Placement and purpose |
|---|---|
| Guardian supervisor | `/usr/local/lib/daemon/watchdog_supervision.py`, root-owned protected code; checks only the fixed guardian |
| Existing API watchdog wrapper | `/usr/local/bin/phoenix-watchdog.sh`; supervision runs first; retains the existing local API health check and fixed API restart behavior |
| Private profile | `/etc/daemon/watchdog-supervision.json`, root 0600; [template](settings.example.json), explicit `observe` or `recover` |
| Inputs | Explicit local producer directory; reads only `coverage-freshness-current.json`, keeps original timestamp/state |
| Public-to-local consumers | `/opt/daemon/state/phoenix/watchdog-supervision-current.json`; used by the guardian, Phoenix and existing exporter pipeline |
| Private budget/lock | `/var/lib/daemon/watchdog-supervision`, root 0700; files root 0600 |
| Global maintenance marker | `/etc/daemon/coverage-freshness.pause`; still holds guardian recovery |
| Shared write helper | [Pinned guardian policy source](../freshness/freshness_policy.py); exact same bytes required |
| Existing service/timer | [Service](units/phoenix-watchdog.service), [deadline](units/phoenix-watchdog.service.d/80-guardian-supervision.conf), [timer](units/phoenix-watchdog.timer), [effective minute calendar](units/phoenix-watchdog.timer.d/90-reliable-calendar.conf) |

Prepared target: Debian 13 amd64 controller, Python 3.13 standard library, systemd, `curl`, `bash` and `logger`. The existing oneshot deadline is 150 seconds; individual manager inspections/submissions are bounded at ten seconds. This package creates no new listener, agent, application or VM. Runtime resource sizing and the rest of the clean controller remain in the [base build](../../README.md).

**Authority distinction:** the supervisor never restarts an application. The existing wrapper still has permission to restart the fixed Phoenix API service when its original local liveness check fails; that earlier recovery behavior was not redesigned here. The profile's `observe` mode constrains guardian recovery, not that existing API branch or the unit's `Wants=phoenix-api.service`. Root manager authority is broad at the OS layer; reviewed protected source enforces the fixed targets. This package does not claim mandatory D-Bus method isolation, an independent physical observer, or a complete MON rebuild. The [separate exporter build](../metrics/README.md) supplies its worker and fixed MON consumer inputs.

The supervisor uses its installed prefix for private/output/profile paths and imports only its colocated pinned helper. The producer input directory is explicit. Installation is source/config separated, unseeded and does not depend on the operations workspace. Keep the full reviewed Git checkout for the shared helper.

## Fresh placement and deliberate activation

Start with the [base Phoenix build](../../README.md) and accepted [guardian producer](../freshness/README.md). Keep the API and guardian schedules under their existing approved policy. Fresh placement enables and starts nothing:

```sh
set -e
python3 -B -m unittest discover -s implementations/phoenix-clean-install/providers/watchdog -p 'test_*.py'
cd implementations/phoenix-clean-install/providers/watchdog
umask 077
install -d -m 0700 /root/phoenix-provision
cp settings.example.json /root/phoenix-provision/watchdog.json
chmod 0600 /root/phoenix-provision/watchdog.json
```

Replace the input-directory placeholder locally and keep `mode` as `observe`. The installer rejects existing watchdog/profile/evidence, unknown shared helper bytes and unsafe destination metadata. It copies exact existing units and does not create healthy history.

```sh
sudo python3 install.py --profile /root/phoenix-provision/watchdog.json --api-transport tls
sudo systemd-analyze verify /etc/systemd/system/phoenix-watchdog.service /etc/systemd/system/phoenix-watchdog.timer
sudo systemctl daemon-reload
```

**Stop before activation** unless the fixed API's liveness endpoint, existing API-restart authority, guardian inputs, deliberate guardian schedule and local reader access have been independently accepted. Do not start the wrapper to test an unaccepted API: its existing recovery branch can start/restart that API. For guardian-supervisor-only observation, execute the protected Python supervisor directly while its profile stays `observe`:

```sh
sudo python3 /usr/local/lib/daemon/watchdog_supervision.py
```

Read `/opt/daemon/state/phoenix/watchdog-supervision-current.json` locally. Missing/stopped inputs stay attention; an observe-only profile submits no guardian control. A current receipt can be healthy in observation mode without proving recovery authority.

Once those dependencies and existing API behavior are explicitly accepted, activate the existing schedule:

```sh
sudo systemctl enable --now phoenix-watchdog.timer
systemctl show phoenix-watchdog.timer -p ActiveState -p NextElapseUSecRealtime
systemctl show phoenix-watchdog.service -p Result -p ExecMainStatus
```

Guardian recovery remains observe-only until the protected profile is deliberately changed. From this directory, after separate authority acceptance:

```sh
sudo python3 - <<'PYCODE'
from pathlib import Path
from install import load_policy_module
p=Path('/etc/daemon/watchdog-supervision.json')
import importlib.util
s=importlib.util.spec_from_file_location('installed_watchdog','/usr/local/lib/daemon/watchdog_supervision.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
v=m.profile(p)
v['mode']='recover'
load_policy_module().atomic_json(p,v,0o600)
PYCODE
```

The next minute cycle loads it; no app or timer restart is required. Deliberate disabled/stopped schedules, maintenance and budgets remain authoritative.

## Reproduce native acceptance

```sh
umask 077
sudo python3 accept_native.py --input-state-dir /opt/daemon/state/phoenix > /root/watchdog-acceptance.json
```

The CLI installs into an empty owned component prefix. Two actual live guardian observations use a command barrier allowing only fixed manager queries; no production controls are available. Then an owned volatile service/timer pair proves disabled/stopped holds, one refresh, its genuinely fresh result, cooldown, daily limit and corrupt-history preservation. Exactly one fixture service executes. Fixture controls are restricted to that owned name; production units are never failed/stopped. Successful proof removes its prefix/runtime units; failures attempt runtime cleanup and retain protected local diagnostics. The CLI requires root, current guardian input and the standard tools already listed. No private transport helper is needed.

The nine native cases passed on the existing Debian controller. Wrapper tests use temporary fake commands to prove that API failure still runs supervision and supervisor failure still permits the existing API branch. They do not fail the live API. Thirty-eight tests also cover input metadata, timestamps, unsafe budget state, atomic-write failure, profile constraints, fixed commands, source pins and migration preflight. Two deployment-preflight defects were caught before source replacement: an installer variable error and a historical root-readable lock mode. The variable was corrected with regression coverage; the upgrader now tightens that known root-owned private lock to 0600 without changing its contents/history.

The earlier prefix proof did not establish fresh-OS/API recovery. The later dated candidate receipt above establishes its scoped fresh-OS/API timer/liveness cases; full MON/upstream/current-UI/browser/receiver/whole-environment restore remains separate. Remaining six-gate work stays [in progress](../../../../docs/runbooks/autonomy-acceptance.md).

## Fresh API transport and isolated recovery acceptance

The fresh controller serves TLS directly on loopback and protects its detailed health route. Its watchdog installer now defaults to `--api-transport tls`, renders the fixed `https://127.0.0.1:9400/api/v1/session` route and requires the installed local root CA. This existing anonymous session contract keeps health/provider data protected; it needs no credential or token. Two/five-second curl bounds and the same fixed API service remain. It never uses `--insecure`, accepts an arbitrary URL or expands authority. The server intentionally permits trusted-local HTTP API reads. The existing production wrapper uses that working local HTTP route; its bytes and schedule remain unchanged. `--api-transport legacy-http` is explicit compatibility for that independently accepted arrangement, not a TLS fallback. Selecting TLS for the fresh watchdog does not remove that preexisting loopback-read trust boundary. Fresh placement still starts/enables nothing and keeps guardian recovery observe-only.

The [isolated API recovery CLI](../../acceptance/offline/verify_api_recovery.py) requires the owned guest marker, exact run ID/commit, no NIC, expected hostname and future expiry before any control. It checks trusted TLS and no healthy-process restart, enables the candidate's real minute timer and tests recovery after stopping only its API. An owned nft rule then blocks only that NIC-free guest's loopback API flow; the real wrapper must restart the still-running unresponsive API. Its `finally` removes only its own table and restores the initially disabled timer. Original nft rules, TLS health and observe-only guardian mode are checked. Failure diagnostics stay private, and the lease's host guard remains independent.

This CLI is intentionally disruptive inside the candidate; never run it on production. Use the host-side exact lease/no-NIC/onboot/description checks described in [offline acceptance](../../acceptance/offline/README.md). [Actual dated native receipt](../../acceptance/offline/verification-api-recovery-20261104.json) accepts the candidate transport/recovery cases. The exact source build passed fourteen factory steps, thirteen application contracts, four source pins and six metrics cases. Trusted TLS, no healthy-process restart, a real minute-timer recovery, restart of a live/unresponsive API, original nft policy, removed failure rule, restored disabled schedule and observe-only guardian pass. The first authentication rejection and later incorrect HTTP diagnostic expectation remain explicit. The final corrected verifier ran separately against unchanged exact-Git runtime; its own source commit/hash is recorded. The final reviewed staged verifier ran before its local commit completed; its exact executed SHA-256 was subsequently verified against that commit. A second reader correction waits through persistent catch-up before requiring a genuinely future epoch; its original early-deadline rejection is also retained. Both owned guests/seeds were removed gracefully.

## Existing known-source migration

```sh
sudo python3 upgrade_existing.py
```

This requires the exact older supervisor/wrapper or current bytes, exact shared helper/units/calendar and protected metadata. Original root-group-writable base unit metadata is accepted only for those exact root:root unit files, not source/profile/budget. No unit content is changed. The budget is locked and preserved; a root-only protected `recover` profile is added for the already-operational deployment. The supervisor and wrapper are atomically replaced with a private checkpoint. A matching already-current install validates and returns unchanged. Unknown source/profile/history stops. No application, agent, VM or timer restart or manager reload is submitted.

A later ordinary cycle must show the new policy fields, `guardian_current`, no unexpected recovery, active minute timer and a future deadline. Verify guardian/functional/observer results independently. The dated deployment kept 21 guardian contracts healthy, 39 functional checks passing, zero workflow failures/unavailable and three original integrity reviews visible. Installation preserved the recovery history and exact observation origin. Seven-day acceptance is not established by those checks.

## Failure and rollback

Do not erase bad budget history, restore an old healthy receipt, lift an operator hold, widen fixed targets or accept an integrity baseline to make a check pass. An output saying `refresh_queued_awaiting_receipt` is still attention. Use underlying producer evidence, not only a successful process exit.

If current source cannot be corrected safely, deliberately stop only `phoenix-watchdog.timer` and wait for its oneshot to finish. Restore `supervisor` and `wrapper` from the returned root-only checkpoint with the recorded modes/owners and verify the recorded original SHA-256 values in its metadata. Remove the profile only if this release created it and its protected content still matches. Keep the tightened lock, original attempts, shared helper, units/calendar, guardian pause and observation history. Re-enable/start that same timer under the preexisting approved policy after validating local API/guardian behavior. Restoring old code also restores its weaker hold/history behavior; prefer fixing current code. No host, SSH, firewall or credential rollback is included.
