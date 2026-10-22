# Phoenix R62: restore Priorities review evidence

The derived event index contained 49,500 observations, but root-owned mode-0640 database/status files excluded the `phoenix-web` API account. The UI received an unavailable lookup and rendered an empty selector. Corrected both the producer and the empty state.

## Implementation

`indexer.py` now sets the existing API group on the database and each atomically replaced status file. Files remain root-owned 0640; the API has read access but no database/directory write access. The publisher remains root. No new group membership, broad directory permissions, listener or API restart was required.

SQLite uses DELETE journaling so a read-only API reader does not need to create WAL/shared-memory sidecars in the protected directory. Existing transaction behavior, bounded ingestion, 50,000-row limit and original log retention are preserved. This may increase writer journal I/O compared with WAL; concurrency and latency under sustained ingestion remain monitoring items rather than a throughput claim. One-second API lookup timeout is unchanged.

`ui.patch` disables an empty linked-observation selector, displays a meaningful placeholder and gives an explicit collection/retention explanation. Real observations remain selectable. Header, footer, history, cache identifier and release manifest were updated to R62; R61 remains available for rollback.

## Deployment

Verify the actual API account/group and current publisher path before applying. Require the index service to be inactive, compare source hashes, and preserve the previous publisher under a root-only checkpoint. Atomically replace `/opt/daemon/phoenix/execution/argus_event_index.py`, retaining its permissions. Run `systemctl start phoenix-argus-event-index.service` and verify completion.

As the real API account, open `/opt/daemon/state/phoenix/argus-event-index.sqlite` with SQLite `mode=ro` and read the status JSON. Confirm database and parent directory remain non-writable to that account. Repeat after another publisher run to test atomic replacement persistence. Never publish actual event bodies, endpoints or local index files.

Deploy the frontend as a copied versioned release with an atomic web symlink switch, matching release metadata and regenerated hashes. Rollback restores the prior publisher and frontend release/metadata. If restoring WAL behavior, first stop new derived-index writes and review active readers; do not delete original logs or arbitrarily chmod the state directory. A restored pre-fix ownership policy also restores the evidence-access defect, so rollback is not acceptance.

## Verification

- Temporary-database test checks repeat publication, group/mode preservation, read-only queries, DELETE journal mode and exclusion of raw message fields.
- Real API account read all 49,500 indexed rows and status; database/directory writes remained denied.
- Real authenticated review returned all 845 referenced observations; selection of another observation worked.
- A browser-only simulated empty response produced the disabled explanation rather than a blank control. This was explicitly a test, not production data.
- A second actual publisher run retained access. No JavaScript errors.

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s . -p test_index_access.py`. Browser verification ignores certificate validation and does not claim TLS trust acceptance. Retained-index evidence remains bounded; historical findings may legitimately have no live indexed observations.
