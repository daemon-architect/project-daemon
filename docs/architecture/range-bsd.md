# BSD Range engineering scope

Status: authorized implementation work; capabilities below are planned unless explicitly verified.

## OpenBSD
Use native PF for internal Range segmentation, egress restriction, rule-order and firewall-log exercises. Add a native httpd/relayd TLS frontend for certificate, reverse-proxy and backend-health/failover exercises. Preserve management access and retain a tested recovery route before changing PF.

## FreeBSD
Provide separate web, application and database jails. Use disposable ZFS-backed data for snapshot restoration, file-integrity and deletion-recovery exercises. Inspect the existing filesystem first; do not convert or erase the boot disk to obtain ZFS.

## Separate exercise visibility
Follow-on components are a dedicated Range packet sensor, isolated exercise logging and a scenario controller. Record expected detections, actual observations and reset results. Keep Range endpoints out of the Enterprise Security Onion Fleet policy. Evaluate supported Wazuh collection separately.

## Acceptance gates
1. Verified pre-change backups and management access.
2. Version, native-service, filesystem and resource inventory.
3. Bounded changes with rollback for each service.
4. Functional tests and scoped isolation checks.
5. Logging evidence, reset verification and operator documentation.
6. Return temporarily started guests to their prior stopped state after maintenance.

## Current evidence
Both BSD guests have verified controller SSH administration. OpenBSD native TLS proxy and scoped port-access checks passed. FreeBSD has a separate healthy ZFS exercise pool and a successful disposable file snapshot/restore test. Both guests were gracefully stopped and post-change cold backups succeeded. See the phase-one runbook and evidence for scope and limitations. At that phase-one checkpoint no application jails were claimed. Later [three jail foundations](../runbooks/range-jail-foundations.md) passed isolated lifecycle checks; networked applications remain unfinished. A provisioned sensor/control guest is not proof of an accepted sensor/scenario service. [Full Range guide and inventory](../showcase/range.md).

This document contains no live addresses or authentication material.
