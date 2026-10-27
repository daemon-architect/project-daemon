# Reliable schedules for existing Phoenix observers

A post-reboot audit found eleven reporting timers enabled and `active (elapsed)`, with inactive services and no future deadline. Coverage freshness was almost two hours old while underlying applications still passed their service checks. The evidence does not establish that all timer stalls began during the reboot.

The deployed correction clears the start/stop-relative anchors and gives each existing observer its original cadence through a persistent calendar schedule. Calendar deadlines remain independent of remembered service start/stop times. Existing randomized jitter, collector logic, repair cooldowns, permissions and application action policy remain unchanged. Accuracy is one second. This adds no daemon or software package.

| Existing timer | Cadence | Existing implementation on CTRL-01 |
| --- | --- | --- |
| `daemon-argus-correlator` | 60 seconds | `/opt/daemon/scripts/daemon-argus-correlator.py` |
| `daemon-argus-detection-bridge` | 30 seconds | `/opt/daemon/scripts/daemon-argus-detection-bridge.py` |
| `daemon-coverage-freshness` | 60 seconds | `/usr/local/sbin/daemon-coverage-freshness` |
| `daemon-plex-usage` | 30 seconds | `/usr/local/sbin/daemon-plex-usage` |
| `daemon-security-attention` | 60 seconds | `/opt/daemon/scripts/daemon-security-attention-router.py` |
| `daemon-security-confidence` | 60 seconds | `/opt/daemon/scripts/daemon-security-confidence.py` |
| `daemon-security-corroboration` | 60 seconds | `/opt/daemon/scripts/daemon-security-corroboration.py` |
| `daemon-security-response-proposals` | 30 seconds | `/opt/daemon/scripts/daemon-security-response-proposals.py` |
| `daemon-service-directory` | 180 seconds | `/usr/local/sbin/daemon-service-directory` |
| `phoenix-transaction-observer` | 60 seconds | `/opt/daemon/phoenix-v2/transaction-v2/transaction-observer.py` |
| `phoenix-watchdog` | 60 seconds | `/usr/local/bin/phoenix-watchdog.sh` |

The last timer retains its existing API-health recovery policy. Its health probe returned HTTP 200 before deployment, and the API process start time remained unchanged through verification. The other reviewed jobs collect or derive reporting evidence. Coverage freshness retains its bounded collector-refresh policy; it does not gain host, application or agent restart authority. Security response proposals remain proposals.

This is a complete patch for the cadence of **already installed, enabled services**, not a fresh Phoenix installer. See the [earlier coverage implementation](../../phoenix-coverage-freshness/README.md) for its original collector/UI inputs. The table identifies the other existing service dependencies; their implementations and protected site configuration are not bundled in this patch. No claim of rebuilding the entire environment from these files is made.

## Deployment and rollback

The verified platform is Debian 13, Python 3.13.5 and systemd 257.13. A synchronized wall clock and the existing eleven service/timer definitions are prerequisites. No new secret or environment-variable schema is introduced. The existing collectors continue using their protected configuration. The controller repair runs as root and accepts only its fixed observer allowlist; backup, installer, firewall, VPN and power timers are outside that allowlist.

[controller_calendar_repair.py](controller_calendar_repair.py) is the current root-side program for the operations transport. It can also run directly on CTRL-01. Copy the reviewed program to an administrative directory with mode `0600`, then inspect and apply:

```sh
printf '%s\n' '{"action":"inspect"}' | python3 controller_calendar_repair.py
printf '%s\n' '{"action":"apply"}' | python3 controller_calendar_repair.py
```

Apply refuses missing/disabled timers, an unhealthy watchdog probe, unsynchronized time, or an existing `90-reliable-calendar.conf` that needs reconciliation. It checkpoints existing timer definitions under `/var/backups/daemon/observer-calendar-*`, writes `/etc/systemd/system/<timer>.timer.d/90-reliable-calendar.conf`, validates units, reloads systemd and restarts only these timers. Restarting a timer does not directly stop its running service. Existing scheduled watchdog/collector actions retain their previous guards.

The exact generated overrides are [30 seconds](cadence-30s.conf), [60 seconds](cadence-60s.conf) and [180 seconds](cadence-180s.conf). Old base definitions and completion-relative drop-ins remain as historical inputs; the later override owns the deployed cadence. Reapplying over an existing override is deliberately refused rather than silently replacing operator changes.

If rollback is required, the program verifies a root-owned protected checkpoint, the exact allowlist and unchanged override contents before restoring the checkpoint and restarting the original timers:

```sh
printf '%s\n' '{"action":"rollback"}' | python3 controller_calendar_repair.py
```

Rollback restores the old scheduling definitions, which may reproduce the observed stall. Stop and investigate unexpected edits, unit validation failures, new service failures, loss of a future deadline, or an API process restart. No full environment reboot is part of this procedure.

## Acceptance evidence

[verification.json](verification.json) records at least two automatic native completions for every repaired timer, no native failure entries, future calendar deadlines, a fresh coverage receipt, an unchanged Phoenix API start time and zero remaining stranded recurring timers in the controller sweep. These are scheduled executions, not manual service starts. The coverage report correctly remains `attention` when its underlying findings need work.

Read-only operator checks:

```sh
printf '%s\n' '{"action":"inspect"}' | python3 controller_calendar_repair.py
systemctl show daemon-coverage-freshness.timer -p ActiveState -p SubState -p LastTriggerUSec -p NextElapseUSecRealtime
journalctl _PID=1 -u daemon-coverage-freshness.service --since '-10 minutes' --no-pager
```

Require `active (waiting)`, a future deadline, repeated native completions and advancing evidence timestamps. An enabled timer or a default `Result=success` with no execution timestamp is insufficient. Journal review is internal; raw application logs are not part of this publication.

Rollback provenance was checked read-only; a live rollback was not exercised. Another cold boot was not performed while the infrastructure restart remained incomplete. This acceptance proves restored reporting cadence during observation, not full reboot, playback, authenticated UI, complete detection ingestion, security remediation or long-term unattended recovery. The existing service findings are not cleared by this patch.
