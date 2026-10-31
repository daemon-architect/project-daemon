# Native integrity validation in Phoenix

> **31 October failure-path follow-up:** [Bounded cache recovery, durable native acceptance and cross-failure security counts](../cache-and-finding-resilience/README.md). Fresh integrity counts now remain exported during unrelated workflow/schedule failures. Real cache refreshes passed; no finding/baseline was suppressed.

> **31 October service-activation follow-up:** [Bounded auxiliary worker, native units, exact commands, 32 tests and dated acceptance](../auxiliary-library-activation/README.md). All twelve media retained-library processes are cleared; the existing observer discovered the three schedules automatically. Four kernel-activation warnings and the three integrity findings remain.

> **31 October consumer follow-up:** [Phoenix R69.8 source and acceptance](../phoenix-evidence-review/README.md) preserve producer timestamp/stale semantics, page scope and focused controls. Existing observer schedules, source registry and retained findings are unchanged. Earlier version-specific receipts below are historical.

Three media systems kept reporting AIDE differences after legitimate package and service changes. A single warning count did not distinguish package byte matches, local configuration, generated files, missing paths or an actual execution problem. This addition retains the original AIDE result and attaches specific native evidence through the existing scheduled jobs and Phoenix R69.6.

[Source and hashes](source-index.json) · [Exact deployment and rollback](RUNBOOK.md) · [Dated acceptance](acceptance.json) · [Existing collector supervision](../collector-autonomy/README.md) · [Automation reference](../../../docs/reference/automation.md)

## What the operator sees

Phoenix → Assets → Security coverage → Unattended operation shows **workflow checks passed** separately from **security findings requiring review**. Expanding the affected systems shows:

- SELinux, account/group database and applicable nginx configuration results.
- Counts matching the installed RPM database, configuration differences, generated policy/cache paths and other package differences.
- World-writable regular files, privileged modes/capabilities on paths without a unique RPM owner, unreadable metadata and unexpectedly missing paths.
- Present/missing paths without unique current RPM ownership, observation dates and explicit baseline/provenance limits.

No private file paths, account output, credentials or arbitrary command output are forwarded. Unknown or malformed evidence is unavailable; missing inspection is not a clean result. The existing fixed management probe, authenticated API and renderer are reused. No service, listener, agent or framework was added.

## Execution and trust boundaries

The existing daily `daemon-integrity-triage` worker imports [integrity_validation.py](source/integrity_validation.py). It still attributes AIDE paths against installed RPM records, preserves its original classifications and writes private mode-0600 details. Enrichment adds bounded aggregate metadata and read-only native checks. The native unit retains `ProtectSystem=strict`, `NoNewPrivileges`, private temporary storage, 50% CPU quota, idle I/O scheduling, 256 MiB memory limit and nice level 15.

Nginx's self-test can open configured log files. Native acceptance exposed a different result inside the read-only daily unit than through management. The implementation therefore defers only that fixed check to the existing five-minute management probe. It executes exactly `/usr/sbin/nginx -t`, captures its result without forwarding output, and publishes a separate observation time. The daily sandbox was not loosened. It does not reload/restart nginx, change its configuration or accept caller-selected commands.

[automation_probe.py](source/automation_probe.py) validates exact category/check inventories, bounded integer counts, scan/worker timestamps and the unchanged-baseline flag before forwarding. An incomplete receipt becomes an evidence failure; native configuration/permission risks become security findings. The original AIDE finding is retained. The compatible restricted Wazuh probe has no media-integrity dependency and was left unchanged; its shared function fingerprints and live wire contract were checked. Authentication was not changed.

[patch_integrity_view.py](source/patch_integrity_view.py) is the narrow R69.5-to-R69.6 UI/release overlay. Existing escaping, routing, refresh behavior and operational authorization remain. The source is linked directly rather than presented as a complete Phoenix installer.

## Verified outcome and remaining limits

All 12 registered Enterprise consumers passed candidate preflight with zero workflow execution issues. The current review covers 12,508 reported paths: 6,421 match installed RPM content; 19 differ at package configuration paths, nine at generated policy paths and three at conversion-cache paths. No other RPM-content difference was found in these reports. Of 3,301 paths without unique current RPM ownership, 858 were already absent and 2,443 present. Removed paths were not deleted by this check.

Native metadata inspection found no world-writable regular file, unowned privileged mode/capability, unreadable metadata or unexpectedly missing path in that scope. SELinux was enforcing; group checks passed. At the initial validation checkpoint each host retained one missing-home account warning. The subsequent [guarded account-state repair](../rpc-account-state/README.md) resolved all three; current native account checks pass. Historical acceptance below retains its original dates. No unexpected local UID-zero or duplicate numeric account ID was found. Applicable nginx tests passed through the management probe; nginx is not installed on the download host.

The unchanged AIDE database hashes were checked before/after native execution. Three baseline findings remain visible and alarmed. **These are not three confirmed malware infections, and this investigation does not prove that every difference is authorized or every third-party file authentic.** Generated-path labels are context, not an approval. A package byte match does not validate every current owner, mode or capability. A signed-artifact/provenance review and deliberate baseline maintenance remain separate work.

Forty-two tests passed, including preserved scheduling, forced-command and observation-window regressions. The deployed view passed desktop 1440 px/mobile 390 px checks with three evidence panels, no JavaScript error, no horizontal overflow and retained expanded details during refresh. Browser TLS was bypassed for that visual automation; certificate trust is not established by it. No screenshots are included. Seven-day workflow observation and independent application/recovery acceptance remain incomplete.


## Publisher provenance follow-up — 31 October

[Current native worker, reference gates and R69.7 evidence](../publisher-provenance/README.md) additionally attribute 2,038 installed third-party files against their exact publisher bundles. Original RPM classifications and the three AIDE findings remain unchanged. Prowlarr has 242 absent reference updater files that remain counted. This supersedes the earlier lack of a byte-level publisher comparison for these three app roots; historic authorization, metadata and CVE assessment remain distinct.
