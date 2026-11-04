# Controlled Security Onion vendor maintenance

This is the one-time native maintenance procedure and read-only acceptance reader used for the November 4 update from Security Onion 3.3.0 with hotfix 20260911 to 3.4.0. It is not an automatic firmware policy or a clean Security Onion installer. The original dated result separates completed application maintenance from its then-pending kernel activation; a written release number alone never establishes success.

[Native acceptance reader](verify_native.py) · [Failure/partial-result tests](test_verify_native.py) · [Intermediate result that correctly withheld acceptance](verification-in-progress.json) · [Final native result and remaining activation](verification.json)

## Final native result and activation boundary

[Actual completed transaction and dependency/delivery proof](verification.json): new completion timestamp, no resume marker, native readiness and green Elasticsearch 9.4.8 passed. Two final reconciliations passed 1,956 and 1,396 states with zero failures. Current-source queries returned fresh Zeek and Suricata records; 10/10 delivery checks and 39/39 functional checks pass. All 11 currently running virtual hosts represented by this workbench have a matching online Fleet registration. Fleet totals, stopped/older registrations and remaining endpoint versions are separate in the receipt; not every endpoint agent was upgraded.

**Current activation:** the later explicit user authorization was executed. [Actual reboot/return source, commands and evidence](../vendor-activation/README.md) verify the expected 208 kernel, reboot advice zero, native readiness, green search, postboot indexing, Fleet/delivery and ordinary schedules. Early startup failure and natural recovery are retained. The original application-only receipt below remains historical and is not rewritten into activation evidence.

**Historical application-only hold:** The running UEK kernel is `6.12.0-207.111.5.6.el9uek.x86_64`; the installed/default kernel is `6.12.0-208.112.5.el9uek.x86_64`. Native reboot advice returns 1. Boot/initramfs and read-write root/data mounts passed preflight with no manual crypttab unlock. Automatic approval review blocked the proposed production sensor reboot, so no reboot was executed and specific approval was requested. The application snapshot passes; the full maintenance gate does not. After an approved graceful restart, verify a changed boot ID, selected running kernel, native reboot advice, vendor/engine/Fleet/delivery checks, ordinary schedules and current Phoenix/Git evidence. Do not fabricate an activation receipt or schedule a global reboot to bypass this hold.

## Prerequisites and dependency review

The existing target is the authorized Oracle Linux 9 Security Onion manager/standalone appliance, with root, the vendor `soup`, `so-status`, `so-config-backup` and `so-elasticsearch-query` tools, Docker, Salt, GNU date and Python 3. The baseline inventory has 16 vCPU and about 62.6 GiB configured RAM; those allocations are not new hardware requirements or available-memory measurements. Index data and configuration recovery are separate. Preserve the existing manager/Fleet identities, source log paths, capture transport, custom parsers, rules, trusted roots, protected management path and manual-only appliance update policy.

