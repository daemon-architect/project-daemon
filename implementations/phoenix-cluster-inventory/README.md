# Phoenix R68: cluster-wide host inventory

System context: [forge-01](../../docs/infrastructure/forge-01.md) · [forge-02](../../docs/infrastructure/forge-02.md) · [phoenix](../../docs/infrastructure/phoenix.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

The earlier inventory returned all guest resources but only Forge-01's host and storage observations. R68 adds `hosts[]` from the live Proxmox `/nodes` API and shows each member in Machines and Storage. Existing guest records, authorization and recovery data are preserved. Shared storage appears per host and is explicitly not additive capacity.

## Files and dependencies

- `collect-hosts.py`: additional collector logic, executed alongside the existing read-only Proxmox inventory script. Per-host fields are allowlisted; VM notes and credentials are excluded.
- `panel.js`: actual deployed UI extension. Stale inventory cannot report current host availability. No power, migration or HA controls are enabled.
- `install.py`: controller-side installer, candidate live collection, syntax checks, protected checkpoint and release switch.
- `browser-verification.json`: dated alongside the deployment receipt; real authenticated browser checks of both views, not mock data.
- `deployment.json`: exact deployed paths and acceptance results.

Target: existing Phoenix controller with the R67 deployment at `/opt/daemon/phoenix-next/web`, Python 3, Node.js syntax checker, systemd `phoenix-inventory.service`, existing read-only pinned SSH access to Proxmox, and `/opt/daemon/phoenix/api/infrastructure_inventory.py`. The collector requires read permission for `/nodes`, each node's status, network and storage. Both cluster nodes must be online for this installation's acceptance gate. Production credentials remain in the protected store; no credentials are supplied by this repository.

This is a reproducible R67-to-R68 overlay, **not a complete clean Phoenix installer**. The current source/configuration separation and independent clean-build acceptance remain reconstruction gaps. The site-specific two-member acceptance gate must be deliberately adapted for a different cluster; it must not be silently removed.

## Install

Copy this directory to the controller through your established authorized administration path, preserving the three source files together. Review the installer first, then run:

```sh
cd /path/to/phoenix-cluster-inventory
python3 -m py_compile install.py
node --check panel.js
sudo python3 install.py
```

The installer refuses an unexpected baseline or existing R68 release. It collects a candidate inventory before modifying production, requires both Forge members online with storage and existing guests, retains the original module, checks JavaScript syntax, refreshes only the inventory collector, and atomically switches the static release symlink. No Proxmox host, guest, API or application restart is required. It does not install software.

## Acceptance

1. Sign into Phoenix and open Machines. Both Forge members must appear under Physical hypervisors with distinct resource observations.
2. Open Storage. Both must appear under Storage by hypervisor, with per-host storage availability and the shared-capacity warning.
3. Check the browser console for errors and verify existing guest controls still follow their existing authorization.
4. Inspect the collector without printing its raw inventory: `systemctl is-active phoenix-inventory.timer` and `systemctl show phoenix-inventory.service -p Result`.
5. Stale/unavailable inventory must show unknown availability; neither membership nor installed packages imply HA or successful patch activation.

Recorded acceptance: both views passed in the deployed authenticated browser, zero JavaScript errors, 41 guest records preserved. Host observations were independently distinct: Forge-01 approximately 252 GiB RAM, Forge-02 approximately 189 GiB RAM. No failure, migration or guest restore test was performed.

## Rollback and stop conditions

The deployment receipt identifies the protected checkpoint and previous release. If candidate collection, schema expectations or syntax checks fail, stop and inspect the failing gate. Never replace a newer collector with this older baseline.

For rollback of this exact deployment, restore `infrastructure_inventory.py` from the recorded checkpoint to `/opt/daemon/phoenix/api/infrastructure_inventory.py`, atomically point `/opt/daemon/phoenix-next/web` back to the recorded previous release, and start `phoenix-inventory.service`. Verify the previous UI and collector result. Keep checkpoints and historical receipts. No host reboot is involved.

## Remaining integration scope

R68 closes the physical-machine and per-hypervisor storage gaps. Atlas/model, service catalog, Wazuh/Fleet coverage and encrypted configuration-backup observations were integrated earlier. Guarded hypervisor package automation, detailed operations/placement acceptance and the full across-workspace audit remain separate work; this release does not claim those are complete.

## R68.1 Atlas correction

The cross-workspace browser check found that Atlas used a fixed physical-service list. `patch-atlas.py` adds cluster-member services by matching the observed node name to the service host, preserving the existing physical appliances and service authorization. This prevents the new host from silently disappearing from the map.

After the R68 installation above, run `sudo python3 patch-atlas.py` on the controller. It requires the R68 baseline, keeps that complete release for rollback, validates JavaScript, and switches only static files to R68.1. Revert its recorded symlink to R68 to undo this addition. No host, guest or service restart is involved.

Deployed browser acceptance now verifies Forge-02 in Atlas, Machines, Storage and Services, plus its verified dependency/backup records. Zero JavaScript errors. This fixes display coverage; it does not claim guarded hypervisor updates, automatic HA, placement acceptance or independent clean rebuild are complete.

## R69.1 storage scope acceptance

The placement audit found that Proxmox lists cluster storage definitions even when they are disabled or restricted on the queried node. These are not necessarily failed mounts. `patch-storage-scope.py`, run as root on the controller after R69, preserves the previous release and excludes disabled definitions from availability tables while showing their count explicitly. It changes only Phoenix static presentation, not mounts, NAS exports or Proxmox storage permissions.

The deployed browser shows eight enabled storage targets on Forge-01 and four on Forge-02, with zero JavaScript errors. Forge-02 remains visible in Atlas, Machines, Services and the dependency/backup model. Roll back the static symlink to the previous release recorded in `storage-scope-deployment.json` if needed.

Read-only placement checks also found that Forge-02 has no physical capture bridge corresponding to Forge-01's vmbr1. Both hosts' VLAN 160 vmbr2 bridges are local-only; equal VLAN numbers do not create connectivity between these isolated bridges. Management/routed VLAN bridges have matching allowed VLANs, but this is configuration evidence, not a successful guest migration or end-to-end VLAN test. Keep existing guest operations on their observed host until placement acceptance exists. No guest was moved or network/storage access broadened during this correction.


Guest placement preparation also requires the [node-aware guest inventory overlay](../phoenix-node-inventory/README.md), which removes Forge-01-only configuration and guest-agent routing.
