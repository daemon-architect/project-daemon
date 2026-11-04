# Cache recovery and simultaneous security findings

> **November 4 current metrics:** [Actual worker/adapter, protected fresh bootstrap, fixed MON consumer and executable native proof](../../phoenix-clean-install/providers/metrics/README.md) supersede dated metrics source/placement below. Other MON and producer rebuilding stays separate.

> **November 4 current watchdog:** [Actual source, independent supervision, operator-hold/history repair, fresh bootstrap and executable acceptance](../../phoenix-clean-install/providers/watchdog/README.md) supersede dated watchdog source/placement below. Historical receipts keep their original dates. Complete exporter and whole-environment acceptance remain separate.

> **November 4 current guardian:** [Source, actual 21-contract registry, safe fresh placement, bounded recovery/sandbox, executable acceptance and rollback](../../phoenix-clean-install/providers/freshness/README.md) supersede the dated guardian source/placement below. Earlier measurements retain their original dates; full environment acceptance remains unfinished.

A final independent check found a real DNF metadata-transfer timeout on Media Download. The observer correctly reported a workflow failure, but the guardian then omitted three fresh integrity findings from its exporter row. This follow-up repairs the cache's missing retry/deadline and preserves both kinds of attention together.

[Actual implementation](source/) · [Deployment and rollback](RUNBOOK.md) · [Source hashes](source-index.json) · [Dated native acceptance](acceptance.json) · [Earlier service activation](../auxiliary-library-activation/README.md)

## What runs independently

The existing `dnf-makecache.service` now has a ten-minute deadline and `Restart=on-failure` with a five-minute delay and three-start ceiling over two hours. Its existing timer and package/repository policy remain. A slow mirror cannot leave an unbounded cache job running forever, and a single transient failure has bounded native retries. Configured retry behavior was checked natively; no production repository was deliberately broken to force a retry demonstration.

The guardian preserves a fresh producer's security-finding count even when workflow or schedule attention is also present. The existing exporter already supports an unhealthy source with a nonzero finding count; it did not require a change. Source health remains attention, while known fresh findings remain counted. Expired, future, missing, nonfinite, boolean and negative timestamps do not become current evidence. Unavailable evidence retains its separate freshness alarm; this is not an assertion of zero findings on an unobserved host.

## Actual acceptance

The recorded failure was Curl 28 with a slow-transfer condition. Current VPN handshake and official repository HTTPS probes passed; these checks do not identify why that selected transfer was slow. All three subsequent forced metadata-refresh commands returned zero and created metadata caches. Dated root-owned receipts establish the result; all three loaded native cache units subsequently completed successfully with real start/exit timestamps. Workflow execution returned to healthy, zero unavailable hosts, with all three original integrity findings retained.

Seventeen tests passed: nine actual guardian/export-path cases and eight preserved exporter contracts. Tests use temporary files and mocked system commands, including simultaneous workflow failure plus three security findings, failed schedule, stale/future evidence and malformed clocks. Native guardian/dependency source is included with the exact before/after transformation hashes.

No package installation, application restart, reboot, integrity baseline acceptance, TLS verification bypass, signature-policy change or update-permit relaxation was performed. The earlier twelve process activations and new auxiliary timers remain accepted separately. Four kernel activations, original integrity/provenance review and sustained unattended/recovery acceptance remain open.
