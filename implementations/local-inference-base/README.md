# Prepared inference guest: base OS and bootstrap recovery

[Forge-02 handbook](../../docs/infrastructure/forge-02.md) · [Platform inventory](../../docs/inventory/enterprise-20261027.md) · [Dated acceptance](verification.json)

DAEMON-LLM-01 is a **staged VM**, not a working model service. Its repaired Ubuntu 24.04.5 base OS booted successfully, with pinned-key SSH management, Docker, guest agent and SSH verified. No inference applications, models or containers were installed. It was cleanly shut down after verification and has automatic boot disabled. It is not included in the thirteen-host continuous Enterprise registry. Do not count it as commissioned security coverage or runtime AI.

## Placement and actual inputs

The VM uses Forge-02's local-lvm, 16 vCPU (two sockets/eight cores), 64 GiB fixed RAM, a 200 GiB virtio-SCSI disk and a tagged management interface. These are allocated guest resources, not dedicated physical CPUs or a measured inference-performance claim. Forge-02 is the Dell R430. No GPU was configured.

| Input | What it does | Evidence status |
|---|---|---|
| `build_vm.py` | Refuses an occupied VMID, checks quorum/headroom, downloads the official Ubuntu image and checksum, creates cloud-init seed, imports/resizes the disk and starts the new guest | Corrected reconstruction source; syntax-checked, not rerun as a fresh build |
| `site.example.json` | Explicit placeholders for reviewed image digest, static guest addressing, MAC and existing operations **public** key | Fill privately; no reusable private credentials in Git |
| `repair_base_guest.py` | Establishes the planned locked-password/key-only administrator before package-network dependencies; installs/verifies base packages, disables nginx, only then writes readiness | Exact deployed worker SHA in receipt; base acceptance passed |
| `daemon-llm-base-repair.service` | Bounded, retried one-time bootstrap repair after network-online; self-disabled by successful worker | Guest unit graph and actual execution verified |
| `recover_bootstrap_on_host.py` | Uses a clean guest shutdown, snapshot and explicit partition-offset mapping to repair only this new guest's Netplan/bootstrap inputs | Extracted on-host operation with added refusal guards; consolidated export was not rerun |

The initial guest was a running hypervisor process at a “No bootable device” screen. Its valid disk was missing from the boot order. After correcting disk boot, cloud-init still failed: the MAC match used uppercase characters, and the planned `operator` user collided with a pre-existing group of that name. The seed now normalizes the MAC and selects primary group `users`. A readiness marker written after a failed command gave a false success; the corrected bootstrap fails closed and writes the marker only after service checks.

Recovery also exposed a systemd ordering cycle when the repair was placed after `cloud-final.service`; that dependency was removed and the guest unit graph verified. These were guest boot/network/bootstrap changes. No host bridge, physical NIC, switch port, management VPN, firewall policy, other guest or password on protected infrastructure was changed.

## Reconstruct a new, absent base VM

Prerequisites: authorized root access on Forge-02, working quorum, `qm`, `pvesh`, `genisoimage`, `sfdisk`, `losetup`, ext4 tools and Python 3; existing `local` ISO storage and `local-lvm`; at least the source's 80 GiB free-memory and 300 GiB storage headroom. VMID 550 must be absent. The script deliberately refuses reuse rather than replacing a guest. Its site-specific host/VM/bridge/tag/resource assumptions must be reviewed before adapting to a different site.

```sh
cd implementations/local-inference-base
python3 - <<'PY'
from pathlib import Path
for p in Path('.').glob('*.py'):
    compile(p.read_text(), str(p), 'exec')
print('Syntax checked; no provisioning executed')
PY
sudo install -d -m 700 /var/lib/daemon/local-llm
# Fill ALL placeholders in a private copy. Supply a reviewed publisher image digest.
cp site.example.json /tmp/daemon-llm-site.json
# Edit /tmp/daemon-llm-site.json locally; use only the SSH PUBLIC key.
sudo install -m 600 /tmp/daemon-llm-site.json /var/lib/daemon/local-llm/site.json
rm /tmp/daemon-llm-site.json
sudo python3 build_vm.py
sudo qm config 550
sudo qm status 550
sudo qm agent 550 ping
sudo qm guest exec 550 -- cloud-init status --long
```

