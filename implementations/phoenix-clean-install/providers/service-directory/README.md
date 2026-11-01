# Service directory: configured endpoints and honest evidence

[Controller build](../../README.md) · [Inventory](../inventory/README.md) · [Model consumers](../model/README.md)

This is the actual producer for Phoenix's Services workspace. It reads the explicit service catalog, joins current guest state, probes configured listeners with four bounded workers and checks HTTP responses with the private CA and hostname verification. It sends no credentials, follows no redirects, uses no proxy, opens no console and performs no discovery scan. A TCP listener is reported as reachability; application sign-in and functional delivery have separate tests. TLS failures remain unverified, 401 means sign-in is required, and server errors remain degraded.

Sandbox endpoints are displayed as isolated paths without probing them. Held entries remain held. Current inventory suppresses probes for stopped guests/templates; stale, future-dated or failed inventory cannot label an old guest observation as current. Internal MON loopback services are not probed from Phoenix. The catalog's purpose/access text describes the workflow; it is not substituted for the actual observed result.

The deployed fix preserves the existing production service identity, two-minute native schedule, 34 configured service identities, target addresses, ports, links, holds and reader permissions. The **fresh-host template** instead uses a dedicated non-login `phoenix-directory` account, no capabilities, one writable state directory, hidden credentials and service-scoped egress limited to reviewed endpoint and resolver addresses. It does not change global firewall rules or application access.

## Source and configuration

| Input | Location |
| --- | --- |
| Actual collector source | `daemon-service-directory` → `/usr/local/sbin/daemon-service-directory` |
| Protected catalog in fresh template | `/etc/daemon/phoenix/services-catalog.json`, root-owned, group-readable and not writable by the provider |
| Current production catalog | `/opt/daemon/state/phoenix/services-catalog.json`; default remains compatible |
| Output in fresh template | `/var/lib/phoenix-directory/current.json`, service-owned and web-group-readable |
| Established API/model path | `/opt/daemon/state/phoenix/services-current.json`, root-installed symlink in a fresh build |
| Public trust root | `/etc/daemon/pki/phoenix/root-ca.crt`; server private key is hidden from this provider |
| Effective fresh schedule | `daemon-service-directory.timer`, every two minutes on the native calendar |

`catalog.example.json` preserves the complete nonsecret schema, including category, guides, links and operator metadata. It contains internal site examples, not live health data. Substitute the host IDs, addresses, DNS and intended service set before rebuilding another site. Credentials are supplied through their separate application processes; do not put them in links, guides or catalog fields. The installer refuses embedded URL credentials/query parameters, duplicate identities, public management addresses, invalid ports and an empty or oversized target list. Every configuration change must regenerate and verify the matching peer policy; editing a catalog cannot silently grant new egress.

The legacy catalog contained setup-era claims about absent indexers, unavailable management access and unused storage. Those fields were reconciled; original commissioning data remains in a protected historical checkpoint. No target, URL, scope or hold changed. Current link/pool/import state comes from its real provider rather than a static commissioning paragraph.

## Fresh installation

Prerequisites: accepted read-only Debian 13/Python 3.13 base, systemd, the web reader group, private DNS and the public issuing trust root. No package beyond the base Python standard library is required. Keep the existing production controller until the candidate passes.

To stage without contacting any lab endpoint:

```sh
cd implementations/phoenix-clean-install/providers/service-directory
python3 -B -m unittest discover -s . -p 'test_*.py' -v
python3 install.py --unconfigured
python3 verify_installed.py
```

No catalog or production observation is inserted. Deny-all peer policy and the unit condition prevent probes; the real web reader shows unavailable data. To configure a new provider immediately instead, review a root-protected local copy of the example and make sure the controller's actual DNS resolver matches the intended private resolver:

```sh
install -d -m 0700 /root/phoenix-provision
install -m 0600 catalog.example.json /root/phoenix-provision/services.json
# Edit the protected file for the actual site; preserve only intended targets.
python3 install.py --catalog /root/phoenix-provision/services.json \
  --resolver '<PRIVATE_DNS_IPV4>'
```

For a previously staged unconfigured provider, run `activate.py` with those same catalog/resolver arguments. Activation accepts only the exact untouched unconfigured unit and peer policy. Failure restores deny-all policy and retains a separately named failed catalog for local diagnosis. Do not run the fresh installer on an existing production unit; it refuses existing source, account, output or policy.

## Acceptance and operating checks

```sh
systemctl show daemon-service-directory.service -p Result -p ExecMainStatus -p User -p Group
systemctl show daemon-service-directory.timer -p ActiveState -p UnitFileState -p NextElapseUSecRealtime
runuser -u phoenix-web -- python3 - <<'PY'
import json,pathlib,time
p=pathlib.Path('/opt/daemon/state/phoenix/services-current.json')
d=json.loads(p.read_text())
assert d['available'] and 0<=time.time()-d['observed_at']<=180
print({'services':len(d['services']),'inventory_current':d['inventory_current']})
PY
```

Wait for a later automatic cycle, verify actual Services and Atlas/model consumers, and compare the complete configured identity set before/after. Require source hash, web readability and future native deadlines. Inspect individual reachable, stopped, held, isolated, TLS and HTTP results; do not require a stopped lab guest to be reachable, or describe an unreachable test guest as a production outage. Configured endpoint reachability does not prove application authentication or workflow success.

[Live deployment receipt](deployment-20261101.json) describes the production source update. The [exact-Git isolated acceptance](verification-clean-20261101.json) passed 55 native checks across base, brokers, model and both providers, all 102 installed source hashes, pinned assets and six browser workspaces. A real reboot returned the API, transports, model/case generation and both provider timers. The real configured service observer ran as its dedicated identity with no NIC: 29 unreachable, one internal, one held and three isolated results; no service was falsely reachable. The test guest and credential seed were removed. The receipt distinguishes unconfigured and configured phases and preserves the original rejected calendar-verifier result. [Actual deployed desktop/mobile drilldowns](ui-acceptance-20261101.json) separately verify current production metadata. Unit tests exercise stale/future/error evidence and current guest identity, explicit endpoint/resolver scope, credential-bearing URLs, held/Sandbox exclusion and duplicate targets.

## Failure and rollback

Stop on an untrusted certificate, changed target set, unexpected peer, catalog ownership error, inaccessible output, false freshness or missing native deadline. Never bypass TLS verification or add unrestricted egress to make a card green. A failed scheduled process leaves the previous observation to age naturally; the existing independent freshness guardian can refresh the registered collector within its bounded policy.

Production updates checkpoint source and catalog independently. Restore only those exact inputs, wait for a current worker to finish naturally and rerun the native service; no application or VM restart is required. A failed fresh candidate can have its timer disabled, unit allowed to finish, and only its owned source/unit/config/output removed or its isolated guest gracefully removed. Never apply candidate deletion instructions to the live controller. The source honors separate catalog/output environment paths so an accepted production deployment is not forced into an unrelated directory migration.


For the owned NIC-free candidate only, `python3 verify_configured_isolated.py` exercises the actual public activation and collector under its dedicated identity, using the reviewed catalog. Every endpoint must remain unreachable/isolated/held, and absent inventory must not claim running guests. The test refuses any non-loopback interface. It writes a real negative observation and leaves that candidate configured; run the unconfigured acceptance first. This is a source/permissions and failure-behavior test, not production service or DNS acceptance.
