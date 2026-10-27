# Enterprise Wazuh

[Home](../../README.md) · [Systems](README.md) · [Connections](connections.md) · [Automation](../reference/automation.md) · [Decisions](../decisions/README.md) · [Status](../CURRENT-STATUS.md)

Wazuh owns Enterprise endpoint security assessment and host evidence. It is separate from [Argus/Fleet](argus.md). Phoenix joins their evidence without treating enrollment as compliance. [Security overview](security.md), [coverage automation](../reference/automation.md#coverage-freshness).

## Platform and responsibility

The dated inventory records DAEMON-WAZUH-01 on Forge-01 with 4 vCPU, 8 GiB memory and Rocky Linux 9.8. The central manager/indexer/dashboard upgrade record is 4.14.9, with Filebeat output and green index accepted in that checkpoint. Later delivery/inventory work has its own receipts. [Guest inventory](../../implementations/proxmox/rebuild-inventory/GUESTS.md), [upgrade and initial limits](../../automation/enterprise-security-assurance/README.md).

## Connections and data meaning

| Evidence | Producer / consumer | Interpretation |
|---|---|---|
| Agent online state | Endpoint and manager | Identity/transport status, not proof all logs are indexed |
| Package inventory | Agent collection → manager database → index → Phoenix | Collected and indexed counts must be compared; old metadata may conceal a gap |
| Configuration assessment | Applicable host controls and recorded SCA result | Score is a finding set, not a compliance certificate; applicability matters |
| Log/audit delivery | Source marker → local audit/log → manager → searchable index | Unique source-attributed receipt proves the tested path/time only |
| Manager host visibility in Fleet | Wazuh host's Elastic Agent → Enterprise Fleet | A separate endpoint role, not proof of Wazuh agent health elsewhere |

Appliances use their supported remote logging/agentless evidence; the UI must state destination and proof. Range/Sandbox Wazuh roles stay separate from Enterprise Fleet scope. [System connections](connections.md).

## Source and decisions behind the repairs

| Implementation | Problem addressed / actual effect |
|---|---|
| [Inventory consistency](../../implementations/inventory-consistency/README.md) | Separates package collection from manager/index persistence; publishes dated synchronized counts instead of equating a connected agent with complete inventory |
| [Manager security coverage](../../implementations/manager-security-coverage/README.md) | Manager-specific assessment and permission applicability rather than pretending an ordinary endpoint path applies unchanged |
| [Enterprise audit collection](../../implementations/enterprise-audit-collection/README.md) | Bounded host audit evidence and fixed metadata collection |
| [Source-to-index delivery](../../implementations/enterprise-delivery-proof/README.md) | Identity-bound recurring markers and matched destination evidence; tests delivery instead of only sender configuration |
| [Coverage guards](../../automation/enterprise-security-assurance/README.md) | Five-minute endpoint checks with approved narrow repair, cooldown/daily limits, maintenance and rollback; no guessed replacement config |
| [Runtime acceptance](../../implementations/enterprise-runtime-acceptance/README.md) | Package installation and service/library/kernel activation evaluated separately |

## Operations and failure behavior

On an eligible Enterprise endpoint, `systemctl status daemon-coverage-guard.timer` inspects its schedule. The guard can restore the approved LOG subscriptions and start/restore boot startup for a stopped approved agent after validation. Invalid configuration remains a finding; attempts are limited and a failed repair restores the prior file. This worker does not change passwords, firewall policy, routes, guest power or arbitrary applications.

On CTRL, inspect `daemon-coverage-freshness.timer` and the current coverage receipt. The freshness watchdog queues collectors; it does not restart endpoint agents. [Actual source/guards/results](../reference/automation.md#coverage-freshness). For Wazuh itself, use the manager's accepted restricted observation path rather than enabling disabled guest execution for convenience.

## Security configuration and recovery limits

Treat a CVE match as a package/advisory finding requiring applicability/exposure review, not proof of compromise. Do not suppress a control solely to increase the percentage. Existing password-authentication policy is an operator requirement and is not changed by these documentation or guard workflows.

The upgrade's protected VM checkpoint and native configuration must be recovered together through the matching version procedure. Restore and manager/indexer/dashboard consistency are separate from agent reconnection. The repository contains individual repairs, tests and receipts; a complete independent Wazuh bootstrap and full disaster-recovery acceptance remain part of [rebuild work](../REBUILD-CONTRACT.md).
