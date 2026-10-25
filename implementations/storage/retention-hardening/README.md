# NAS retention and boot-configuration hardening

Verified October 25, 2026. This is an executable component runbook, not a claim that the entire environment has passed a clean rebuild.

## Retention architecture

| Layer | Current policy | Purpose |
|---|---|---|
| Native Enterprise VM archives | Five-copy policy is tracked separately from snapshot history | Recover individual guests |
| Arrakis BACKUP dataset snapshots | Daily, seven days | Recover recently removed/changed archives without retaining a month of archive churn |
| Other Arrakis datasets | Existing daily, 30 days | Preserve normal filesystem recovery history |
| Eight Caladan production recovery jobs | SOURCE retention | Follow source snapshot lifetime using existing naming/regex |
| Protected/manual baselines | Not pruned by this change | Preserve explicitly retained recovery points |

The original Arrakis task recursively snapshots the pool. The BACKUP dataset is now excluded from that task and has its own recursive seven-day task with the same midnight schedule and naming schema. Encryption, exports, mounts, keys, quotas and replication schedules were not changed.

At inspection, live backup files used approximately 2.93 TB and backup snapshots held approximately 1.62 TB. Only five recent snapshots existed, none older than five days. No snapshots or archives were deleted by this change. Snapshot `used` values are not additive estimates of all reclaimable shared blocks. Expiration may release space later; no immediate reclamation is claimed.

The existing metadata verifier subsequently passed: 13 expected snapshots, zero GUID mismatches, all eight recovery jobs retaining SOURCE policy. This verifies matching metadata, not application restore integrity. The next scheduled creation/expiry cycle remains to be observed.

## Apply or reconstruct the policy transition

Prerequisites: the existing encrypted Arrakis production tree, native TrueNAS middleware client, root execution, healthy pool, existing 30-day recursive policy and at least five backup snapshots. Caladan must have a fresh passing rolling recovery receipt. Rebuild the underlying storage and replication first; this script does not create pools or recover encryption keys.

1. On Caladan, extract only the non-secret acceptance fields:

```sh
python3 - <<'PY' > /tmp/retention-gate.json
import json, pathlib
r = json.loads(pathlib.Path('/var/run/daemon-arrakis-verification.json').read_text())
assert r['state'] == 'RECOVERY_METADATA_VERIFIED'
assert r['scheduled_recovery']['state'] == 'PASS'
print(json.dumps({'state':r['state'], 'scheduled':r['scheduled_recovery']['state'], 'observed_at':r['observed_at']}))
PY
```

2. Transfer that receipt and the reviewed `configure_backup_snapshots.py` to Arrakis using established host-verified SSH. Execute within ten minutes of the receipt:

```sh
sudo python3 configure_backup_snapshots.py < retention-gate.json
```

The script rejects existing child policies rather than overwriting them, checks concurrent snapshot/replication work, saves the parent policy under `/var/lib/daemon/retention/`, excludes BACKUP from the parent, and creates the seven-day child task. If a native API operation fails, it removes a newly created child and restores the parent exclusions. A successful result must include `backup_retention_days: 7`, preserved schedule/naming and `snapshots_deleted: 0`. Do not regard a JSON failure/rollback result as success.

3. Check the native TrueNAS tasks: parent remains enabled at 30 days; BACKUP child is enabled at seven days. Check the Caladan receipt again after the next scheduled replication. Compare expected source/destination GUIDs and ensure both pools remain ONLINE.

Rollback: disable/delete only the new child task and restore the original parent's `exclude` list from the protected checkpoint using `pool.snapshottask.update`. Review task IDs on the target installation first. Do not restore a whole NAS configuration or run `zfs rollback`. Policy rollback cannot recover a snapshot that has already expired; retained replicas/backups are separate recovery paths.

## Git and Operations boot-file protection

The generated `/boot/grub/grub.cfg` was mode 0644 on both guests. It is now root:root 0600. The guard opens the file without following symlinks, validates ownership and regular-file type, changes only permissions and verifies inode, size and modification time. Live acceptance also compared full content hashes and boot identities, and checked SSH, Wazuh and Elastic Agent remain active.

Install on each reviewed Debian guest, as root:

```sh
install -o root -g root -m 0755 guard_grub_permissions.py /usr/local/sbin/daemon-guard-grub-permissions
for phase in postinst.d postrm.d; do
  test -d "/etc/kernel/$phase" || exit 1
  test ! -e "/etc/kernel/$phase/zzzz-daemon-grub-permissions" || exit 1
  printf '%s\n' '#!/bin/sh' 'set -eu' '/usr/local/sbin/daemon-guard-grub-permissions' > "/etc/kernel/$phase/zzzz-daemon-grub-permissions"
  chmod 0755 "/etc/kernel/$phase/zzzz-daemon-grub-permissions"
  run-parts --list "/etc/kernel/$phase"
done
/usr/local/sbin/daemon-guard-grub-permissions
/usr/local/sbin/daemon-guard-grub-permissions
```

Confirm the new hook sorts after `zz-update-grub` in both directories. The second invocation must report `changed: false`. These hooks protect kernel package installation/removal; a manual standalone `update-grub` should be followed by the guard explicitly. No kernel hooks or reboot were triggered merely to test this change.

Rollback: remove these two named hooks and the installed guard, then restore the previous recorded file mode only if required. Do not replace GRUB contents. Authentication and firewall policy are outside this change.

## Security interpretation and remaining evidence

Seven reviewed Linux systems had active audit and Wazuh services, AppArmor enabled, shadowed account fields and no reported audit-event loss. This is a bounded configuration check, not a complete intrusion assessment. Operations has no rsyslog package; journald, Wazuh and Elastic Agent are active, so an inactive rsyslog result is not proof of a broken installed service. End-to-end ingestion still requires its separate delivery receipts.

The three media systems run the current installed/default kernel and retain one prior fallback. Their 72 high-severity package matches each refer to the retained fallback, not the running kernel. These findings remain visible; the fallback was not removed just to improve the score. Debian assessment matches with no available fixed package are likewise not declared resolved.

See [verification.json](verification.json) for dated deployment and recovery evidence. Full clean rebuild acceptance, broader role-aware security remediation, Forge-01 kernel activation and the next scheduled retention cycle remain separate work.