Review the [vendor updater documentation](https://docs.securityonion.net/en/3/main/soup/) and [release notes](https://docs.securityonion.net/en/3/main/release-notes/) for the actual target. Use the installed supported updater; do not substitute package-by-package or container-only upgrades. The executed preflight confirmed healthy native services, green single-node indexing, CPU compatibility, previously accepted licensing and storage headroom. The old updater was pinned and its official-source difference manually reviewed before the vendor replaced it. The new release's local authentication-container subnet was checked against existing local routes. That is not a claim that every network policy or source path was retested.

The existing administrative ownership renderer reads current vendor source rather than keeping a frozen old vendor tree. Its guard repairs only parent UID/GID, checks protected policy/wrapper metadata and reports child drift; it performs no Salt jobs, content/mode changes, restarts or network calls. Verify it and the other scheduled observers after maintenance. Do not let a source/configuration overlay silently revert a vendor security update.

## Actual command order

Use established local/SSH administrative access. Do not paste credentials into commands or collect them into Git. The vendor tools use their existing protected local configuration. First inspect native health and the complete current release/hotfix/resume state:

```bash
sudo so-status
sudo so-elasticsearch-query '_cluster/health'
sudo cat /etc/soversion /etc/sohotfix
sudo test ! -e /etc/sopostversion
/lib64/ld-linux-x86-64.so.2 --help
```

A resume marker is an unfinished transaction, not permission to start an unrelated upgrade. Review local Salt overrides and current image/version compatibility before proceeding. The actual preflight preserved a root-only unique recovery directory, validated that the native tar archive contains the configuration/trust trees, copied it without exposing member names or contents, and matched its hash. A configuration archive is not a verified data restore or VM rollback. Do not export it.

```bash
sudo so-config-backup
```

For a maintenance-specific protected copy, choose the exact locally reviewed native archive and an unused checkpoint name. This is the structure/hash check used before this transaction; it never extracts files or prints member names:

```bash
backup_file='/nsm/backup/so-config-backup-<REVIEWED_DATE>.tar'
checkpoint_dir='/var/backups/daemon/security-onion-<APPROVED_UNIQUE_RUN>'
sudo python3 - "$backup_file" "$checkpoint_dir" <<'PYCODE'
from pathlib import Path
import hashlib,os,shutil,stat,sys,tarfile
source=Path(sys.argv[1]);checkpoint=Path(sys.argv[2])
assert source.parent==Path('/nsm/backup') and source.name.startswith('so-config-backup-') and source.suffix=='.tar'
st=source.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022 and st.st_size>1024
assert checkpoint.parent==Path('/var/backups/daemon') and checkpoint.name.startswith('security-onion-')
checkpoint.mkdir(mode=0o700)
with tarfile.open(source) as archive:
 members=archive.getnames()
 assert any(n.startswith('opt/so/saltstack/local') for n in members)
 assert any(n.startswith('etc/pki') for n in members)
copy=checkpoint/'pre-maintenance-config.tar';shutil.copyfile(source,copy);copy.chmod(0o600)
assert hashlib.sha256(source.read_bytes()).digest()==hashlib.sha256(copy.read_bytes()).digest()
print('Protected archive copy and required configuration/trust structure verified; no data-restore claim.')
PYCODE
```

The native daily backup may reuse today's archive; validate its timestamp against relevant configuration changes before claiming recovery freshness. The dated receipt validates structure/copy integrity, not file-by-file pre-update freshness or a complete restore.

The native backup tool has its own seven-copy rotation. Keep the maintenance-specific recovery copy protected and distinct from that rotation. Original configuration, updater bytes and failure evidence remain local; do not include secrets, native tar files or raw logs in a repository.

Start the specifically authorized vendor transaction detached from the operator's SSH connection:

```bash
sudo systemd-run --no-block --unit=daemon-security-onion-maintenance --property=Type=oneshot --property=TimeoutStartSec=infinity --property=UMask=0077 /usr/sbin/soup -y
sudo systemctl show daemon-security-onion-maintenance.service -p ActiveState -p SubState -p Result -p ExecMainStatus
```

The vendor license must already be accepted; this does not accept new terms automatically. The updater may update its own scripts, exit and explicitly request another invocation. That happened in this maintenance. Verify the new source and inactive first invocation, preserve its receipt, then perform the requested second invocation with a distinct owned unit. Never overlap vendor runs or bypass CPU, cluster, signature or local-configuration checks.

The vendor can replace/restart containers and apply OS updates. Do not impose an arbitrary timeout that kills database migration, restart the appliance underneath it, prune old images, clear indexes, or issue competing full Salt runs. Monitor progress and mark stalled/failed work for investigation; do not mistake `Result=success` on an active/transient unit for an accepted upgrade. The read-only reader below requires a completion timestamp after the recorded transaction start and no resume marker.

## Native acceptance

Supply the actual observed vendor-start epoch, rather than the current time or an invented healthy seed:

```bash
sudo python3 verify_native.py --expected-version 3.4.0 --not-before '<ACTUAL_VENDOR_START_EPOCH>'
```

Exit 0 accepts only the declared native application snapshot. Exit 2 preserves incomplete acceptance. The reader checks release/resume/completion evidence, native readiness, green indexing, node versions and a complete successful bounded query for recent aggregate logs. It outputs counts and version/status information, not event bodies, node identities, credentials or raw vendor logs. The protected completion log must be a regular root-owned file; an old completion inside a newly touched file cannot pass.

The intermediate native run had green Elasticsearch 9.4.8, recent Zeek/Suricata records and later native readiness, but retained the 3.3.0 resume marker and lacked a new completion marker. The reader returned 2. Eight tests cover this distinction, old logs, unavailable services, overwritten query state and malformed/partial search results:

```bash
python3 -B -m unittest discover -s implementations/maintenance/security-onion-vendor-update -p 'test_*.py' -v
```

Recent records are evidence of current indexing, not proof of every source, every VLAN, sustained capture capacity, threat-free endpoints or complete restore readiness. Verify matching Fleet registrations/current host evidence, parser identity, loaded rules/capture counters, Phoenix producer freshness, HTTPS/services, native schedules and protected access separately. A kernel/library activation that still needs reboot remains pending; no production reboot was executed in this receipt; the necessary kernel activation is explicitly held for approval.

## Failure and recovery

The actual run reported a failed Salt command during container convergence and a temporary missing Docker writable-layer snapshot. The failure and intermediate rejection were retained; no container, volume or snapshot was manually deleted to manufacture readiness. A later probe no longer reproduced that reference and native service readiness returned while post-upgrade work was still running. The final receipt establishes native application acceptance and retains the separate pending kernel activation.

If the vendor process is active, inspect its progress and prerequisites before intervening. If it fails or leaves a resume marker, keep the current release, marker, complete local error and recovery copy intact. Diagnose the exact failed state, preserve authoritative data mounts and follow the vendor's supported resume procedure. Do not downgrade Elasticsearch containers against upgraded data, erase a state marker, substitute old credentials, force-stop the host, or claim a configuration tar proves rollback. Manual recovery through the vendor and a separately verified data/VM restore remain stop conditions when safe resumption is not established.

The following RelayX observation is historical; [the later separately authorized staged activation](../vendor-activation/README.md) supersedes its activation hold without changing updater privileges. RelayX is a separate manual-maintenance gate. Its fresh read found RouterOS 7.24.2, a staged 7.25.1 package and reboot permission, but the native updater command returned `not enough permissions`. No firmware/account change or reboot was performed. Reboot permission must not be used to circumvent the updater refusal or activate a staged package during another system's maintenance. Authority and protected-path acceptance remain unfinished.
