# Pinned, unprivileged inventory collection

[Controller build](../../README.md) · [Model consumers](../model/README.md) · [Encrypted reader backup](config-backup/README.md)

The browser reads a snapshot, never an SSH identity. Once a minute, a dedicated non-login `phoenix-inventory` process connects to one pinned hypervisor. Its source-restricted Ed25519 key can execute only the root-owned fixed reader. The reader ignores caller commands and stdin, captures an allowlist of Proxmox configuration, queries guest interface addresses, storage/mount relationships and native restore status, and returns a versioned observation. Guest notes and secret configuration fields are excluded. No guest command execution or host operations are exposed through this identity.

The collector runs without Linux capabilities, with a read-only system, hidden home/secret paths, one writable output directory and service-scoped egress limited to the configured hypervisor. Root owns the immutable key, host pin and transport configuration; only the dedicated inventory group can read them. The web account cannot. API, Atlas, model and recovery consumers retain the established snapshot path through a root-installed symlink. A failed or future-dated observation never becomes fresh evidence; failure retains the last actual snapshot and marks it stale. Guest loopback bind aliases are not advertised as real network interfaces.

## Platform and dependencies

The accepted production RPC used Proxmox VE **9.2.24**, kernel **7.0.14-25-pve**, and the existing Debian controller. Fresh reconstruction uses Debian 13/Python 3.13/systemd/OpenSSH client after the base controller installation. Forge needs Python 3, `pvesh`, `ip`, `bridge`, `findmnt` and the separately installed native enterprise restore assurance worker. Missing optional queries are reported as errors, not invented. This reader supports the current single approved node identity; another node requires an explicit policy/schema review.

## Bootstrap in order

Start with an accepted read-only base. Supply management addresses and trusted host-key material locally; do not obtain trust by accepting a live `ssh-keyscan` result. On the controller, from this directory:

```sh
apt-get install --yes openssh-client
python3 build_reader.py
python3 provision.py controller \
  --host '<HYPERVISOR_PRIVATE_IPV4>' --node forge-01 \
  --known-hosts-file /root/protected-provision/trusted-known-hosts
```

The command refuses existing credentials. It creates the dedicated account, root-managed group-readable credentials and strict `transport.json`; the generated private key stays on this controller. Transfer **only** `id_ed25519.pub`, `reader.py` and `provision.py` through the existing authenticated administration path to a root-only provisioning directory on the hypervisor. For example, with a separately authorized provisioning SSH configuration:

```sh
scp -F /root/protected-provision/ssh_config \
  /var/lib/phoenix-inventory/private/id_ed25519.pub reader.py provision.py \
  forge-provision:/root/protected-provision/
```

On the hypervisor, from that protected directory, use the digest printed by `build_reader.py`:

```sh
python3 provision.py hypervisor \
  --controller-address '<CONTROLLER_PRIVATE_IPV4>' \
  --reader-source reader.py --reader-sha256 '<REVIEWED_READER_SHA256>' \
  --public-key-file id_ed25519.pub
```

The provisioner supports the canonical Proxmox authorized-key symlink, appends under a local lock and verifies the exact previous file prefix. It refuses a conflicting managed key rather than replacing other access. It does not change SSH password authentication. Then activate on the controller:

```sh
python3 install.py
systemctl is-enabled phoenix-inventory.timer
systemctl show phoenix-inventory.service -p User -p Group -p SupplementaryGroups \
  -p NoNewPrivileges -p CapabilityBoundingSet -p ReadWritePaths -p IPAddressAllow
```

The installer refuses an existing unit. A previously generated snapshot requires `--replace-snapshot-sha256 '<REVIEWED_SHA256>'`, with a protected checkpoint retained. An established production service needs a coherent source/unit checkpoint and migration; do not overwrite it with the fresh installer. Production migration retained the old key/configuration as rollback inputs and required the old writer to finish naturally before the consumer-link change.

## Acceptance

```sh
PYTHONPATH=../../payload/opt/daemon/phoenix/api python3 -m unittest test_inventory_transport -v
python3 build_reader.py
systemctl start phoenix-inventory.service
systemctl show phoenix-inventory.service -p Result -p ExecMainStatus
python3 - <<'PY'
import json,pathlib
p=pathlib.Path('/opt/daemon/state/phoenix/inventory-current.json')
d=json.loads(p.read_text())
assert p.is_symlink() and d['transport_contract']==1
assert d['status']=='current' and not d.get('error')
print({'current':True,'guests':len(d['guests']),'restores':len(d.get('restore_verifications',[]))})
PY
runuser -u phoenix-web -- test ! -r /var/lib/phoenix-inventory/private/id_ed25519
```

Wait for a later autonomous timer cycle, then verify authenticated deployed inventory/Atlas and native recovery records. Compare guest identities and relationships with the pre-change observation. Test a supplied SSH command and forwarding against the dedicated key: the command must be replaced by the fixed reader; forwarding must be refused. Do not run these negative controls against a general administrator key.

