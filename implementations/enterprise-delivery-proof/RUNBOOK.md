# Deployment and operation

## Dependencies and stop conditions

Use the verified Enterprise inventory and review every target. Python 3,
systemd, `logger`, the existing Wazuh agent/logcollector and working management
access are required. The collector uses the established root SSH trust and QEMU
guest agent paths; inspect `TARGETS` before reuse on another environment.
No password, private key or token belongs in the payloads below.

On Security Onion, `so-elasticsearch-query` must already be available through
the authorized SSH account. Required searchable streams are
`logs-syslog-so`, `logs-system.auth-default` and `logs-system.syslog-default`.
Verify the installed schema before deployment; `event.original` is not assumed
searchable. Do not install generic software or an agent on appliances merely to
make a coverage count green.

Stop on an unexpected worker fingerprint, inactive/misconfigured agent,
unavailable identity, missing management trust, failed compile/test, or an
unauthorized target. Preserve the existing machine-ID binding, approved source
subscriptions, unit restrictions, timers, credentials and management paths.
Roll out to one host and accept its receipt before expanding to the remaining
reviewed hosts.

## Tests and host upgrade

From this component directory:

```sh
python3 -m unittest discover -s . -p 'test*.py' -v
```

On each already configured target as root, first inspect the installed worker
and record its trusted pre-change SHA-256. The deployed predecessor fingerprint
for this rollout was
`cfe17546ee6324f51c02bb076a495e395c9d759ee1bf76a1ecdf001b983f03b1`.
An observed fingerprint alone is not proof a file is trusted. Review drift.
Then, from the reviewed component directory:

```sh
python3 - <<'PY'
import json,pathlib,subprocess
payload={'old_sha':'cfe17546ee6324f51c02bb076a495e395c9d759ee1bf76a1ecdf001b983f03b1',
         'worker':pathlib.Path('agent_guard.py').read_text()}
subprocess.run(['python3','upgrade_guard_local.py'],input=json.dumps(payload),text=True,check=True)
PY
systemctl is-active daemon-coverage-guard.timer
systemctl show daemon-coverage-guard.service -p RestrictAddressFamilies -p IPAddressDeny
```

Expected: healthy collection, submitted test message, unchanged Wazuh
configuration, no recovery changes and a private checkpoint path. Keep raw
receipts and internal source identities inside the network. Fresh hosts use
`install_host.py` only after enrollment; its stdin object requires `role`,
`name` and the reviewed `worker` source. It creates the machine-ID binding and
native five-minute timer, with up to one minute of jitter.

## Controller upgrade

The controller predecessor fingerprint for this rollout was
`f4257e3e7ca0a2e17d6f091ccd1d5c2597e7a526073420c831a62b9f639860dc`.
The query helper must not already exist for this first upgrade. Review existing
timer/service permissions before execution. As root on the controller:

```sh
python3 - <<'PY'
import json,pathlib,subprocess
payload={'old_sha':'f4257e3e7ca0a2e17d6f091ccd1d5c2597e7a526073420c831a62b9f639860dc',
         'collector':pathlib.Path('aggregate.py').read_text(),
         'query':pathlib.Path('delivery_query.py').read_text()}
subprocess.run(['python3','upgrade_collector_local.py'],input=json.dumps(payload),text=True,check=True)
PY
systemctl is-active daemon-coverage-receipts.timer
systemctl show daemon-coverage-receipts.service -p Result -p ExecMainStatus
```

The collector reads `/var/lib/daemon/coverage-guard/current.json` from ten
reviewed hosts and writes
`/opt/daemon/state/phoenix/coverage-remediation-current.json`, mode 0640.
The query helper is `/usr/local/libexec/daemon-delivery-query.py`, root 0700.
It travels through existing controller-to-Security-Onion SSH, not a new public
API. The query has a six-second server budget, twelve-second process deadline,
100-hit/one-MB response bounds and source-identity verification. The controller
SSH process has a twenty-second deadline. The existing collector unit retains
its ninety-second deadline.

## Acceptance and routine operation

1. Confirm all ten local collection states remain healthy and guard timers
   active. Confirm source configuration hashes are unchanged.
2. Allow ingestion and the next native five-minute collector run. Do not call
   an immediate first miss an outage. Verify each fresh marker's source
   identity and absence of partial search results.
3. Confirm `delivery_summary.verified` equals the reviewed ten-host scope.
   Separately inspect maintenance, query-failed, stale or identity-review rows.
4. Verify subsequent **native** timer runs advance observed times without
   manual starts. Canary IDs remain stable inside the fifteen-minute limit;
   later guard runs produce new IDs and require new evidence.
5. Open Phoenix **Security → Coverage → Evidence & gaps**. The row should show
   collection and actual Security Onion delivery status, dated verification and
   freshness limits. A stale overall receipt must not appear fresh.

Delivery failure is read-only evidence. Investigate source syslog/journal,
forwarder queues/TLS, collector identity, stream mapping and search health before
changing agents or retention. An observer's name cannot establish source
identity. A verified syslog canary does not prove every event type. Monitor
audit backlog/loss and log storage separately. Emission volume is at most about
960 small test messages per day across ten hosts, before pipeline duplication;
existing retention controls remain applicable.

## Media audit extension

The three media guests reused `audit_privilege.py`; no new manager rule was
needed because local rule 120561 was already deployed. Prerequisites include
x86_64, active mutable audit configuration, auditd/augenrules, over one GiB of
audit log headroom and a Wazuh subscription to `/var/log/audit/audit.log`.
The installer refuses existing managed rules or colliding keys.

```sh
python3 audit_privilege.py
python3 probe_audit_local.py
auditctl -s
systemctl is-active auditd wazuh-agent
```

Accept only after correlating exact child PID, agent ID, audit key and test
timestamp through local audit, Wazuh manager alert and index. The probe executes
`kmod --version`, never loads modules. Do not change authentication, bootloader
arguments, disk-full shutdown policy or vendor assessment scoring to force a
passing number.

## Rollback

Each upgrade prints a private checkpoint path. Review and substitute that exact
path; never select an arbitrary backup with a broad wildcard. Stop the specific
guard timer briefly, restore only its prior worker with mode 0700, start the
timer, and verify collection/configuration. Restore the controller collector
from its matching checkpoint, remove only the newly introduced query helper,
and run its receipt service. Preserve prior evidence as historical. No agent or
application restart is required for these worker rollbacks. A failed initial
upgrade restores its previous worker automatically.

To undo this audit extension, remove only
`/etc/audit/rules.d/65-daemon-privilege-module.rules`, run `augenrules --load`
and compare against the printed private pre-change checkpoint. Never flush all
audit rules. No manager rule rollback is needed for this three-host extension.
Removing these components removes their new visibility; confirm Phoenix
accurately states that limitation afterward.
