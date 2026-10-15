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
Both existing BSD guests have completed cold backups. Both have been started for assessment. FreeBSD answers SSH from the hypervisor; the operator-workstation path is not yet usable. OpenBSD management access remains under investigation. No new PF rules, jails, ZFS datasets, sensor or scenario-controller capabilities are claimed.

This document contains no live addresses or authentication material.
