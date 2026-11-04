# Install Phoenix on a fresh controller

[Source index](SOURCE-INDEX.md) · [Phoenix system guide](../../docs/infrastructure/phoenix.md) · [Functional checks](../monitoring/functional-assurance/README.md) · [Restore acceptance](../enterprise-runtime-acceptance/rotating-restores/README.md)

This package contains the API, browser interface and recovered execution workers. The fresh-host installer creates an unprivileged **read-only** API/UI installation. It does not import a production database or manufacture healthy inventory. Missing collectors and providers remain unavailable, and operational POSTs and console/terminal sessions are denied.

The earlier startup-recovery package was an existing-install overlay. This package adds actual version-matched source and a fresh Debian installation path. External providers and operational worker provisioning remain separate acceptance gates; a successful web installation is not an entire-environment recovery claim.

## Prerequisites

- Fresh Debian 13 amd64, Python 3.13, `python3-yaml`, OpenSSL, CA certificates and systemd. The installer refuses an existing Phoenix server or service unit.
- A separate protected password file, a matching server certificate/private key and its trust root. Supply real values through the protected credential and PKI processes; none are in this repository.
- Root for installation. The API runs as `phoenix-web` with no capabilities, a read-only filesystem, protected home directories and a 512 MiB memory limit.
- A contemporary browser. Node is needed only for optional renderer tests, not the running application.

On the new controller:

```sh
apt-get update
apt-get install --yes git python3 python3-yaml openssl ca-certificates
install -d -m 0700 /root/phoenix-provision
git clone https://github.com/daemon-architect/project-daemon.git
cd project-daemon/implementations/phoenix-clean-install
cp templates/installation.example.json /root/phoenix-provision/settings.json
chmod 0600 /root/phoenix-provision/settings.json
```

Replace the explicit placeholders in that local settings file. Copy the intended certificate, key and root into the protected directory. Enter the intended password locally without putting it in shell history:

```sh
python3 - <<'PY'
import getpass,os,pathlib
path=pathlib.Path('/root/phoenix-provision/password')
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:f.write(getpass.getpass('Phoenix password: '))
PY
python3 install.py --payload payload --settings /root/phoenix-provision/settings.json
systemctl show phoenix-api.service --property=User,Group,NoNewPrivileges,ProtectSystem,ProtectHome,CapabilityBoundingSet
systemctl is-active phoenix-api.service
```

Bind to loopback while provisioning. An operator who intends remote browser access must explicitly set the bind address, allowed hosts, DNS, trusted certificate and narrowly scoped firewall access. Reusing this lab's addressing without checking the target network is not a deployment step.

## Source and configuration boundaries

| Input | Location / treatment |
|---|---|
| API and primary browser source | `payload/opt/daemon/phoenix/api` and `payload/opt/daemon/phoenix-next/web` |
| Session password hash and unique signing material | Generated at installation in `/opt/daemon/phoenix/auth.json`, root-owned and readable by the service group |
| TLS | `/etc/daemon/pki/phoenix`; protected certificate, key and root supplied separately |
| Runtime API settings | `/opt/daemon/phoenix/phoenix-api.env`; installer sets explicit read-only mode and allowed hosts |
| Optional site adapters | `/etc/daemon/phoenix/media-bindings.json` and `staging-actions.json`; strict root-owned JSON, examples in `templates/` |
| Console routing | `/etc/daemon/phoenix-console-nodes.json`; approved host mapping, supplied separately |
| Observations | `/opt/daemon/state/phoenix`; regenerate through their actual producers rather than copying old health snapshots |
| Operation authority | Independent workers/brokers, protected per-service tokens and pinned SSH identities; unavailable until provisioned and accepted |

The source includes fixed command and target policy. Do not broaden those allowlists merely to make an unconfigured control appear available. The site adapter only normalizes configured field identifiers and selects validated unit names; it cannot supply arbitrary shell commands.

## Ordered provider work

1. Install and validate the read-only source/UI first. Confirm actual sign-in and anonymous denial over trusted TLS.
2. Restore the existing inventory and observation producers with their pinned management identities. Verify producer timestamps and correct provider ownership, not file modification times.
3. Install the [loopback transports](BROKERS.md) with an empty provider map first. Their actual source is in this package. Generate separate service tokens in place, test authorization boundaries, then supply the approved node map and pinned SSH identities through the protected local provisioning process.
4. Recover each queue's root-owned result directory, web submission permissions, worker unit and provider configuration. Workers under `payload` are not enabled by this installer. Several collector modules perform work at import time; compile them for syntax checks instead of importing every file.
5. Test denied unauthorized broker requests, bounded authorized operations, actual results and audit ownership before enabling any operational profile. Rebuild console assets with the pinned archive/member hashes before testing a browser console.
6. Only after the relevant provider/worker acceptance may an operator change the local deployment mode to `full` and restart the API. That step grants operational authority and is not part of the accepted read-only installation.

## Acceptance and stop conditions

```sh
PYTHONPATH=payload/opt/daemon/phoenix/api python3 -m unittest discover -s tests -v
node tests/test_assurance.mjs
python3 -m compileall -q payload
```

