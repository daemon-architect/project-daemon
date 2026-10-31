# Rebuild and operation

This is an overlay for the existing controller guardian and three Rocky Linux media hosts. The [earlier component](../auxiliary-library-activation/RUNBOOK.md) records exact OS, Python and observed resource prerequisites. This component requires only existing Python/systemd/DNF and the current authorized repository configuration. It adds no package or listener.

## Tests and dependencies

From `source/`:

```sh
python3 -B -m unittest discover -s . -p 'test_*.py' -q
```

Expected: 17 passes. `automation_outcomes.py`, `monitoring_contracts.py` and `monitoring_metrics.py` are unchanged deployed dependencies included to reproduce the tests; do not replace them merely to install this fix. Their imported registry still represents 19 sources. The exporter accepts `state=attention` with a nonzero finding count, keeping source health and security findings distinct.

## Existing cache service

Inspect current unit/drop-ins and competing package jobs first. Save a root-readable copy of any existing override; stop for unreviewed differences. On each authorized media host:

```sh
sudo install -d -m 0755 /etc/systemd/system/dnf-makecache.service.d
sudo test ! -e /etc/systemd/system/dnf-makecache.service.d/90-daemon-bounded-retry.conf
sudo install -m 0644 -o root -g root source/dnf-cache-retry.conf /etc/systemd/system/dnf-makecache.service.d/90-daemon-bounded-retry.conf
sudo systemd-analyze verify dnf-makecache.service
sudo systemctl daemon-reload
systemctl show dnf-makecache.service -p Restart -p RestartUSec -p TimeoutStartUSec -p StartLimitIntervalUSec -p StartLimitBurst
```

Expected: on-failure, five minutes, ten minutes, two hours and three starts. `StartLimitBurst` bounds all starts in the interval; it is not three additional retries. Existing timer cadence, configured repositories, TLS/signature checks and installation/recovery permits are unchanged. A new metadata refresh is not an operating-system upgrade.

## Durable fresh acceptance

A transient unit may be garbage-collected after success. Missing-unit properties can show default success-like values, so they are not proof of execution. Require a real dated receipt and `LoadState=loaded` plus nonempty start/exit timestamps when evaluating the persistent native cache unit.

The actual one-shot helper captures DNF's return status in a root-only result without exporting raw repository logs/URLs:

```sh
sudo install -m 0755 -o root -g root source/repository_validation.py /usr/local/sbin/daemon-dnf-metadata-validation
sudo restorecon /usr/local/sbin/daemon-dnf-metadata-validation
sudo systemd-run --unit=daemon-dnf-metadata-acceptance --property=Type=oneshot --property=TimeoutStartSec=650s --property=Nice=15 /usr/local/sbin/daemon-dnf-metadata-validation
sudo cat /var/lib/daemon/dnf-metadata-acceptance/current.json
```

Use a new reviewed unit identity or inspect the existing result before rerunning an existing validation. Stop for a competing package process. The helper runs `/usr/bin/dnf --refresh makecache` with a 600-second subprocess deadline; it installs no packages. Check `state=passed`, `exit_status=0`, completed time after started time, root ownership/mode and current age. A native zero result follows the existing repository policy; it does not prove every future mirror, every package version or every dependency safe.

After successful fresh validation, invoke the ordinary persistent cache unit and inspect its actual completion:

```sh
sudo systemctl start dnf-makecache.service
systemctl show dnf-makecache.service -p LoadState -p Result -p ExecMainStatus -p ExecMainStartTimestamp -p ExecMainExitTimestamp
```

The persistent timer may use its normal recent-cache shortcut; the separate forced refresh and dated receipt prove the underlying metadata command actually ran. Never `reset-failed` a failed refresh solely to make the dashboard green. Keep raw repository output inside the network.

## Guardian source

Checkpoint `/usr/local/sbin/daemon-coverage-freshness`, preserve ownership/mode and compare its SHA-256 with `guardian_before_sha256` in `source-index.json`. A different hash requires review. The exact patch can be reconstructed locally from the checkpoint:

```sh
python3 -B - <<'PY'
import hashlib,json,pathlib,sys
sys.path.insert(0,'source');from patch_guardian import patch
m=json.loads(pathlib.Path('source-index.json').read_text());p=pathlib.Path('GUARDIAN_ORIGINAL_PLACEHOLDER');assert hashlib.sha256(p.read_bytes()).hexdigest()==m['guardian_before_sha256']
text=patch(p.read_text());assert hashlib.sha256(text.encode()).hexdigest()==m['guardian_after_sha256'];out=pathlib.Path('guardian.candidate');assert not out.exists();out.write_text(text);out.chmod(0o600)
PY
```

The candidate is also supplied as `source/coverage_freshness.py`. The live deployment verified the original hash, compiled source, ran all 17 tests, checkpointed the original and atomically replaced the candidate with original metadata. Install only after comparing both hashes; do not overwrite a newer guardian. Apply only this exact source, with a fresh root-only checkpoint and atomic replacement:

```sh
sudo python3 -B - <<'PY_GUARDIAN'
import hashlib,json,os,pathlib,stat
m=json.loads(pathlib.Path('source-index.json').read_text());p=pathlib.Path('/usr/local/sbin/daemon-coverage-freshness');candidate=pathlib.Path('source/coverage_freshness.py').read_bytes()
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['guardian_before_sha256'];assert hashlib.sha256(candidate).hexdigest()==m['guardian_after_sha256']
cp=pathlib.Path('/var/backups/daemon/guardian-finding-count-checkpoint');assert not cp.exists();cp.mkdir(mode=0o700);st=p.stat();(cp/'original').write_bytes(p.read_bytes());(cp/'metadata.json').write_text(json.dumps({'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid}))
tmp=p.with_name(p.name+'.findings-pending');assert not tmp.exists();tmp.write_bytes(candidate);tmp.chmod(stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid);tmp.replace(p)
PY_GUARDIAN
```

Start the existing guardian to load code on its next execution; it is not a persistent Python process or new daemon:

```sh
sudo systemctl start --no-block daemon-autonomy-observer.service
sudo systemctl start --no-block daemon-coverage-freshness.service
```

Inspect `coverage-freshness-current.json`: fresh automation findings remain counted during workflow/schedule attention; old observations do not become current. Check independent MON's source-health, supervisor-attention and finding-count metrics together. Preserve the original integrity findings. Do not trigger a production failure just to obtain a screenshot or test receipt.

## Rollback

Verify no source drift. With the guardian idle, atomically restore its checkpointed original content and metadata, then invoke the existing service. No exporter, source registry, application or baseline change needs undoing.

To remove only the cache retry override, verify its hash matches the manifest, wait for package work to complete, remove that exact drop-in and run `systemctl daemon-reload`. The original timer remains. Do not stop an active package operation, delete repository trust/configuration, relax VPN rules or alter update permits. Retain the validation helper/receipt for troubleshooting, or remove only the matching helper after its job is inactive; the metadata cache itself need not be erased.

Current accepted scope ends at successful native metadata refreshes and corrected observation. Kernel activation, three retained integrity findings, sustained absence, full restores and a clean-environment rebuild require their own evidence.
