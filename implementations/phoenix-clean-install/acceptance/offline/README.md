# Offline fresh-OS controller acceptance

## November5: current R69.18acceptance

[Exact current receipt](verification-current-20261105.json) verifies the published release on an empty Debian 13 fixture: all 14 installer steps, native application/runtime/metrics contracts and scheduled API recovery pass. The [standalone browser acceptance](BROWSER-ACCEPTANCE.md) now proves 28 actual desktop/mobile workspace views. Graceful owned guest/seed/ISO cleanup passed. The [immutable image source/checker](image-source/README.md) resolves the old floating-download reference; independent image-signature acceptance remains MISSING. Native wait-online failure, zero observation counter and observe-only/unconfigured authorities remain explicit. Older missing-browser labels below describe their earlier dated runs; they are superseded for this read-only current interface, not for operational whole-environment integration.

This is the executable procedure used to rebuild the current Phoenix base and new observer/guardian/watchdog/metrics components on an empty Debian 13 guest from Git. It tests source placement, local authentication/TLS, read-only route and denial contracts, observe-only policy and metrics. It is a component test with explicit missing objectives, not a complete environment rebuild.

[Create the owned guest](create_guest.py) · [Authenticate cached packages](verify_cache.py) · [Pinned package cache](cached-packages.json) · [Guest checks](verify_guest.py) · [Owned cleanup](cleanup_owned.py) · [Existing expiry owner](guard.py) · [Tests](test_offline.py) · [Exact source pins](SOURCE-MANIFEST.json) · [Dated evidence](verification.json)

## Later November 4 run: real firewall/service activation

The [current 27-file package manifest](cached-packages-network-policy.json), [signed-index verification](cache-verification-network-policy.json) and [actual repeated fresh-OS result](verification-network-policy.json) supersede the earlier missing-nftables objective below. Fourteen official Debian dependency packages were cached without host package installation; every cached byte matched authenticated complete package indexes. The creator and guest checker ran from the unchanged published Git source; the selected cache manifest is a separately pinned input.

All fourteen factory steps now pass, including actual nftables syntax and metrics service/access startup. The installed ruleset, both active required services and loopback listener passed native inspection. Thirteen application contracts, four runtime source pins and six metrics cases also pass. Graceful owned guest/seed/ISO cleanup and preservation of the guard passed. This is a component result: the NIC-free wait-online failure and fixture zero observer counter remain, with profiles observe-only and missing producers unconfigured. API-watchdog, complete receiver/authority/MON/base/browser/restore and whole-environment acceptance remain MISSING.

For a repeat using this complete prepared cache, use `--package-manifest cached-packages-network-policy.json` in the creation command below. Keep the prior thirteen-package manifest and receipt as historical evidence; they no longer describe the current cache. The creator's verifier requires an exact set match and refuses a mixed or incomplete cache. Package acquisition occurred separately through the native official Debian repositories before offline verification; creation still fetches no inputs and installs no host packages.

## Earlier November 4 run: thirteen-package cache