Then verify the real installed service: trusted hostname/TLS, successful configured-password login, Secure/HttpOnly/SameSite cookies, anonymous protected reads denied, operational requests denied in read-only mode, missing providers explicitly unavailable, and real browser routes without JavaScript errors. The dated acceptance receipt distinguishes local source installation, isolated browser testing and production-provider tests.

**Stop** on a mismatched certificate, wrong service identity, a missing import, a broad writable code directory, unexpected outbound access, a missing secret input or a control claiming availability without its worker/provider acceptance. Keep the instance read-only while any relevant prerequisite is incomplete.

## Rollback

This installer targets a fresh host and refuses an existing installation. Keep the existing production controller intact until acceptance. If the candidate fails, stop its API, preserve a bounded nonsecret failure receipt and remove only the owned candidate VM after a graceful stop. Do not apply fresh-host cleanup instructions to an established production controller. Production overlays require their own code/unit/configuration checkpoint and coherent rollback.

## Reconstruct the data providers

[Evidence model: exact source, fresh service identity, native schedule and upstream contracts](providers/model/README.md). The model is a separate installation after the base and local brokers; upstream producers and operational-provider acceptance remain separate.

## Current verification limits

The [earlier inventory-inclusive installation](providers/inventory/verification-clean-20261101.json) passed 39 native base/broker/model/inventory-plumbing checks and six real browser workspaces. All 101 installed core/model source files matched Git, with root-owned permissions and pinned console assets verified. A graceful reboot proved automatic API, broker, model/case and inventory-timer return; acceptance passed again after fresh postboot model evidence. The owned guest and credential-bearing seed were removed. The inventory identity was intentionally absent, so production RPC acceptance remains a separate live receipt. The [previous model build](providers/model/verification-20261101.json) retains its dated 31-check/100-file scope. The [earlier base-only receipt](verification-git-current.json) retains its original date and commit. External production providers, historical NAS-data recovery and every operational action are separate tests. See the dated receipts; do not promote this package to complete whole-environment rebuildability on the strength of a healthy web page.

## Verify the installed candidate

Run on the new candidate with its protected configured password file still available:

```sh
python3 tests/verify_installed.py --password-file /root/phoenix-provision/password --base-url https://localhost:9400
python3 tests/verify_brokers.py
```

The base URL must match a name on the candidate certificate. The isolated test used its own localhost certificate; that does not change production trust. The base verifier returns only dated check results, HTTP statuses and source hashes. It sends no operational request outside the intentionally denied read-only tests. The broker verifier uses invalid operations only and never creates a console or terminal session.

**Isolated OS bootstrap:** Debian reserves a system group named `operator`. A cloud-init user with that name must specify `primary_group: operator`, or use a fresh nonreserved name. The first candidate's account initialization failed for that reason; it was removed and a corrected fresh candidate passed cloud-init, all native/browser checks and cleanup. Start the diagnostics agent before optional test packages, and do not print cloud-init user-data or credentials when troubleshooting. The application installer itself does not create this test login.

[Inventory provider](providers/inventory/README.md) now includes the fixed hypervisor reader, dedicated identity bootstrap, pinned transport, unprivileged service policy, fresh installation and activation, negative controls, bounded failure retention and dependent encrypted backup coverage. Configure the actual provider only after host-key and source-address verification; an isolated build may stage it explicitly unconfigured with deny-all egress.


[Service-directory reconstruction](providers/service-directory/README.md) supplies the actual bounded endpoint observer, complete nonsecret catalog schema, native schedule, fresh unprivileged installation/activation, strict peer policy, tests and rollback. Static setup-era descriptions were reconciled without changing service targets or access policy; stale inventory cannot present a retained guest state as current.


The [service-inclusive Git build](providers/service-directory/verification-clean-20261101.json) passed 55 native checks, 102 installed application hashes, pinned assets and six browser workspaces. Native startup was verified through an actual graceful reboot; actual configured service code generated honest negative observations in the NIC-free candidate. The guest and seed were removed. Earlier receipts retain their original 22/31/39-check scopes. Complete upstream and operational reconstruction remains in progress.


## Current source — R69.12

The [recovery-evidence patch](../rolling-recovery-retention/README.md) adds schedule-aware snapshot/job details and removes obsolete original-plaintext wording. Its dated live desktop/mobile and unit acceptance are separate from the retained R69.10 exact-Git cold-build receipts above. This source has not acquired a new whole-environment rebuild claim from the UI patch.


[Atlas network definitions](providers/network-definitions/README.md) provide exact schema, nonsecret site configuration, guarded installer, canonical renderer/build, tests and real desktop/mobile acceptance. R69.12 adds Networks with all five segments and NIC-based membership; static definition does not imply a live link. [Current identity recovery](../enterprise-runtime-acceptance/rotating-restores/IDENTITY-RECOVERY.md) passed the current protected CTRL restore. [Installed platforms/resources](../platform-inventory/README.md) provide dated OS/hardware/allocation inputs and exact read-only collectors. This revision's [exact-Git isolated build](providers/network-definitions/verification-clean-20261101.json) passed 61 native checks, 102 installed application hashes, actual reboot return, six workspaces plus the Networks inspector, and owned guest/seed removal. The corrected read-only model verifier is separately identified; application source remains the exact recorded Git revision. Complete upstream/operational reconstruction remains in progress.


