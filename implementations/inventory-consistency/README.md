# Phoenix R63: visible package-index consistency and manager inventory repair

The manager's 445 installed package records were collected locally but absent from the package index. Remote inventories were intact. The repair restored all 445 indexed manager documents without deleting indexes, alert history, remote agent databases or the collector's authoritative cache. All twelve systems now have matching collected/indexed counts. Manager package identities also match across collector, database and index after normalizing four whitespace-only architecture fields to the indexer's absent architecture representation.

![Live manager inventory in Phoenix R63](inventory-live.png)

Captured October 22, 2026 from the deployed authenticated Phoenix `#security-coverage` page, filtered to WAZUH. This is current operational evidence at capture time, not a mockup or a promise of continuous health. It shows 445 collected and indexed packages and the still-incomplete 58 percent configuration score. The image and metadata were reviewed for outbound exclusions.

## Diagnosis and repair

The first attempt backed up the manager database and cleared only its derived `sys_programs` projection while preserving the Syscollector source. It did not complete synchronization. Version-matched vendor source showed that an unchanged cached manager checksum can bypass recalculating the table. Invalidating the two checksum values for the manager's `syscollector-packages` row allowed the native synchronization path to restore the data and index it. No package names or raw host records are included in this publication.

`manager_package_resync.py` consolidates those two validated stages into a guarded repair for Wazuh **4.14.9**. The consolidated form was syntax-checked; it was not rerun after recovery. This is a locally engineered operational repair grounded in vendor implementation, not a vendor-provided general reset procedure. It requires root access, a healthy indexer, matching collector/manager package identities, healthy SQLite databases and sufficient space. It stops only wazuh-manager, takes a root-only SQLite backup, clears only the manager package projection and its cached checksum values, and restarts the manager. Analysis pauses briefly; agents and indexer are not restarted. Errors restore the specific package table and checksum fields, retaining unrelated data.

Do not schedule this repair or use it on a different version/schema without review. Do not clear healthy data to improve a dashboard score. The script's successful return means resynchronization was requested, not that acceptance passed.

```sh
# Only after confirming this specific defect and reviewing the source:
/var/ossec/bin/wazuh-modulesd -t
systemctl is-active wazuh-manager wazuh-indexer filebeat
python3 manager_package_resync.py
```

Accept only after comparing actual package identities in the preserved collector cache, manager database and package index; verify every previously represented remote agent remains present. Confirm database integrity and manager/indexer/Filebeat health. The recorded acceptance includes a later repeated observation with the same 445 documents. A zero package count or an active service alone is not success. If reconstruction fails, stop the manager and restore only `sys_programs` and the package checksum fields from the root-only checkpoint under `/var/lib/daemon/security-hardening/manager-package-resync-*`; do not replace unrelated current tables or delete historical indexes.

Vendor references for the installed version: [Syscollector initial scan and synchronization](https://github.com/wazuh/wazuh/blob/v4.14.9/src/wazuh_modules/syscollector/src/syscollectorImp.cpp), [checksum comparison and caching](https://github.com/wazuh/wazuh/blob/v4.14.9/src/wazuh_db/wdb_integrity.c), [inventory indexing subscription](https://github.com/wazuh/wazuh/blob/v4.14.9/src/wazuh_modules/inventory_harvester/src/inventoryHarvesterFacade.cpp).

## Recurring visibility

`package_index_consistency.py` adds one bounded local index aggregation to the existing Enterprise coverage collection. It compares each registered system's collected count with its indexed count, including manager ID 000. It rejects timed-out, failed-shard, truncated and inexact aggregates. An unavailable index is represented as unknown, never zero or healthy. It uses the existing local indexer CA/client identity with root-only file access; it adds no network listener or credentials. The existing credential's privilege scope is unchanged.

`collector.patch` connects the helper to the existing collector. `ui.patch` exposes collected/indexed counts, observation time and explicit mismatch/unavailable warnings in Software inventory and Evidence & gaps. Collection cadence follows the existing Phoenix coverage pipeline. Warnings are dashboard indicators; this change does not add an external notification channel or automatic database repair. Equal counts do not prove equal contents, freshness, vulnerability remediation or complete security coverage.

```sh
python3 -m unittest discover -s . -p 'test_package_index_consistency.py'
# On the manager, after a root-only backup and reviewing the exact diff:
install -m 0600 package_index_consistency.py /usr/local/libexec/package_index_consistency.py
cd /usr/local/libexec
patch --dry-run -p0 < /reviewed/path/collector.patch
patch -p0 < /reviewed/path/collector.patch
python3 -m py_compile daemon_wazuh_coverage.py package_index_consistency.py
```

Do not execute the collector directly into shared logs: its normal return contains internal monitoring data. Validate through the established authenticated collector path. On deployment, all twelve counts matched. Four unit tests cover absent manager data, unavailable indexing, normal matching and four forms of incomplete response. Browser acceptance used live data for all twelve rows, then browser-only modified responses to test failure warnings; production data was not changed by those simulations. Desktop/mobile checks passed without JavaScript errors. Browser tests bypassed certificate validation and therefore do not establish client certificate trust.

## Phoenix deployment and rollback

The deployment cloned the existing R62 release into `phoenix-R63`, patched `command.js`, updated the R63 asset references in `index.html`, syntax-checked JavaScript with Node, generated the source-hash manifest and updated the release metadata. The `/opt/daemon/phoenix-next/web` symlink switched atomically. No API or application restart was required. R62 and its release metadata remain available under the recorded root-only rollback checkpoint `/var/lib/daemon/patch-evidence-R63`.

For a rebuild, apply `ui.patch` to the reviewed R62 `web/command.js`, update its matching HTML cache/version references, generate the release manifest using the established release workflow, and run authenticated acceptance before promoting the symlink. Avoid patching an unrelated newer release. To roll back, restore the saved release metadata while retaining its ownership/mode and atomically repoint the web symlink to the saved previous release. Restore the saved collector and remove only the added helper if its consumers have also been rolled back.

Remaining work: role-aware configuration hardening, media operations' next post-activation unattended update acceptance, and complete cross-system rebuild acceptance. Manager package-index recovery is complete at this checkpoint; broader security remediation is not.