| Objective | Result |
|---|---|
| Input authenticity | All 13 cached `.deb` files matched package records in indexes whose complete bytes matched authenticated Debian Release checksums; Release signatures verified with native Sequoia/sqv and the installed Debian keyring. No network request was made. |
| Guest isolation | Fixed temporary VM 9911, 2 vCPU, 3 GiB RAM, 16 GiB local thin disk, no NICs, no automatic boot. The existing minute lease guard remained active. |
| Git source | Exact archive of commit `f30d487dd34c4400686bb4a938e4c9196fe43c08`, preserving the checkout hierarchy and required shared sources. No installed production tree served as an import fallback. |
| Base and providers | Base, empty brokers, unconfigured model/inventory/service directory, observer, guardian, watchdog and metrics placements succeeded. All four new runtime source hashes matched their Git manifests. |
| Application contracts | 13 checks passed: local test-CA TLS, anonymous/session boundaries, protected default-password login, secure cookie flags, hardened unprivileged API, unavailable-provider behavior and denied operations/sessions.21 of 22 routes returned 200; the unconfigured Internet-update route returned its expected 404 and is excluded from the route-success contract. |
| Metrics | Six native prefix/owned-loopback cases passed on the fresh OS, including invalid/future data and retained-finding semantics. No production control or new management listener was available to the guest. |
| Factory policy | Observer target was only the candidate itself. Guardian exposed 21 contracts with attention/missing inputs, recovery disabled and zero queued refreshes. Observer/guardian/watchdog timers stayed disabled. |
| Correct failure visibility | The NIC-free fixture's `systemd-networkd-wait-online.service` failed. Its observer reported one workflow issue and kept its counter at zero. This was not reset or hidden to manufacture a healthy result. |
| Missing prerequisite | `nftables` was absent from the cached base. The metrics service's access dependency was not bypassed; its full fresh service/ACL activation remains MISSING. |
| Cleanup | The standalone cleanup CLI released only the matching nonce/source/archive lease through the existing systemd owner. Graceful shutdown, VM/disk removal and seed/ISO removal were verified. Timer remained active. This is deletion/deallocation, not a secure-erasure claim. |

These results do not accept production receiver/key enrollment, full MON provisioning, all upstream producers, full browser rendering in this isolated guest, native API-watchdog liveness/activation, complete restore recovery, whole-environment rebuilding, current security provenance or seven uninterrupted days. Current production views were verified separately; they are not screenshots from this test guest.

## Why preserve the full checkout

The new providers use canonical shared classifier/probe sources outside the clean-install directory. Archiving only that directory omits real dependencies. The tested input includes:

- `implementations/phoenix-clean-install/`
- `implementations/monitoring/collector-autonomy/source/automation_outcomes.py`
- `implementations/monitoring/publisher-provenance/source/automation_probe.py`

The installed prefix has no implicit production-library fallback. The base API is read-only and its brokers receive an empty provider map. The candidate has no route to Enterprise, Range, Sandbox or Internet. Source markers/agents from production are deliberately absent; missing data must stay missing. The acceptance checks never return password/cookie/API bodies.

## Prerequisites and authority

The tested target is the prepared `forge-01` Proxmox host on Debian 13, with root, `qm`, `pvesh`, QEMU guest-agent support, `genisoimage`, `openssl`, Python 3 standard library, `/usr/bin/sqv`, `/usr/lib/apt/apt-helper` and the trusted Debian archive keyring. The host needs at least 3 GiB guest RAM and 16 GiB local thin-storage headroom plus its existing workload reserve. The VMID must be unused. The source is intentionally tied to this fixed acceptance identity, node and local storage; it is not an arbitrary VM deletion tool.

The private working root is `/var/lib/daemon/phoenix-clean-acceptance`, mode 0700. It must contain the cached image `debian-13-genericcloud-amd64.qcow2`, exact selected package manifest (current 27, earlier 13), pinned browser-asset cache and an existing completed lease with seed removal verified. The creator refuses a pending prior lease/guest, changed image/package/assets or a missing/inactive guard. It writes a new deadline before secret-bearing seed creation. The guard's maximum lease is 90 minutes; manual release uses the same serialized oneshot owner as its timer, avoiding a concurrent direct guard process.

The cached image's SHA-512 is pinned in the creator. The [dated source lock and native checker](image-source/README.md) now identify its immutable official URL, exact size/digest and successful read-only structure check. **MISSING:** independent image-signature acceptance; the new-cache transfer recipe remains unexercised in this dated run. Do not silently replace the pin or treat this cache-dependent helper as a fresh-hypervisor bootstrap. The host package-index verifier uses authenticated existing indexes; if an old package version is no longer present, retain the missing objective rather than execute unmatched bytes. This procedure installs no new host packages and performs no network fetch of package/image inputs. Browser assets require the complete matching local cache before the helper is called.

[Current metrics](../../providers/metrics/README.md), [observer](../../providers/automation/README.md), [guardian](../../providers/freshness/README.md), [watchdog](../../providers/watchdog/README.md) and [base build](../../README.md) describe their separate provisioning boundaries. All activation/authority gates still apply.

