# Finding and using an implementation

[Home](../../README.md) · [Systems](../infrastructure/README.md) · [Connections](../infrastructure/connections.md) · [Automation](automation.md) · [Decisions](../decisions/README.md)

Choose the system name from the homepage or network guide. Its handbook explains the installed role, physical and logical connections, consumers, configuration, automation, operating checks, recovery and acceptance. You should not need a commit history search to understand the current design.

## Example: understand Caladan

Open [Caladan](../infrastructure/caladan.md). Its connection table identifies all four NIC/switch pairs and the single-flow/aggregate distinction. Its dataset table explains which storage purpose and consumer each boundary serves. Open [rolling recovery verification](automation.md#rolling-recovery-verification) to follow inputs, GUID checks, task/property gates, receipt and failure behavior. The [source link](../../implementations/rolling-recovery-retention/completion_verifier.py) is the implementation; [the component runbook](../../implementations/rolling-recovery-retention/README.md) supplies target paths, tests, cron/hash pin, expected fields, native policy changes and rollback limits. [The decision](../decisions/README.md#storage-and-recovery) explains why a rolling verifier replaced the fixed migration snapshot requirement.

## Example: understand a change to Cerberus

Open [Cerberus](../infrastructure/cerberus.md), choose [profile switching](automation.md#proton-profile-switching), and follow the named worker/receiver functions. Identify the web request, protected store, media hold acknowledgements, pinned receiver, configuration comparison, tunnel check and result. Read the [activation runbook](../../automation/proton-activation/README.md) and [recovery tests/limits](../../automation/proton-activation/RECOVERY-VALIDATION.md) before treating a successful profile switch as proof of every rollback mode. The decision is tied to the operator's protected management access and acquisition privacy requirements.

## What the file types mean

| File / record | How to use it |
|---|---|
| System handbook under `docs/infrastructure/` | Start with the system and follow its connections/source; current summaries distinguish dated measurements |
| Component `README.md` | Deployment target, prerequisites, invocation, installed paths, expected results, stop conditions and rollback for that component |
| `.py`, `.sh`, `.rsc`, `.js` | Actual code or explicitly labeled extraction; read its runbook first, because not every file is a standalone installer |
| `.service`, `.timer`, configuration fragment | Native execution identity, scheduling and resource/trust boundary; inspect effective drop-ins as well as the base file |
| `.patch` | Change relative to a matching existing baseline; not a complete application or universally applicable command |
| `test_*.py`, fixture or promtool rules | Scoped tests; an offline pass does not establish live deployment or recovery |
| Receipt / evidence JSON | Dated observed result and limits; never fabricate a receipt to satisfy a gate |
| Screenshot | What the deployed interface showed at capture; not current service health |
| Diagram | Authored topology/relationship explanation with stated evidence; not live firewall authorization |
| Decision record | Requirement, supported implementation choice, consequences and acceptance links |

## Before running a script

Read its target host and prerequisites. Confirm whether it observes, installs, changes configuration, queues an action, deletes data or reboots. Use only the component's actual invocation; do not infer command-line flags from a filename. Fill explicit placeholders privately, keep pinned trust and secret inputs outside Git, and stop if the required native producer, schema, scope or recovery evidence is missing. A preview is useful only if the component actually implements it.

For example, [backup pruning](automation.md#workload-backup-pruning) has a real `apply=false` stdin preview; [the hypervisor update cycle](../../implementations/proxmox/hypervisor-updates/README.md) can install on its first explicit run and must not be described as a dry run. [Original dataset retirement](automation.md#original-filesystem-retirement) is a completed historical destructive operation, not a general cleanup tool.

## Follow the result, not just the launch

A queued operation, exited service, fresh summary and working application establish different things. Inspect the documented receipt and the actual consumer. Keep installed versus running versions, logical deletion versus physical reclamation, enrollment versus indexed delivery, quorum versus storage, and configured versus active bond members distinct. Read [Status](../CURRENT-STATUS.md) for acceptance and [Delivery history](../delivery-history.md) for older checkpoints.

A complete rebuild requires all component prerequisites and an isolated end-to-end demonstration. The current repository states that gap explicitly in [Build & operate](../IMPLEMENTATION.md) and the [rebuild contract](../REBUILD-CONTRACT.md).
