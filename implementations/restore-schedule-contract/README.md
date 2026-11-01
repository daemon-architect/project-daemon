# Keep the restore observer aligned with the restore executor

[Operations register](../../docs/infrastructure/operations.md) · [Native rotating restore implementation](../enterprise-runtime-acceptance/rotating-restores/README.md)

The rotating four-profile Enterprise restore replaced the older monthly test. The native handover disabled its old timer after accepting all four real profiles, but the controller's separate observer registry still required that retired timer. Consequently, current restore schedules could be healthy while the automation panel reported a schedule failure.

[Contract](contract.json) and [reconciler](reconcile_registry.py) replace only that known Forge timer requirement with the current rotation and its independent expiry guard. All other targets, services, timers, exceptions, credentials and transport fields are preserved. The observer continues discovering enabled timers as well as enforcing its explicit requirements. Disabled/missing current timers remain faults; this correction does not discard arbitrary requirements.

## Prerequisites and order

This is an existing-observer contract migration, not a complete fresh observer, native restore, backup or environment build. Install the linked native restore component and existing observer first. Supply its protected addressing and identities separately. The controller uses Linux/Python 3.13, a root-owned mode-0600 `/etc/daemon/autonomy-targets.json`, existing root-owned `/var/lib/daemon/autonomy` and `/var/backups/daemon`, and the unchanged `daemon-autonomy-observer` native timer. This standard-library helper requires no daemon, package, network request or additional schedule. It has no application or guest control operation.

First inspect the actual native Forge state through the established protected access path:

```sh
ssh '<FORGE_SSH_TARGET>' 'systemctl show daemon-enterprise-restore.timer daemon-enterprise-restore-guard.timer --property=ActiveState,UnitFileState,NextElapseUSecRealtime'
ssh '<FORGE_SSH_TARGET>' 'systemctl show daemon-restore-verification.timer --property=ActiveState,UnitFileState'
ssh '<FORGE_SSH_TARGET>' 'python3 /usr/local/sbin/daemon-enterprise-restore-assurance status'
```

Require both current timers enabled/active with future deadlines, healthy native recovery status, and the retired timer disabled/inactive. Stop if the actual handover is incomplete. Do not enable the retired executor, start a restore or power a guest to fix an observer requirement.

On the controller, from the reviewed Git checkout:

```sh
python3 -B -m unittest discover -s implementations/restore-schedule-contract -p 'test_*.py' -v
sudo sha256sum /etc/daemon/autonomy-targets.json
sudo python3 -B implementations/restore-schedule-contract/reconcile_registry.py \
  --expected-current-sha256 '<REVIEWED_CURRENT_REGISTRY_SHA256>'
```

Keep the registry and checkpoint inside the lab. Never paste their populated contents into Git, chat or reports. The helper validates one existing Forge identity, the known old/current transition, bounded regular root-only input, the expected source digest, parent ownership and a source/inode recheck before atomic replacement. A root-only local checkpoint precedes the write. Concurrent changes stop it. A second invocation against the new reviewed digest is a no-op. Unknown transitions, nonroot execution and unsafe input stop before changes.

## Acceptance

Wait for the existing observer's next natural cycle and then the independent freshness guardian; do not stamp an old observation with a new time. Confirm:

- The target count, all other rows/fields, service requirements and exceptions are unchanged.
- Forge reports no retired-timer schedule failure and both replacement timers remain required.
- Native restore schedules/executors and their original profile evidence are unchanged.
- Workflow failures are zero, while existing integrity findings and their original baselines remain visible.
- Phoenix Operate and Security coverage show current workflow results and source times on desktop/mobile.

A healthy workflow execution result is not an assertion that integrity findings are resolved. An intentionally powered-off Range scanner remains expected offline; no current scanning coverage is claimed for it. The broader reconstruction/unattended acceptance work remains separate.

## Failure and rollback

If the registry hash changes unexpectedly, do not overwrite it or merge private targets by guessing. Preserve the checkpoint and inspect the difference locally. If the next observer cycle fails, check configuration syntax, source time, native schedule and the actual probe; no application restart or baseline acceptance is authorized by this helper.

To restore the exact preceding registry only while its accepted successor digest still matches:

```sh
sudo python3 -B implementations/restore-schedule-contract/reconcile_registry.py \
  --expected-current-sha256 '<REVIEWED_SUCCESSOR_REGISTRY_SHA256>' \
  --rollback '/var/backups/daemon/<OWNED_CHECKPOINT_FILENAME>'
```

Only root-owned bounded files in the helper's checkpoint namespace are accepted. Rollback preserves another checkpoint and does not enable the legacy timer; its old stale-requirement warning can therefore return. Wait for a new observation before interpreting the result. Never restore a whole firewall configuration or flush unrelated service failures for this registry correction.

## Dated deployment evidence

[Actual acceptance](verification-20261101.json) records healthy native current schedules, the unchanged disabled legacy timer, atomic twelve-target registry reconciliation and an idempotent repeat. Later natural observer and guardian cycles show zero workflow failures, all 32 functional checks passing, and all three original integrity findings retained. The seven-day observation window remains incomplete. [Live desktop/mobile images](SCREENSHOTS.md) show the separate workflow and security states; no interface source changed.