[Production deployment](deployment-20261101.json) records the actual nonroot process context, 41 guests, four restore records, unreadable credentials and unchanged consumers. [RPC controls](rpc-acceptance-20261101.json) record forced command and forwarding denial. The egress negative control used a separate transient process with the same IP policy and a before/after reachable non-peer; it is not a packet-level firewall trace. Existing-instance deployment acceptance is distinct from a fresh authenticated connection to production.

## Stop, failure and rollback

Stop if host trust, source identity, exact contract, output ownership, user/group, guest identity set or freshness differs; do not add a broad root-key fallback. A collector failure leaves explicit stale data and a failing native result. The systemd unit is bounded to 50 seconds; remote queries have individual bounds and the transport has 45 seconds.

For a fresh failed candidate, disable its inventory timer, gracefully wait for the current unit to finish, stop the unit and retain a bounded nonsecret failure receipt. Remove only the candidate's exact tagged authorization after checking the complete expected public key and forced command. Preserve all other keys. Remove candidate credentials only after no scheduled consumer references them. Restore the exact checkpointed source, unit/drop-ins, file/link layout and prior mode for an existing installation, reload systemd, then verify the legacy native timer and API again. Do not restore historical data as current health or remove another service's account.

## Stage without connecting a production provider

For a clean isolated build, `python3 install.py --unconfigured` installs the same service account, consumer link and native timer with deny-all egress. There is no key or populated transport mapping; a unit condition prevents collection and the real web reader shows **unavailable**, never a synthetic healthy inventory. Run `python3 verify_installed.py` to verify those boundaries. The cold-build test exercises this path without connecting the candidate to production.

To activate that staged installation later, complete the controller/hypervisor provisioning above, then run `python3 activate.py` rather than rerunning the fresh installer. Activation accepts only the exact untouched unconfigured unit/policy, adds the single validated peer and requires a real current RPC. Failure restores deny-all egress. It does not modify the API mode or enable operator actions.


The [exact-Git cold build](verification-clean-20261101.json) passed 39 native checks, 101 installed source hashes, pinned assets and six real browser workspaces. A real graceful reboot returned the API, local brokers, model/case generation and inventory timer automatically. Native acceptance repeated on fresh postboot evidence; the guest and credential seed were removed. The unconfigured inventory stayed unavailable and no production identity entered the candidate. The live RPC and deployed UI receipts above provide different, explicitly separated proof.


## Recover the protected collector identity

The normal controller VM backup must include `/etc/daemon/phoenix-inventory`, `/var/lib/phoenix-inventory/private`, the dedicated account/group and the effective native service policy. The [post-provisioning controller checkpoint](controller-checkpoint-20261101.json) completed under the existing snapshot/zstd policy and retained five copies. Key material is inside protected backup storage and is never in this repository. Its actual restore passed the separate acceptance below.

After the native restore harness proves exact ownership, no hypervisor NICs, automatic boot disabled and the intended current CTRL backup, run `verify_restored_identity.py` **inside that owned copy**. It validates protected transport ownership/schema, compares the private/public pair locally without returning either key, verifies the dedicated account, checks web credential denial, consumer-path continuity and native peer-only policy. It never connects to the provider. The helper alone does not establish VM identity, backup freshness, boot or cleanup; those are the harness’s responsibility. Stop on any false result.


### Current identity restore accepted — 1 November

The [current protected checkpoint](identity-recovery-20261101.json) passed actual native restore, application/TLS/session checks and all seven identity checks in the owned NIC-free copy; cleanup removed the copy. The public identity matched the current production reference inside protected memory, without returning either key or reference. [Correction and limits](identity-probe-correction-20261101.json) distinguish the first failed root-keygen probe from the successful service-identity probe and repeat test. [Publisher source, exact commands and rollback](../../../enterprise-runtime-acceptance/rotating-restores/IDENTITY-RECOVERY.md) integrate the receipt into real Phoenix CTRL detail. At that dated milestone the separate five-minute publisher verified exact run/backup/cleanup correlation. The [current restricted minute feed](RESTORE.md) now owns that observation; the native lifecycle and correlation rules are unchanged.


[Native rotating identity acceptance](../../../enterprise-runtime-acceptance/rotating-restores/NATIVE-IDENTITY.md) now integrates current-reference and all seven protected checks into the existing CTRL restore worker. The one-shot observer template is historical; the current manual entry point delegates to the same native lifecycle. The [full new native acceptance](../../../enterprise-runtime-acceptance/rotating-restores/native-identity-acceptance-20261101.json) passed application/seven identity checks, owned-copy cleanup, automatic publication and actual desktop/mobile views. Current source and encrypted archive coverage passed separately.


[Restricted recovery-status reconstruction](RESTORE.md) reuses this same fixed RPC, identity, minute cadence and local output directory. The optional bounded envelope preserves inventory compatibility; missing/error/stale recovery stays unavailable. Fresh installation stages both consumer paths without a separate root SSH publisher. [Actual production migration](verification-recovery-deployed-20261101.json) and [fresh exact-Git reconstruction](verification-recovery-clean-20261101.json) passed as separate gates.
