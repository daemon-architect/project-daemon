# Recovery status through the restricted inventory feed

[Inventory build](README.md) · [Native recovery lifecycle](../../../enterprise-runtime-acceptance/rotating-restores/README.md)

The same minute-based fixed inventory RPC carries the four native restore profiles and current CTRL identity proof. The controller's dedicated non-login `phoenix-inventory` account publishes both snapshots. The web process has no SSH key. This replaces a second five-minute publisher that used a general management identity to repeat an existing read; it adds no recurring unit, command input, forwarding permission or network peer.

## Source and trust boundaries

The root-owned fixed Forge reader already runs the native restore worker's read-only `status` command. The embedded canonical `restore_projection.py` now correlates the three fixed root-only receipt files and filters the result. It never runs a restore, guard cleanup, guest command or supplied caller input. Existing inventory RPC contract 1 stays compatible: this is an optional recovery envelope, and old readers/clients do not break. A new controller paired with an old reader honestly reports recovery unavailable until the fixed reader is upgraded.

The pure projection accepts exactly LOG, CTRL, Wazuh and MON with their fixed source VMIDs. Unknown fields are discarded. It requires safe timestamps, complete checks, isolation, cleanup, current CTRL identity and healthy native expiry/rotation before showing healthy coverage. Active owned work remains checking. A fresh inventory wrapper cannot refresh stale native evidence. Failed inventory transport retains the old inventory with an error and publishes recovery unavailable; it does not copy an old pass to a new observation time.

| Input or consumer | Current path |
|---|---|
| Canonical pure projection | `payload/opt/daemon/phoenix/api/restore_projection.py` |
| Fixed provider | `reader.py`, embedded script matching `infrastructure_inventory.py` |
| Native protected receipts | `/var/lib/daemon/enterprise-restore-assurance/{profiles,active,inventory-identity-recovery-current}.json` on Forge |
| Dedicated local outputs | `/var/lib/phoenix-inventory/{current,restore-assurance}.json`, service-owned, mode 0640 |
| Stable API consumers | Root-owned links under `/opt/daemon/state/phoenix/` |
| Existing schedule | `phoenix-inventory.timer`, every minute |
| Recovery API | `/api/v1/restore-assurance`, evidence older than 180 seconds is stale |
| Independent supervision | Existing `restore_assurance` contract points to `phoenix-inventory`, limit 180 seconds |

The browser's semantic version remains R69.12; its interface source did not change. API/provider changes and exact source provenance are versioned by Git. The added pure API module raises core source coverage from 93 to 94 files, and installed base/model/service application coverage to 103. No root management key enters a new controller merely to display recovery status.

## Fresh reconstruction

Use Debian 13/Python 3.13 and the accepted base/model/local brokers. Follow the existing pinned inventory identity bootstrap; the source-restricted forced-command provider must be installed from the matching source. Verify its code and canonical projection before authorizing it:

```sh
python3 build_reader.py
PYTHONPATH=../../payload/opt/daemon/phoenix/api python3 -m unittest test_inventory_transport -v
python3 install.py --unconfigured
python3 verify_installed.py
```

The fresh installer now creates both protected state files and both consumer links. It installs no separate recovery SSH publisher. Unconfigured mode has deny-all egress and no provider identity; both inventory and recovery remain explicitly unavailable. Existing unexpected consumer files require exact reviewed checksums; production installations must use the separate coherent upgrade path, not the fresh installer.

To activate, supply the protected inventory key/config/host pin using the existing provisioning workflow and run `activate.py`. The provider accepts no arbitrary remote command. On an old fixed reader inventory may be current while the optional recovery envelope remains unavailable. Require the real deployed provider acceptance before declaring that view reconstructed.

## Existing-install migration

Checkpoint the API/collector/projection/fixed-reader sources, effective units, monitoring registry, old recovery snapshot, consumer links and ownership. Keep the management identity unchanged. Upgrade the compatible fixed reader first, then the controller source and projection. Confirm a real current RPC under the dedicated identity, all 41 configured guests unchanged and all four native profiles with current CTRL proof. Let the old standalone publisher finish naturally, then disable only its timer. After the first dedicated output passes, atomically switch the stable recovery consumer link to it. Preserve the old file/source/config/unit as a rollback checkpoint.

Install the matched API source and monitoring registry, reload the API to load its three-minute bound and the control exporter to load its source registry. This may briefly reconnect Phoenix clients; it changes no password/session material, network, VM state or other application. Source-file installation is not enough: require a later automatic inventory cycle, the expected future deadline, independent watcher health, the actual API, operator details and old timer disabled with no running publisher.

## Acceptance and failure controls

Unit tests cover cohort/clock/identity/isolation, malformed and unknown fields, active work, legacy missing extension, transport failure retention and no freshening of old health. `build_reader.py` checks exact script equality and canonical projection embedding. On the real provider, require the fixed command to replace a caller-supplied command and continue denying forwarding.

The [isolated API verifier](verify_recovery_api_isolated.py) requires an owned NIC-free read-only candidate and a separately supplied root-only password file. It temporarily writes only candidate telemetry to prove that the installed HTTPS API expires 181-second evidence and accepts a current observation, then restores the original unavailable file bytes/owner/group/mode exactly:

```sh
python3 verify_recovery_api_isolated.py --password-file /root/protected-test-password
```

This uses explicit test fixtures; it is not a production recovery or health result. Fresh installed/unconfigured checks, actual graceful candidate reboot, source hashes, real browser views and cleanup require their own dated acceptance. Production migration and exact-Git clean acceptance are pending until their receipts are published.

Stop on a changed protected identity, wrong cohort, unexpected source/disk/power change, widened authority, unavailable current proof, unsafe link/permissions, stale deadlines or output that claims health without its source. No service/VM should be restarted to hide a failed recovery check.

## Rollback

Wait for the dedicated collector to finish, verify current component hashes and restore the matching checkpointed API/collector/projection/fixed-reader/registry set and original snapshot/link layout. Restore old file ownership/modes, reload the API/control exporter and re-enable the previously enabled standalone publisher timer only when that rollback source/config/identity is intact. Verify an actual later publication and dependent views. Do not reset keys, change the native restore schedule, erase evidence or resurrect a copied old timestamp as new health.


**Shared-producer recovery:** inventory and recovery views now share the same collector. The guardian combines the existing per-view attempt history into a per-producer cooldown/daily budget, preventing a quick failure from queuing that collector twice. This also applies to existing multi-view producers. It preserves history, the fifteen-minute cooldown, three-attempt daily limit and observation-only recovery scope.
