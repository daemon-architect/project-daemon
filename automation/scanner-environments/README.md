# Environment-scoped Nmap and Phoenix interface cleanup

## Operator workflow
Open Operations → Network tools. Select Enterprise, Range, DMZ or Sandbox; a dialog lists catalogued machines and addresses in that environment. Search, select individual machines or up to 64 eligible entries, then apply the selection. Select a fixed inspection profile and press Run Nmap. Choosing an environment or opening a dialog never starts a scan. Dialog choices survive automatic polling. Enterprise combines its infrastructure and media subnets according to the existing policy. Missing/stopped machines without current eligible catalog addresses are not automatically started; Sandbox remains unavailable pending an isolated origin.

Profiles include host discovery, top-100 TCP ports, light service identification, web ports, remote administration, database/cache ports, top-1,000 TCP ports, and three reviewed NSE vulnerability checks. Expanded ports, service identification and NSE require one machine. Target IDs are revalidated against current environment membership at submission and execution. Unknown, duplicate, cross-environment, disabled and stale selections fail closed. Existing service diagnostics remain available.

The fixed NSE profile runs smb-vuln-ms17-010, ssl-poodle and ssl-ccs-injection against TCP 443, 445, 8443 and 9400, with light service identification, 15-second script timeouts, a 90-second host timeout and the existing 180-second worker deadline. The vendor classifies these scripts safe/vuln; active probes can still affect fragile software. No arbitrary script names, argument fields, brute-force credentials, exploitation or broad vuln-category execution is exposed. TCP probing uses the existing rate cap; it is not claimed to rate-limit every NSE application exchange.

Official references:
- https://nmap.org/nsedoc/scripts/smb-vuln-ms17-010.html
- https://nmap.org/nsedoc/scripts/ssl-poodle.html
- https://nmap.org/nsedoc/scripts/ssl-ccs-injection.html

Results retain only allowlisted script IDs, ports, fixed states and CVE identifiers. Raw script output is discarded; transient XML is removed. Missing or inconclusive results are explicitly not a clean vulnerability assessment. Stop scan appears beside active/queued jobs and in history. It cancels the selected job via its marker; the worker terminates its own process group, escalates if necessary and records cancellation. It does not kill unrelated Nmap processes.

## UI cleanup
Sidebar icons and chevrons have fixed columns; labels wrap with consistent indentation. Expanded width stays consistent so normal words do not split mid-word. Collapsed and mobile modes remain supported. Standard page headers have one title; explanatory descriptions are behind About this view. Operational warnings and scan scope remain visible.

## Implementation and deployment
Modified tools files belong under `/opt/daemon/phoenix-tools/`; tools_api.py also belongs in `/opt/daemon/phoenix/api/`. Existing policy, sanitized catalog adapter, diagnostics and evidence dependencies remain in their established locations and are not widened. Syntax-check Python and the embedded JavaScript; back up current files; install modified files, then restart only phoenix-api. Workers load the new core for each execution. Apply header-cleanup.patch to command.js using `git apply --unidiff-zero` in a matching checkout, append the two reviewed CSS fragments to command.css and bump frontend asset cache versions. No firewall rules or routes change.

Root-only rollback checkpoints were retained for environment selection, NSE/Stop, sidebar and header changes. Restore the corresponding files, reload Phoenix API where Python changed, and update asset versions to roll back. Preserve pending jobs/results and runtime policy. No virtual-machine disk or production credential belongs in this package.

## Verification and limits
The full local tools regression suite passed 35 unique tests. This exported changed-core subset contains 24 tests; unchanged diagnostics/evidence tests stay in the existing project implementation. Live browser checks covered desktop/mobile popup operation, polling persistence, cross-environment rejection, access/mutation guards, NSE evidence rendering and simulated per-job Stop. Real bounded web-port and NSE jobs completed against Phoenix controller only. No other machine was scanned. Running-process cancellation was tested with mocked process control, not a deliberately interrupted live scan.

Installed Nmap script files passed package-integrity verification before use. No new scanning software was downloaded. Screenshots show genuine deployed UI: environment-picker-redacted.png replaces internal address text before capture; sidebar-wrapped.png contains only navigation. Both were visually reviewed. Runtime addresses, private keys, passwords, tokens, raw scan XML and credential-bearing notes are excluded.

## Legacy Greenbone scanner findings
The stopped Range scanner was temporarily started for read-only review, then gracefully stopped. It had no containers and no Nmap binary. The completed October 12 review covered 19 images and recorded 293 Critical / 1,632 High package matches across images; these are historical, potentially duplicated matches, not a fresh exploitability assessment. The large feed-file antivirus check ended with TimeoutExpired. Earlier retained provenance evidence matches the flagged pnscan binary to Debian's signed package; that does not clear the image vulnerabilities or incomplete feed coverage. The Greenbone hold remains. The new Phoenix Nmap workflow is distinct from enabling Greenbone.

Remaining scanner work: current official-image remediation/reassessment and complete bounded feed-file review; dedicated Range and Sandbox scan origins with segregation acceptance; reviewed recurring baselines. No automatic broad scanning was scheduled.

## Execution receipts and dialog dismissal — 2026-10-17
New Nmap executions preserve the exact fixed argv and shell-quoted display command, with a separate launched flag. Commands appear in history and evidence. Historical commands are not reconstructed. Diagnostic configuration arguments remain withheld. Clicking outside the machine picker dismisses its draft without submitting a scan; inside clicks preserve it. The Cancel button now correctly describes dismissal.

Validation: 35 local regression tests passed, including command retention during cancellation. Authenticated deployed browser checks passed for inside/outside clicks, historical labels and fixture command rendering; no scans were launched for this UI check. No production service restart.

Remediation evidence: the active daily Enterprise update timer runs at 02:45 host time plus up to five minutes jitter. The 2026-10-17 06:51 UTC cycle reported healthy MON, LOG, CA, CTRL and Forge results, with eight selected package updates and no reboot required/performed. It checks current verified recovery copies and MON service health before sequential rollout. This does not establish coverage of all applications or close scanner-image findings. Cerberus and RelayX remain excluded. The controller-only NSE receipt returned NOT VULNERABLE for POODLE and CCS injection; SMB returned no result. Historical Greenbone image package findings and incomplete feed review remain unresolved and the scanner remains disabled. Detection is not automatic CVE remediation; validate, patch or replace the affected component, and re-test before closure.
