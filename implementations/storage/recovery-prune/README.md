# Recovery archive retention and Phoenix collector isolation

This component resolves the recovery-name exception found during the October 25 retention review and supplies the actual guarded implementation. It also tightens two read-only collectors without restarting interactive Phoenix services.

## Why the backup groups were initially held

A broad protection-reference search matched the word “RECOVERY” in each guest's ordinary backup note. On-host inspection established that every proposed archive note was exactly either the current guest name or its original name. None had a native protection flag or separate protection sidecar. No free-form note was ignored or exported. This does not authorize treating all recovery-named backups as disposable.

The three targets are VM526, VM527 and VM528, the stopped prior media recovery guests. Each had twelve archives. Native `keep-last=5` selects seven older archives each. Every retained and candidate archive must have a successful native log, regular-file identity and meaningful size. The five-copy limit is applied only to these explicitly reviewed targets; other guest groups remain unchanged.

## Additional safeguards

- Fresh Caladan rolling recovery acceptance is required, with scheduled recovery PASS.
- Arrakis must be ONLINE. Source and destination common snapshot GUIDs must match.
- All 21 candidate archives must be present in that immutable source snapshot with matching identities and sizes. This is metadata fallback verification, not a full archive restore test.
- The candidate manifest is SHA-256 bound to the NAS verification receipt, expires after five minutes and must match immediately before pruning.
- Active backup, restore and image-copy operations stop the procedure. The native prune selection is checked again per guest.
- A bounded scan of active `/usr/local/sbin`, systemd and cron source files rejects exact references to candidate filenames. It does not prove that no human has an external reference.
- Native protection and exact-note checks are repeated immediately before native pruning. Five successful retained backups and all unrelated inventory entries are checked afterward.
- A protected on-host receipt is updated after each group. Native deletion is not an atomic transaction across all three groups.

The initial NFS-path preview stopped safely because `.zfs/snapshot` was not accessible through that export. The implemented workflow checks snapshots directly on the NAS instead; it does not expose snapshot paths by weakening NFS permissions.

## Execute on this baseline

Prerequisites: three preconfigured SSH aliases with verified host keys and existing authorized access: Forge-01 root, Arrakis root and Caladan administrative access to the existing recovery receipt/ZFS GUID. Do not put passwords or tokens in commands. The scripts are tied to these reviewed VM names, IDs, storage and existing dataset layout; adapt only after repeating dependency review for a different environment.

```sh
python3 -B -m unittest discover -s . -p test_guards.py
python3 orchestrate.py --forge FORGE_SSH_ALIAS --source ARRAKIS_SSH_ALIAS --recovery CALADAN_SSH_ALIAS
# Only after reviewing a passing preview:
python3 orchestrate.py --forge FORGE_SSH_ALIAS --source ARRAKIS_SSH_ALIAS --recovery CALADAN_SSH_ALIAS --apply
```

The first command runs six tests covering exact-name classification, fresh/expired evidence, altered archive sizes, wrong snapshots and failed recovery acceptance. The coordinator defaults to preview. Apply refreshes all evidence; it does not reuse an earlier stale preview.

Successful execution leaves five archives per target and reports 21 deletions. A repeat after success intentionally fails the expected twelve-archive precondition; this is not an unattended general-purpose pruning owner. Existing native retention schedules remain responsible for their configured guest scopes.

## Recovery and capacity interpretation

Do not run a dataset rollback to recover one archive. If an incorrectly selected archive is needed while the verified snapshot remains available, recover only that archive and its native sidecars to a separate recovery location, validate it, then use an isolated guest restore. Snapshot expiration limits that temporary fallback; the five retained live archives remain the primary recovery set.

Logical bytes removed from the live directory are not guaranteed pool bytes reclaimed. NAS snapshots can continue retaining the same blocks until expiry. This change does not destroy snapshots, change replication, delete VM disks or start recovery guests. Missing-VM archives and diskless canary archives remain separate review items.

## Collector security

[The exact deployment script](harden_collectors.py) adds these systemd restrictions to `phoenix-arrakis.service` and `phoenix-inventory.service`:

```ini
[Service]
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
ProtectClock=yes
```

The drop-in is `/etc/systemd/system/UNIT.service.d/70-kernel-isolation.conf`. These are local collector-process restrictions; remote SSH read-only checks continue using their existing authorization. Source fingerprints, oneshot type and idle state are checked first. The script reloads systemd, starts the two ordinary collection jobs, verifies effective restrictions and fresh available outputs, and confirms the API PID is unchanged. Console services are not restarted.

On the reviewed controller baseline:

```sh
sudo python3 harden_collectors.py
systemctl show phoenix-arrakis.service phoenix-inventory.service -p Result -p ProtectKernelTunables -p ProtectKernelModules -p ProtectControlGroups -p RestrictSUIDSGID -p ProtectClock
```

Do not bypass a source fingerprint mismatch; inspect updated dependencies before adapting. On verification failure the script removes only the drop-ins it created and reloads systemd. To manually roll back this change, remove only those two named drop-ins, run `systemctl daemon-reload`, then run the affected collector and verify its output. No reboot is needed. Other unit restrictions are preserved.

## Remaining limits

This is focused reduction of backup duplication and collector privileges, not complete environment security clearance. The next native seven-day snapshot expiry and broader role-specific hardening/full rebuild acceptance remain separate checks. Historical reports remain dated evidence and are not silently rewritten.

## Verified result

[Deployment and recovery receipts](verification.json): 21 archives removed, 102,398,150,927 logical bytes; five successful retained archives for each of the three recovery guests. The dependency review checked 54 active automation files. Both constrained collectors returned fresh data without changing the Phoenix API PID. Six guard tests passed. These results do not claim equivalent immediate physical-pool reclamation.