## Reproduce the archive and run

On the authorized Git workstation, use a reviewed full commit. Keep the archive and receipts private inside the lab. The following path commands are examples; source revisions and protected inputs must be verified before transfer. Run the Git command from the repository root:

```sh
set -e
umask 077
commit='<REVIEWED_FULL_GIT_COMMIT>'
git archive --format=tar "$commit" implementations/phoenix-clean-install implementations/monitoring/collector-autonomy/source/automation_outcomes.py implementations/monitoring/publisher-provenance/source/automation_probe.py > /protected/phoenix-source.tar
sha256sum /protected/phoenix-source.tar
```

Transfer that exact archive/hash, this source directory and the pinned manifest through the established management path. Do not put credentials in an archive or command argument. On the prepared Proxmox host, create a root 0600 local credential file outside Git with schema `{"username":"operator","password":"<SUPPLIED_LOCALLY>"}`. The dated run used the existing protected account credential inside the lab; it was never printed or included in an export. Runtime cloud-init seed contains protected boot/session material and is removed by owned cleanup.

The current guard source and units are included to reconstruct this dependency. On a new prepared host, inspect existing definitions and stop on unknown content. Install only after accepting its fixed-identity cleanup authority:

```sh
sudo install -d -m 0700 /var/lib/daemon/phoenix-clean-acceptance
if test -e /usr/local/sbin/daemon-phoenix-clean-guard; then sudo cmp -s guard.py /usr/local/sbin/daemon-phoenix-clean-guard; fi
for unit in daemon-phoenix-clean-guard.service daemon-phoenix-clean-guard.timer; do
  if test -e "/etc/systemd/system/$unit"; then sudo cmp -s "units/$unit" "/etc/systemd/system/$unit"; fi
done
sudo install -m 0700 guard.py /usr/local/sbin/daemon-phoenix-clean-guard
sudo install -m 0644 units/daemon-phoenix-clean-guard.service /etc/systemd/system/
sudo install -m 0644 units/daemon-phoenix-clean-guard.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/daemon-phoenix-clean-guard.service /etc/systemd/system/daemon-phoenix-clean-guard.timer
sudo systemctl daemon-reload
sudo systemctl enable --now daemon-phoenix-clean-guard.timer
```

This does not prepare the trusted image/package/asset cache or initialize a new historical lease. Those fresh-host steps remain explicit prerequisites, not invented accepted work. The current host guard source/units were unchanged in the dated test.

