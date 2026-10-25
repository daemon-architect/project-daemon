# Reporting isolation and retired-template recovery evidence

October 25, 2026 continuation of the NAS retention/security/rebuild work. Source and receipts cover a narrow reviewed change, not complete environment recovery or security certification.

## Security change and acceptance

The feed-coverage and Enterprise journal reporters were root-run oneshot services without the additional kernel/cgroup/clock/SUID restrictions already applied to the earlier collectors. Their source fingerprints, service roles and output dependencies were reviewed first. Both gained:

```ini
[Service]
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
ProtectClock=yes
```

[Actual deployment script](harden_reporting.py) installs only `/etc/systemd/system/phoenix-feed-coverage.service.d/70-kernel-isolation.conf` and `/etc/systemd/system/phoenix-enterprise-journal.service.d/70-kernel-isolation.conf`. Existing privileges, write destinations, timers and authentication are otherwise preserved. These settings constrain the local processes; they are not a claim that all remote activity is sandboxed.

The script requires matching reviewed source hashes, idle oneshot units and no existing target drop-in. It reloads systemd, runs normal collection, checks effective restrictions and fresh output, and verifies Phoenix's API PID is unchanged. No console restart occurs. Failure removes only the new drop-ins and reloads systemd.

Run on the reviewed controller baseline:

```sh
sudo python3 harden_reporting.py
systemctl show phoenix-feed-coverage.service phoenix-enterprise-journal.service -p Result -p ProtectKernelTunables -p ProtectKernelModules -p ProtectControlGroups -p RestrictSUIDSGID -p ProtectClock
```

Both reporting jobs passed. Feed coverage remained available. The Enterprise journal report contains two native-TLS forwarding entries; that output alone does not prove every Enterprise log source has end-to-end delivery. The controller had no failed services in the follow-up check. Interactive API and console services were not restarted.

Rollback: remove only the two named drop-ins, run `systemctl daemon-reload`, execute the affected reporting service and verify output. Do not delete other unit overrides. Re-review changed source instead of bypassing fingerprint checks.

## Retired backup identities resolved

| Absent VM ID | Archived identity | Archive count before this change | Decision |
|---|---|---:|---|
| 1000 | DAEMON-CA-ROOT-T | 7 | Reduce to five after verifying all archived configurations match |
| 1001 | DAEMON-CA-ISSUING-T | 5 | Preserve five |
| 150 | Kali-T | 7 | Preserve: newest-five policy would lose the only copy of an older configuration |
| 151 | SecurityO-T | 4 | Preserve four |
| 601 | RANGE-VALIDATE-DEBIAN13 | 1 | Preserve sole backup |

Identities were read from native archive configuration, not guessed from VM IDs. Credential-bearing configurations and notes were evaluated on-host and never exported. The diskless Phoenix canary's tiny archives are a separate artifact class, not meaningful VM disk recovery; they were not conflated with these templates.

## Exact retired-root-template cleanup

[The worker](prune_templates.py) is limited to the absent VM1000 and its expected template name. It rejects a reused ID, a non-template configuration, unexpected archive counts, free-form notes/protection, missing success logs, changed inventory, concurrent backup/restore work or loss of any distinct archived configuration. It scans a bounded set of active automation sources for exact candidate references.

All seven root-template configurations were identical; five retained copies have successful native completion logs. Two older archives were selected. The direct NAS fallback verifier requires both in an immutable common source/Caladan snapshot with matching GUID, file identities and sizes. A fresh receipt is cryptographically bound to that exact manifest. This is metadata fallback verification, not a full restore or key-recovery rehearsal.

On an operator machine with established host-verified SSH aliases:

```sh
python3 -B -m unittest discover -s . -p test_guards.py
python3 orchestrate.py --forge FORGE_SSH_ALIAS --source ARRAKIS_SSH_ALIAS --recovery CALADAN_SSH_ALIAS
# After reviewing the successful preview:
python3 orchestrate.py --forge FORGE_SSH_ALIAS --source ARRAKIS_SSH_ALIAS --recovery CALADAN_SSH_ALIAS --apply
```

Use the existing authorized SSH identities; no credentials are embedded in these scripts. Required source layout is the existing encrypted Arrakis BACKUP dataset and Caladan production recovery copy. Read the scripts before adapting to a different layout. They intentionally fail after successful cleanup because seven archives are no longer present; this is not a recurring general-purpose deletion job.

Apply uses native Proxmox pruning and verifies the five retained successful archives, unchanged unrelated inventory and absence of removed volumes. A protected receipt is written on Forge after the group completes. No guest, disk, NAS snapshot, key or replication policy is deleted or changed.

## Recorded result

[Sanitized verification receipts](verification.json): two archives removed, 1,684,623,215 logical bytes removed, five successful copies retained. Eight guard tests passed. The post-cleanup recovery metadata check passed for 13 datasets with zero GUID mismatches and eight SOURCE-retention jobs. This does not constitute full restore testing. The configuration-variant assertion was subsequently factored into a tested helper without changing its condition; deletion was not repeated.

## Recovery and space

The removed archives remain temporarily recoverable from the verified snapshot while that snapshot is retained. Recover a specific archive and native sidecars into an isolated recovery location if needed; do not roll back the production dataset. Five live archives are still retained. The snapshot fallback is time-limited and does not replace independent recovery material.

Logical archive deletion is not equivalent to free physical pool space. Existing snapshots retain deleted blocks until their expiry, so this change makes no immediate physical-reclamation claim. The seven-day backup snapshot policy's first scheduled cycle/expiry remains a separate verification.

## Further work

Kali's older configuration is a real baseline distinction, unlike the earlier recovery-VM-name-only matches. It must be retained or explicitly superseded by a tested replacement before whole-group newest-five pruning. Service-specific profile enforcement, complete stopped-guest OS provenance, native witness follow-up deployment source and full clean rebuild acceptance remain outstanding.
