# Atlas network definitions

[Controller installation](../../README.md) · [Inventory and authority](../inventory/README.md) · [Screenshots](SCREENSHOTS-20261101.md)

Atlas → **Networks** opens the actual network definitions at the current focus. All shows five segments; Enterprise shows Management VLAN 80 and Services VLAN 20, with Range 60, Sandbox 160 and DMZ 70 available separately. Expand a segment to inspect its configured purpose, bridge, subnet and actual guest NIC attachments. A dual-homed guest can belong to two segments; templates are excluded, and stopped guest definitions remain explicitly stopped. The scope filter never substitutes a guessed subnet for real NIC membership.

These are **site definitions**, not packet-forwarding observations. Configuration has no observation clock and cannot make a link appear up. Member power requires fresh successful inventory; missing/stale/future inventory remains unverified. Caladan's four-member 802.3ad definition is distinct from the native link-evidence file and negotiated per-member status. No switch, route, firewall, DHCP or guest NIC changes occur in this component.

## Implementation and prerequisites

Debian 13, Python 3.13, the accepted Phoenix base and current inventory-provider consumer path. The runtime renderer is embedded in `command.js` because `/next/` deliberately serves only an explicit asset allowlist. This adds no dependency, HTTP request, API endpoint, resident worker or service restart. `network_context.js` is the canonical two-export pure module; `build_context.py` generates and verifies its marked bundle. The source count remains 93 core files, not 94. Rebuild the frontend only from the reviewed source:

```sh
python3 build_context.py --target ../../payload/opt/daemon/phoenix-next/web/command.js --check
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```

The JS contracts run through the [standalone Chromium harness](../../tests/BROWSER-CONTRACTS.md) using an already available browser environment. No browser fixture is represented as a live topology.

## Configure a fresh controller

Install the base, local brokers and provider plumbing first. Copy `site.example.json` to a protected site-specific file, review every segment/asset, and run on the candidate as root from this directory:

```sh
python3 install_site.py --source /root/protected-provision/atlas-site.json
python3 install_site.py --source /root/protected-provision/atlas-site.json --check
runuser -u phoenix-web -- test -r /opt/daemon/state/phoenix/network-topology.json
```

`site_definition.py` rejects unknown fields, public addresses, duplicate segment identities, a gateway in a host-only definition, out-of-subnet assets, observed-state fields and unsupported evidence paths. This does not replace publication review or establish reachability. Never place authentication material or externally identifying addresses in a site definition.

An existing definition requires its exact reviewed digest and a protected checkpoint:

```sh
sha256sum /opt/daemon/state/phoenix/network-topology.json
python3 install_site.py --source /root/protected-provision/atlas-site.json \
  --expected-current-sha256 '<REVIEWED_CURRENT_SHA256>'
```

The atomic installer preserves existing mode/ownership, refuses symlinks and concurrent changes, and records any prior definition under `/var/backups/daemon/atlas-site-*` with root-only checkpoint permissions. A fresh definition is world-readable nonsecret metadata, mode 0644. No process is restarted.

## Acceptance, stop and rollback

Require exactly the reviewed segments; verify All and each environment, service guests on VLAN 20, management guests excluded from that segment, multi-NIC membership, expanded detail stability during polling, keyboard close/focus, readable mobile labels and no overflow or JS errors. A fresh NIC-free controller must show definitions while observed inventory remains unavailable. Installed static data must survive that candidate's graceful reboot; this is distinct from live provider acceptance.

[Actual deployed desktop/mobile checks](ui-acceptance-20261101.json) and [JS contracts](contracts-20261101.json) are dated 1 November. The reviewed captures show the actual deployed inventory, not fixture graphs. The [exact-Git isolated installation](verification-clean-20261101.json) passed 61 native checks, 102 installed application hashes, pinned assets and six real browser workspaces plus the five-segment Atlas inspector. A real graceful reboot preserved the metadata and returned native API, brokers, provider timers and fresh evidence. The real service observer remained unreachable/held/isolated without false healthy results; the owned guest and credential seed were removed. The read-only calendar-verifier correction is separately hash-identified from installed application sources. Prior clean-build receipts retain their original scope/source.

Stop on source/bundle mismatch, wrong segment or membership, unexpected live-state claims, changed addresses/policy or hidden/unreadable detail. Preserve the production source checkpoint. To roll back an existing metadata change, first confirm the installed digest is still the one being reverted, then restore only the exact root checkpoint file to its original path/mode/owner using an atomic replacement; verify the original digest and all consumer views. A fresh candidate without a prior definition can remove only the exact installed definition after verifying its digest. For a frontend rollback restore the matching `command.js`, `index.html` and `assurance.js` set, preserving ownership and cache version coherently.


The [isolated verifier](verify_isolated.py) runs as root inside the owned NIC-free candidate at `/root/phoenix-kit`; it checks the real installed file, consumer and unconfigured inventory. Run `python3 /root/phoenix-kit/providers/network-definitions/verify_isolated.py` after installation and after the candidate boot. This fixed acceptance path is not a general production deployment command.