[Recovery view producer](providers/inventory/RESTORE.md): complete source projection, fixed-reader integration, fresh staging/activation, native checks, source-error behavior and rollback now reuse the restricted inventory feed. Core source is 94 files (103 with model/service runtime). [Exact-Git clean acceptance](providers/inventory/verification-recovery-clean-20261101.json) passed 68 native checks, real candidate reboot, browser views and cleanup; [deployed acceptance](providers/inventory/verification-recovery-deployed-20261101.json) passed later natural cycles, source/authority boundaries, backup inputs, all 32 functional checks and desktop/mobile details.

[Functional producer reconstruction](providers/functional/README.md) adds matched canonical runtime, explicit identity/pin transport, independent configuration templates, fresh unavailable staging and guarded existing-role migration. [Dated clean/deployed acceptance](providers/functional/README.md#dated-acceptance) passed corrected configured writes, 88 native lifecycle checks, 106 runtime hashes, actual reboot/cleanup, later natural production cycles and deployed desktop/mobile evidence.

## Enterprise delivery input producer

[Delivery provider source, protected schema, units, fresh installation, existing upgrade and acceptance](providers/delivery/README.md) reconstructs one upstream input for functional/security coverage. An unconfigured attempt contacts no peer and never claims an observation. Configured collection retains the existing server key authority within an explicit native peer boundary. Real source receipts and Security Onion query authority are external prerequisites. Infrastructure-security input, operational authority and whole-environment acceptance remain separate.

Dated November 2 [delivery-provider acceptance](providers/delivery/verification-isolated.json) adds fresh unconfigured receipt production, real negative functional writes, automatic postboot attempts, 111 exact installed-source hashes and pre/post browser checks. Ten-source real production delivery is separate evidence; no production key was placed in the isolated build.


## R69.13 package change evidence

The current browser payload includes the [recurring native integrity context](../monitoring/package-change-context/README.md): actual source, pinned public certificate reference, component installer, strict collector boundary, exact deployment/rollback commands and dated live acceptance. Reconstruct that producer and its existing reference owner to obtain real data. Installing only the read-only Phoenix web payload does not produce a healthy integrity result. Earlier dated R69.12 component and isolated acceptance records remain historical.


## R69.14 current-configuration producer

[Native source, exact configuration checks, current collector, unchanged units, component installers, commands, failure and rollback](../monitoring/current-configuration/README.md). The current browser payload presents real read-only results; reconstruct the native producer and protected transport to populate it. Dated prior acceptance remains separate from full-environment rebuilding.

## Reconstruct scheduled-workflow observation

[Automation provider](providers/automation/README.md): exact native worker, pinned shared probe/classifier, target templates, explicit SSH/receiver boundaries, fresh placement, known-source migration, tests, native component-prefix proof and rollback. Fresh OS/receiver enrollment and whole-environment acceptance retain their separate limits.

## Reconstruct collector freshness and bounded recovery

[Freshness guardian](providers/freshness/README.md): current source/registry, observe-only fresh bootstrap, guarded recovery profile, sandbox, known-source migration, actual standalone native acceptance, precise dependencies and rollback. Upstream producer and independent-watchdog rebuilding remain separate.

## Independent guardian supervision

[Watchdog source and rebuild inputs](providers/watchdog/README.md): exact wrapper/supervisor, pinned shared helper, observe-only guardian profile, existing API authority boundary, units, installers, native CLI, tests and rollback. Complete monitoring exporter and whole-environment acceptance remain separate.

## Controller metrics and independent consumer

[Current source and exact rebuild inputs](providers/metrics/README.md) include the protected profile, bounded reads/metrics, shared source pins, access contract, service/sandbox, native CLI, current MON job/rules and rollback. Complete MON and upstream-producer provisioning remain separate.

## Fresh-OS component acceptance from Git

[Executable offline case](acceptance/offline/README.md): actual full-hierarchy archive, authenticated package cache, isolated creation, real local session/denial checks, four current source placements, metrics proof, scoped cleanup, tests and explicit missing objectives. This is not complete production data/key/authority rebuilding.

## Fresh API recovery acceptance — November 4

[Transport source and activation/rollback](providers/watchdog/README.md) and [actual isolated receipt](acceptance/offline/verification-api-recovery-20261104.json) cover verified TLS liveness, healthy no-op, real minute-timer recovery and live-but-unresponsive API recovery on the exact-Git NIC-free candidate. The existing local HTTP read boundary is intentional and remains; an incorrect rejection expectation was corrected transparently. Original failed receipts, graceful guest/seed cleanup, unchanged production API/source/observer and full-rebuild limits are explicit. Source masthead/JavaScript declares R69.14, matching production; the stale R69.12 index label is corrected. Complete clean-OS browser/runtime acceptance is not certified by this API proof.
