# Bounded investigation worker

System context: [argus](../../docs/infrastructure/argus.md) · [phoenix](../../docs/infrastructure/phoenix.md) · [Automation explanation](../../docs/reference/automation.md) · [Engineering decisions](../../docs/decisions/README.md)

This is a reviewed copy of the deployed deterministic IOC evidence worker as of 15 October 2026. It is included so reviewers can inspect the implementation behind the showcase, not as a standalone installer.

## Execution path

1. Read the existing Phoenix case snapshot and reject stale seed collection.
2. Select up to six Enterprise cases, with least-recently-attempted cases first.
3. Construct exact, structured Elasticsearch filters for the triggering flow/source endpoint and a bounded time window.
4. Query Security Onion through the established controller-to-sensor transport. The sensor uses its local TLS trust and credential configuration; no credentials are bundled here.
5. Evaluate collected DNS, endpoint and alert context using deterministic checks.
6. Save the trigger, query, structured response and result; publish a small result index for Phoenix.
7. Retain seven days of local receipts. Source-system log retention is not changed.

## Prerequisites and limits

Requires the deployed Phoenix case schema, existing Argus bridge module and trusted SSH setup, sensor-side native Elasticsearch credentials/CA, and controller state permissions. Paths reflect the actual deployment. Do not run this file on an arbitrary host expecting it to discover or configure those dependencies.

The systemd deployment supplies process memory/CPU limits, read-only system paths, a bounded timeout and a five-minute post-completion schedule with jitter. Those deployment files are not included in this source excerpt. Historical Wazuh query integration is unfinished. No external reputation lookup, active scanning, containment or model inference occurs here.

## Tests

From the repository root:

```bash
python3 -m unittest discover -s tests/investigations -p 'test_*.py'
```

Tests use synthetic documentation addresses and do not contact the lab. They check query bounds, address validation, empty-evidence interpretation, alert verdict limits and playbook selection. They are not end-to-end SOC acceptance tests.