The builder requires the downloaded image to match both the current HTTPS publisher checksum and the separately reviewed `image_sha256`. An unavailable historical image or changed publisher digest is a **stop**, not permission to substitute a new OS silently. Detached publisher signatures were not verified by the original deployment; that provenance limit remains. The image itself is an external prerequisite and is not stored in this repository.

Expected configuration: `boot: order=scsi0`, intended 200 GiB disk, `onboot: 0`, matching lowercase MAC/static Netplan, locked-password `operator`, no web/inference workload. Do not publish the generated seed ISO, user data or private site file. Even though the seed carries only a public SSH key, it contains site addressing/identity.

After the guest agent responds, use it to check the OS, kernel, services and cloud-init result. Obtain/pin the guest's **public host key through the trusted hypervisor path** before first SSH; never disable host-key verification. Confirm `ssh`, `docker` and `qemu-guest-agent` are active, nginx is disabled, the account is locked, effective SSH password and keyboard-interactive authentication are off, and no inference/container workload exists. Do not treat `qm status: running` or one marker file as application acceptance.

## Site-dependent failed-bootstrap recovery

This is for the uncommissioned guest only. Stop if the guest is healthy, any application/data exists, the expected VM/disk differs, shutdown is not clean, partition layout is unfamiliar, an existing Netplan/repair file would be overwritten, or identity cannot be established. Do not use offline writable mounting on a live guest. The exported worker refuses a responding guest agent and requires exactly one Linux root partition with 512-byte sectors, ext4, and the expected guest hostname.

Correct the disk boot order only after verifying `scsi0` is the intended existing disk:

```sh
sudo qm config 550
sudo qm set 550 --boot order=scsi0
```

If the guest remains unconfigured and unavailable, the on-host worker consumes this reviewed source payload, not an uploaded shell command or credential:

```sh
python3 - <<'PY' > /tmp/daemon-llm-base-repair.json
import json, pathlib
print(json.dumps({'worker': pathlib.Path('repair_base_guest.py').read_text()}))
PY
sudo python3 recover_bootstrap_on_host.py < /tmp/daemon-llm-base-repair.json
rm /tmp/daemon-llm-base-repair.json
```

It creates a private checkpoint and Proxmox snapshot, resolves the actual storage device with `pvesm path`, maps the explicit partition offset/size, verifies the guest identity, installs narrowly scoped static networking and repair inputs, then unmounts/detaches before starting the guest. It never assumes `/dev/sdX` identity. The worker establishes the management account before Internet/package checks, uses signed Ubuntu repositories, verifies service/authentication readiness and self-disables after success. Failed repair state remains explicit; repeated failure is not a false ready marker.

## Rollback and commissioning

Before any rollback, keep this staging guest stopped and verify no useful workload/data has been added. Use the snapshot name recorded by the actual recovery checkpoint; do not guess it:

```sh
sudo qm shutdown 550 --timeout 60
sudo qm status 550
sudo qm listsnapshot 550
# Only after verifying the selected pre-repair snapshot and stopped state:
sudo qm rollback 550 '<VERIFIED_PRE_REPAIR_SNAPSHOT>'
```

Snapshot creation was verified. Snapshot restore was not exercised and is not a proven independent backup. No VM deletion or disk destruction is part of these commands.

Remain manual-start/stopped until application selection, service exposure, certificates, Wazuh/Fleet support, logging, backups/isolated restore, bounded update policy and continuous observer registration are accepted. The next commissioning stage must reconcile every relevant Phoenix consumer before enabling automatic startup. The base repair itself does not claim those capabilities or any runtime model inference.