From this directory on the prepared host:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py'
sudo python3 create_guest.py --archive /protected/phoenix-source.tar --archive-sha256 '<REVIEWED_ARCHIVE_SHA256>' --commit '<REVIEWED_FULL_GIT_COMMIT>' --credential-file /root/acceptance-credential.json --package-manifest cached-packages-network-policy.json
sudo install -m 0600 /var/lib/daemon/phoenix-clean-acceptance/lease.json /root/started-acceptance-lease.json
```

The exact package bytes and signed-index chain are checked again before creation. The creator copies the full hierarchy into an offline ISO, configures local test TLS/read-only settings, installs the pinned cached packages and runs each independent component step while retaining its exit code. A failed step does not suppress independent later steps. The temporary guest is not a security baseline or an enrolled Enterprise member. Do not give it a NIC merely to bypass a missing input.

The guest agent can be unavailable during initial cloud boot. Wait for normal boot; use the authorized local serial console if needed, without changing production access. Once available, run the included checker inside the guest. New archives containing this acceptance directory can execute its installed source directly:

```sh
sudo qm guest exec 9911 --timeout 150 -- python3 /root/rebuild-checkout/implementations/phoenix-clean-install/acceptance/offline/verify_guest.py
```

The dated archive preceded publication of this checker; the exact same reviewed checker bytes were submitted through guest-exec and are now provided here. Its login credential remains inside the owned guest's protected bootstrap data; output contains only checks/counts/status/hash evidence. A valid test TLS root establishes local test trust, not Enterprise PKI enrollment. The earlier thirteen-package guest had a deliberate no-network wait failure and missing nftables. The later twenty-seven-package result activates the actual firewall/service; the no-network failure remains visible. Keep both dated receipts distinct.

## Release the exact owned lease

Use the protected lease snapshot taken after creation, not the latest lease from a later run. Cleanup requires the exact run nonce, source commit, archive digest, fixed VM identity, disabled automatic boot, no NICs and only owned volumes/ISO. It invokes the existing systemd guard service, not a second parallel guard process. No forced power-off is implemented.

```sh
sudo python3 - /root/started-acceptance-lease.json <<'PYCODE'
import json,sys
from pathlib import Path
from cleanup_owned import release
p=Path(sys.argv[1])
v=json.loads(p.read_text())
print(json.dumps(release(v['run_id'],v['git_commit'],v['git_archive_sha256'])))
PYCODE
```

Never repurpose the leased guest. Stop if the nonce/source/archive, attachments, name, guard source or scope differ. Do not substitute another VMID, accept foreign disks, delete unrelated files or force a running guest off. A timeout remains a failed cleanup objective, with the existing guard preserved for retry. Check VM absence, seed directory/ISO absence and the timer's future deadline. Cached public-source inputs are retained for rebuilding; secret seed data is not kept as evidence.

## Verification and limits

Fifteen focused tests cover wrong nonce/source/archive/VM identity, attached network/persistent state/foreign volumes, authenticated-index byte parsing (including a corrected bytes/string candidate error), failed-step continuation, embedded shell syntax, pin structure and checker compilation. Actual native cache, creator, guest checks and cleanup entrypoints ran; the temporary guest and seed material are absent. The complete source/receipt index supplies hashes, not raw console logs, user-data, credentials or guest disks.

Whole-environment reconstruction remains in progress under the [existing six gates](../../../../docs/runbooks/autonomy-acceptance.md). Missed objectives are recorded in the [dated phase ledger](../../../../docs/runbooks/autonomy-phase-results-20261104.md). The live seven-day observer was not reset, shortened or replaced by this fixture's zero counter.

## Candidate API/watchdog failure checks

The factory writes a root-private owned marker containing its exact lease identity/commit/deadline. It explicitly selects the TLS watchdog transport; installation itself does not activate the schedule. After the normal factory/API checks and host-side lease/no-NIC/onboot=0 checks, execute only in that guest:

```bash
python3 /root/rebuild-checkout/implementations/phoenix-clean-install/acceptance/offline/verify_api_recovery.py \
  --run-id '<ACTUAL_OWNED_RUN_ID>' --source-commit '<EXACT_SOURCE_COMMIT>' \
  --confirm-isolated-failure-tests
```

This intentionally stops the owned candidate API and temporarily blocks only its loopback health flow. It must reject any networked/unowned/expired/wrong-host/wrong-source guest before control. Existing disabled timer state is required. A real scheduled activation must recover the API, a separate unresponsive-process case must change its PID, and verified TLS/no-op healthy behavior must pass. The CLI removes its own nft table, retains existing policy and disables the candidate timer. Do not bypass the original no-NIC wait-online failure or seed the fixture's observation counter. Host cleanup remains `cleanup_owned.py` with exact receipt/run/commit/archive arguments; no production VM or service is targeted. [Actual native result](verification-api-recovery-20261104.json) verifies the scoped candidate cases and both graceful cleanups. The candidate API/watchdog/runtime source was Git `60301e3a11be51de03a352b2c889de8f32f51826`; the corrected verifier was Git `be32a1a6fde688f65359bfa112341c56699d9f1d`. The runtime was unchanged when the verifier corrected its disproved legacy-HTTP expectation. The initial 401 guard rejection and later diagnostic rejection are retained. That November 4 receipt observed R69.14 and corrected its older source-index label. The [November 5 receipt](verification-current-20261105.json) rebuilds R69.18 and accepts 28 actual fresh-OS browser views. Operational provider integration and whole-environment acceptance remain separate.
