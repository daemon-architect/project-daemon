# Cluster rebuild evidence and security applicability

System context: [forge-01](../../../docs/infrastructure/forge-01.md) · [forge-02](../../../docs/infrastructure/forge-02.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

Collected October 25, 2026 through the deployed Proxmox API and established SSH. This closes the current guest resource/dependency inventory gap; it does not claim a complete clean-room rebuild.

## Start here

- [Readable guest resource and OS table](GUESTS.md): all 41 guests, with verified OS versions for all 11 running guests.
- [Complete structured inventory](cluster-inventory.json): both nodes, ten storage definitions, firmware, CPU/memory, disk slots/storage IDs, startup order and bridge/VLAN dependencies.
- [Live Forge-02 bond evidence](bond-verification.json): configured membership is not proof of carrier.
- [Read-only collector source](collect_cluster.py) and [sanitization regression tests](test_collect_cluster.py).
- [Exact-plan AppArmor tools installation](install_apparmor_tools.py) and [live acceptance](apparmor-verification.json).

## Network dependency reconstruction

```mermaid
flowchart LR
  F1[Forge-01 nic5] --> B1[Forge-01 vmbr0: VLANs 10 through 80]
  B1 --> M1[Management VLAN 80]
  B1 --> G1[Tagged production and Range guest NICs]
  TAP[Forge-01 nic1] --> CAP[vmbr1 capture bridge]
  CAP --> ARG[Argus capture NIC]
  E1[eno1: carrier up, 1 Gbps] --> BOND[Forge-02 bond0: LACP]
  E2[eno2: carrier up, 1 Gbps] --> BOND
  DOWN[Six other configured members: carrier down] -.-> BOND
  BOND --> B2[Forge-02 vmbr0: VLANs 10 through 80]
  B2 --> M2[Management VLAN 80]
  S1[Forge-01 vmbr2: VLAN 160, no uplink]
  S2[Forge-02 vmbr2: VLAN 160, no uplink]
```

The two vmbr2 bridges are separate host-local networks. Matching names do not make them connected. Forge-02 has no vmbr1 capture counterpart. Its API lists eight bond members; `/proc/net/bonding/bond0` confirms only eno1/eno2 have carrier, both in aggregator 1. API `active` flags must not be presented as physical carrier evidence. No bond or switch settings changed in this collection.

Both nodes report Proxmox 9.2.21. The resource API reports 56 logical CPUs on Forge-01 and 48 on Forge-02. Guest CPU topology and configured CPU model are recorded separately: a `host` CPU guest requires compatibility review before relocation.

Storage IDs are cluster configuration, not proof that a particular node may write to them. The VM NFS store remains Forge-01 scoped, as do existing CIFS backup/baseline stores. Node-local `local-lvm` is different storage on each host despite identical IDs. Follow the established off-host storage acceptance before relocating guests. Directory-mapping and passthrough dependencies are counted but their target paths are intentionally omitted; separate sanitized templates are still required.

## Reproduce the inventory

On an authorized Proxmox node with cluster read access:

```sh
python3 collect_cluster.py > cluster-inventory.local.json
python3 -B -m unittest discover -s . -p test_collect_cluster.py
```

Only GET operations are issued. The collector does not start guests or create console sessions. It queries OS information only for running, non-template guests with an enabled guest-agent setting. The included snapshot also contains three explicitly labeled SSH supplements for Argus, issuing CA and LOG, where guest-agent OS queries were unavailable. A fresh collector run alone will not reproduce those SSH supplements.

For an authorized running guest lacking QGA, run this locally on that guest and associate the result with its verified inventory identity:

```sh
python3 - <<'PY'
import json, pathlib, subprocess
allowed = {'ID', 'VERSION_ID', 'PRETTY_NAME'}
r = {}
for line in pathlib.Path('/etc/os-release').read_text().splitlines():
    if '=' in line:
        k, v = line.split('=', 1)
        if k in allowed: r[k] = v.strip('"')
print(json.dumps({'os': r, 'kernel': subprocess.check_output(['uname', '-r'], text=True).strip()}))
PY
```

Do not equate configured `ostype` or a VM name with an installed OS version. Offline versions remain MISSING until independently inspected. No powered-off guests were started for this report.

## Ordered rebuild use and stop conditions

1. Rebuild and validate the physical network, management path, DNS/time and NAS pools/keys using their existing component runbooks. This inventory contains no credentials or recovery keys.
2. Install/join the hypervisors using the published cluster procedure. Validate quorum and witness before disruptive work.
3. Recreate bridges/storage under the recorded node scope. Stop if a required VLAN, capture uplink, storage export or external mount mapping is unavailable. Do not infer cross-host access from identical IDs.
4. Restore a guest into an isolated target first. Match firmware, EFI/TPM presence, CPU model/topology, disk slots, boot order and NIC model/VLAN from the inventory; retain the original backup. This is a dependency checklist, not authorization to recreate production identities on a live segment.
5. Validate guest OS, disk/mount integrity, service health, DNS/certificates and monitoring delivery before enabling production networking/autostart. Use the published isolated restore verifier and acceptance receipts.
6. Rollback means stop/isolate the failed replacement and retain the original guest and backup. Do not overwrite source disks or automatically change active storage scopes.

A complete Phoenix bootstrap, all application/service dependencies, safe mapping templates, stopped-guest OS evidence and full environment rebuild acceptance remain outstanding. Physical appliance inventory and Arrakis's native witness VM are separate from this Proxmox inventory.

## Focused security remediation

Phoenix already had AppArmor installed and enabled but lacked its management utilities. The exact native APT plan installed only `apparmor-utils`, `python3-apparmor` and `python3-libapparmor`, all version 4.1.0-1 from the configured Debian repository. No package upgrades/removals, policy changes or reboot were performed; SSH, audit and Wazuh remained active. Native signature validation remained enabled.

Execute `sudo python3 install_apparmor_tools.py` only on the reviewed Debian baseline with that exact candidate version, existing scheduled-update lock directory and AppArmor enabled. It rejects a different install plan and records the native transaction under `/var/lib/daemon/security-hardening/`. This is intentionally a one-time exact-version procedure; do not blindly change pinned versions when rebuilding later.

To inspect profile counts without changing enforcement:

```sh
sudo aa-status --json
```

Acceptance reported 8 enforcing, 23 complain-mode and 76 unconfined profiles. These are profile counts, not percentages of protected services. Do not force all profiles into enforcing mode: service-specific profiling and tests remain necessary. Rollback of these diagnostics packages, if needed, requires a reviewed `apt-get -s remove apparmor-utils python3-apparmor python3-libapparmor` plan with no additional removals; never remove the AppArmor engine or use broad autoremove merely to reverse this change.

Other reviewed SCA findings require applicability review: CTRL and LOG have no sudo binary or sudo files; an absent historical password file is not an insecure existing file; a time-sync control for one daemon does not establish that another active implementation is broken. Findings and native scores remain unchanged rather than being suppressed or inflated.

## Retention follow-up

The separate seven-day BACKUP policy remains enabled and excluded from the general 30-day recursive task. Its first midnight run had not occurred at this observation. All five existing recent snapshots remain.

Three stopped recovery guests each have 12 archives. A five-copy preview would select seven removals per guest, but six selected archives per guest carry recovery/protection references. Those groups were preserved; retained-file success logs alone do not justify deleting referenced recovery artifacts. Missing-VM archives and the tiny diskless Phoenix canary backups require separate identity/dependency resolution. No new archive deletion or reclaimed-space claim is made.
