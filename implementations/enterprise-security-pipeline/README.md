# Enterprise inventory indexing and audit detection repair

> **Later acceptance (October 22, Phoenix R63):** The manager package-index gap below was repaired. All 445 manager package identities match across source/database/index after blank-architecture normalization; all twelve inventory counts agree. Earlier outstanding-index statements are historical. [Repair, recurring checks and verification](../inventory-consistency/README.md).

Implemented 2026-10-21. All twelve local agent inventories synchronized, while the inventory search indexes represented only one agent. Recent alerts existed for all twelve agents; registration and alert delivery did not prove inventory indexing. Rotated manager logs showed repeated indexer connector initialization and synchronization failures.

## Repair and dependencies

`repair_indexer.py` checks the manager's configured TLS endpoint with certificate verification and the existing protected credential. It creates a root-only checkpoint, stops only wazuh-manager, copies the keystore for rollback, supplies the existing credential to wazuh-keystore over standard input, and starts the manager. It does not reset passwords, delete indexes or delete queues. Filebeat and the indexer remain running. A manager restart briefly pauses analysis. The credential source is an established private local store; that file and checkpoint contents must never be exported. This is a guarded manual repair, not an unattended restart loop.

The package index began growing immediately after this repair. `pipeline-acceptance.json` records actual per-agent coverage, including any agents still missing at capture time. Missing data is not a vulnerability-free result. Current synchronization and complete indexed coverage must be checked independently.

## Audit detection

Forge and LOG had working audit watches and collectors, but their configured audit keys were not mapped into alerts. `audit_detection.py` adds local rule 120560 for a fixed set of identity, SSH, audit, host identity, time, privilege-scope and MAC-policy audit keys. The rule inherits the audit grouping and Python audit grouping so the latter does not swallow a watched change. Level 5 means review a security-configuration change, not confirmed malware. Vendor rules remain unchanged.

The installer refuses rule-ID collisions and existing managed files, sets service-readable ownership, validates analysisd configuration, and runs both positive and unrelated-key negative logtests before restarting the manager. Logtest diagnostics may be written to stderr, so the acceptance harness checks both streams. Tests use synthetic data only. The local rules file is `/var/ossec/etc/rules/daemon_audit_configuration_rules.xml`.

## Operations and acceptance

Run either script only through existing authorized root access on the Wazuh manager after reviewing prerequisites. Do not run repeatedly to mask underlying errors. Observe service health and connector initialization after restart. Query per-agent cardinality in the system, hardware and packages inventory indexes; compare to the twelve-agent local inventory. Verify queued indexing converges before declaring full coverage.

For audit acceptance, create and immediately remove a clearly labeled non-configuration marker in the watched audit directory of the test hosts. No production settings need changing. Confirm rule 120560 for each host reaches the manager and search index. Export only aggregate receipts, not raw event contents. Collector event counts alone are not manager acceptance.

Rollback: stop the manager before restoring its private keystore checkpoint, preserving ownership and permissions; start and verify it afterward. For the detection, remove only the managed local rules file, validate with `/var/ossec/bin/wazuh-analysisd -t`, and restart the manager. Retain the rule if any later changes depend on it until those dependencies are reviewed.

Official references: [keystore input](https://documentation.wazuh.com/current/user-manual/reference/tools/wazuh-keystore.html), [connector troubleshooting](https://documentation.wazuh.com/current/upgrade-guide/troubleshooting.html), [custom rules and validation](https://documentation.wazuh.com/current/user-manual/ruleset/rules/custom.html).
