# Shared storage network evidence

System context: [arrakis](../../docs/infrastructure/arrakis.md) · [caladan](../../docs/infrastructure/caladan.md) · [relayx](../../docs/infrastructure/relayx.md) · [phoenix](../../docs/infrastructure/phoenix.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

Deployed and browser-verified on 18 October 2026. Phoenix Network Atlas and Storage use one graphical pane for RelayX, Arrakis and Caladan. The pane renders current NAS observations, dated switch mappings and expandable interface evidence. It is not a throughput benchmark.

[![Physical storage paths including Forge](../../docs/diagrams/storage-paths.svg)](../../docs/diagrams/storage-paths.svg)

**24 October documentation correction:** Forge uses `vmbr0.80 → vmbr0 → nic5 → RelayX sfp-sfpplus4`, negotiated at 10 Gb/s full duplex. [Actual host/switch evidence and protocol path](../../docs/showcase/architecture.md#2-physical-storage-transport). This is a documentation diagram; the live Phoenix component described below is unchanged and its old dotted relationship remains a known UI limitation.

<details><summary>Historical 18 October Phoenix screenshot</summary>

![Historical shared storage pane](../../docs/screenshots/phoenix-shared-storage.png)

</details>

## Operator workflow and actual paths

Open Network Atlas (`/#topology`) and inspect **RelayX → Arrakis & Caladan**. Expand either NAS evidence section or open its service entry. Arrakis is observed on `eno1 → vlan80`, with a recorded RelayX `sfp-sfpplus3` mapping and 10 Gb negotiated speed. Its separate link-up `eno3` has no IPv4 address and is not established as failover. Caladan has four observed 1 Gb LACP distributing members: `eno4/ether35`, `eno1/ether36`, `eno3/ether39`, `eno2/ether40`. Four members provide aggregate capacity across flows; one flow is not 4 Gb. A dotted Forge connection denotes logical storage access, not another physical cable.

Green means current NAS carrier or distributing membership. Down is red, unavailable/stale is gray, and a link-up nonparticipating member is dashed teal. Switch-port mappings are dated observations, not continuous switch polling. This distinction prevents NAS freshness from implying current switch-port verification.

## Implementation trace

1. CTRL's `daemon-arrakis-network.timer` schedules the [collector](collector.py) every 60 seconds, starting 45 seconds after boot.
2. The collector uses existing pinned SSH access to run [observe.py](observe.py) on Arrakis. Kernel interfaces, VLANs, addresses-as-booleans, routes and counters are read without active tests. No addresses or MACs are emitted.
3. Results are written atomically to `/opt/daemon/state/phoenix/arrakis-network-current.json` and merged into `security-improvements-current.json` under a shared publication lock.
4. The existing authenticated `/api/v1/security/improvements` response supplies `arrakis_network`; the existing Caladan network collector supplies `state.cache.caladanNetwork`.
5. [shared-panel.js](shared-panel.js) renders the one-pane SVG. [panel.js](panel.js) supplies Arrakis's expandable evidence; the existing `caladanStorageFabric()` supplies Caladan's details. These are integration fragments, not a standalone application.
6. Evidence older than 180 seconds loses its current-state indication. Source failure also invalidates freshness. Tables scroll horizontally on small screens without making the entire page overflow.

## Deployment and recovery contract

Target: existing Linux CTRL/Phoenix, with Python 3, systemd, established pinned root SSH to the NAS, and an existing `security-improvements-current.json`. Do not create broad firewall access or disable host-key validation to satisfy prerequisites. Private configuration `/etc/daemon/arrakis-network.json` is root-readable and supplies `address`, `storage_consumer`, `switch_mapping`, `switch_mapping_verified_at`. Substitute verified local values; do not publish addresses or authentication material.

Deployed destinations:

| Source | Installed path |
|---|---|
| observe.py | `/usr/local/lib/daemon/arrakis-network-observe.py` |
| collector.py | `/usr/local/sbin/daemon-arrakis-network` |

The oneshot service runs `/usr/bin/python3 /usr/local/sbin/daemon-arrakis-network`, with `TimeoutStartSec=45`, `UMask=0077`, and `Nice=10`. Its timer has `OnBootSec=45`, `OnUnitActiveSec=60`, and `WantedBy=timers.target`. Both scripts are root-owned mode 0700; configuration is mode 0600.

Read-only acceptance commands on CTRL:

```sh
systemctl status daemon-arrakis-network.timer --no-pager
systemctl show daemon-arrakis-network.service -p Result -p ExecMainStatus
python3 -m json.tool /opt/daemon/state/phoenix/arrakis-network-current.json
```

Expected: active timer, successful most recent service, available current NAS observation and the actual route/VLAN parent. Stop deployment if SSH identity, mapping, JSON schema, or source freshness is uncertain. The UI must say unavailable instead of inventing a path.

The deployed frontend release is `shared-storage-1792373004352306870`; its immediate predecessor is `arrakis-network-1792372728409581373`. Roll back by atomically repointing `/opt/daemon/phoenix-next/web` to the verified retained predecessor, retaining its assets and cache version. No API restart is needed. Disable only `daemon-arrakis-network.timer` if the collector must be withdrawn. Do not alter interfaces, bonds, switch ports or migration workers as a UI rollback.

## Verification and limits

[Live browser receipt](../../evidence/2026-10-18-shared-storage-browser.json): authenticated deployed page, single diagram, both NAS systems, four member labels, expandable evidence, no JavaScript errors, mobile page overflow absent, and stale evidence loses healthy indication before live observations are restored. The screenshot uses real observations; the stale test used a temporary browser-only response override and was not captured as live evidence.

No NAS links were disconnected and no failover test was performed. Counters are cumulative, not rates. Caladan switch mappings remain the previously established mapping. The NAS collector does not authenticate to RelayX on every refresh. Complete Phoenix deployment remains dependent on its existing application and collectors; this directory preserves the specific implementation added here.
