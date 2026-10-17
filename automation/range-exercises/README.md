# Project DAEMON — OWASP Range Exercises

## Delivered pilot

Phoenix's Operations navigation links to `/range-exercises/`. The administrator pilot runs ten isolated teaching fixtures on the existing Range application VM. The original three are summarized here; the remaining seven are detailed below:

| Exercise | OWASP 2025 | Demonstration | Teaching fix | Acceptance |
|---|---|---|---|---|
| Whose record is this? | A01 Broken Access Control | Alice can read Bob's synthetic record | Enforce ownership while preserving Alice's access | Normal access succeeds; cross-owner access returns 403 |
| Search without trusting input | A05 Injection | Search input changes a SQL expression and reveals an internal fixture | Parameter binding | Normal search still works; injected input cannot expose the internal fixture |
| An action without a trail | A09 Security Logging and Alerting Failures | Synthetic failed logins leave only ground-truth receipts | Structured failure audit and scoped correlation | Three fresh failures produce lab Wazuh individual alerts and explicit relay-correlation alert |

This is a native DAEMON teaching implementation informed by OWASP categories. It is not an OWASP-certified course or a repackaged Juice Shop challenge. Existing Juice Shop, FreeBSD jails and OpenBSD training configurations were not changed by this pilot.

## Learner walkthrough

1. Open Phoenix, expand Operations and choose Range exercises.
2. Select a briefing and choose New session. The exercise begins vulnerable.
3. Submit normal input first. For access control, request record 1. For search, enter `Training`.
4. Investigate the weakness. Progressive hints supply an example when requested.
5. Choose Verify behavior to execute labeled synthetic positive/negative tests. This is distinct from your own submitted test.
6. Inspect the evidence timeline, then choose Apply teaching fix. This applies a predefined correction; editing application source is not yet part of the UI.
7. Verify again. The normal control and security condition must pass together where applicable.
8. For logging, use Refresh evidence to retrieve lab Wazuh receipts after its asynchronous analysis. Individual alerts use rule 100420. Rule 100422 represents explicit three-failure/60-second session correlation performed by the bounded relay, then detected by Wazuh.
9. Reset session to restore only this session's vulnerable configuration. Previous evidence remains in the timeline. Stop session rejects further test requests.

Sessions expire after two hours. This expiry limits exercise requests; it does not shut down the VM. Currently only Phoenix's authenticated administrator can operate the pilot. Delegated learner accounts and per-user instances remain pending.

## Architecture and trust boundaries

The Phoenix web process validates the action and writes a small request. An event-driven systemd worker accepts only fixed exercise actions and a fixed Range target. Existing pinned administrative transport reaches the hypervisor guest agent; the exercise code executes as an unprivileged service account. No browser-supplied command, VMID, path or network target is accepted.

The target HTTP service binds to loopback. The pilot executes the same fixture functions through the bounded guest-agent control path. It is not yet a network-facing Kali/browser penetration-testing target. Its SQL database is disposable and in memory. The existing Range application service is unchanged.

Synthetic authentication events are relayed through the hypervisor to lab Wazuh, with the actual Range target and relay provenance retained. They are not attributed as native endpoint-agent telemetry. Enterprise Wazuh and Security Onion were not changed. No additional firewall access was opened.

## Detection acceptance and limitations

The live three-event test delivered rule 100420 but did not consistently trigger native frequency rule 100421. The exact same events passed Wazuh's rule tester; a six-event live burst did trigger 100421. This mismatch remains unresolved and is not represented as passing three-event native correlation.

To provide a deterministic exercise contract, the relay separately correlates three fresh failures in one run within 60 seconds. It excludes events before reset, deduplicates delivery and does not mix sessions. Wazuh rule 100422 consumes that explicitly labeled result. A fresh live three-event run verified rules 100420 and 100422. This tests relay correlation and Wazuh ingestion/rule execution, not native frequency semantics.

## Evidence and recovery

Target state resides in `/var/lib/daemon-owasp`; application code is `/opt/daemon/owasp/academy.py`. Phoenix requests, results and session receipts reside in `/var/lib/phoenix-exercises`. Results/session copies retain seven days on Phoenix. Exercise audit logs rotate at 4 MiB with three archived generations. UUID-named target receipts expire after seven days during exercise operations; Phoenix runs hourly maintenance and retains seven days of result/session copies. Unrelated files and symlinks are excluded.

Reset is application-session reset, not a VM snapshot rollback. No VM disk, personal media or unrelated service is changed. The existing Range baseline mechanisms remain separate. Do not describe this pilot as a complete infrastructure rebuild or isolated multi-user service.

Read-only operating checks:

```sh
# Phoenix controller
systemctl status phoenix-exercises.path phoenix-exercises.timer
systemctl show phoenix-exercises.service -p ActiveState -p Result
# Range application target
systemctl status daemon-owasp
# Lab Wazuh
systemctl status wazuh-manager wazuh-indexer wazuh-dashboard
```

A one-shot worker being inactive between requests is expected. The path unit activates on new jobs; an hourly timer provides retention cleanup. Missing guest-agent access produces a visible failed receipt rather than forcing a restart.

Before removing the pilot, stop accepting new requests, let any active worker complete, preserve its receipts and disable only its path/timer and target service. Deployment backups retain the previous Phoenix API/navigation and lab Wazuh configuration. Exact rollback should use those recorded checkpoints, not a generic VM restore.

## Ten-category fixture curriculum

The deployed catalog now covers all ten OWASP Top 10:2025 categories with synthetic, local teaching examples. In addition to the original ownership, SQL and logging exercises:

| Category | Teaching behavior | Corrected acceptance |
|---|---|---|
| A02 | Debug route exposes synthetic configuration | Health remains available; debug route denied |
| A03 | Altered package bytes accepted by simulation | Independently pinned digest rejects altered bytes |
| A04 | Private export reveals a synthetic PIN | Public export works; private disclosure denied |
| A06 | Order exceeds two available items | Valid purchase works; inventory cannot become negative |
| A07 | Revoked synthetic session accepted | Active session works; revoked session denied |
| A08 | Modified message consumed as trusted | Original HMAC passes; altered message rejected |
| A10 | Dependency failure leaves partial ledger update | Normal transfer works; failed dependency leaves balance unchanged |

No submitted artifact is installed or executed; no supplied URL is fetched. The integrity fixture uses a deliberately public teaching key, never a production secret. The A04 export fixture teaches disclosure prevention; it does not claim TLS deployment or cryptographic coverage of all sensitive data. These are representative exercises, not exhaustive category coverage.

The worker queries external Wazuh only for the logging exercise. Other scenarios retain fixture evidence and explicitly do not claim a matching external detection. This avoids unnecessary guest-agent round trips and false coverage claims.

## Remaining integration gates

The overall Range project is not complete. Remaining work includes bounded network-facing access from Kali and actual segmentation acceptance; pinned Juice Shop material without changing its baseline; BSD application workflows; delegated learner authorization; power-on preflight; source-edit/retest exercises; and native Wazuh frequency behavior investigation. Ten fixture categories alone do not complete these requirements.

References: [OWASP Top 10:2025](https://top10.owasp.org/2025/), [OWASP testing guide](https://owasp.org/projects/web-security-testing-guide), [Juice Shop companion guide](https://pwning.owasp-juice.shop/companion-guide/latest/), [Wazuh rule syntax](https://documentation.wazuh.com/current/user-manual/ruleset/ruleset-xml-syntax/rules.html).

## Repository scope and offline checks

This directory contains the fixture engine, API module, retention logic, synthetic Wazuh relay and fourteen regression tests. The privileged transport worker, deployment scripts, credentials, target addresses and operational queues are deliberately excluded. This is inspectable implementation evidence, not a complete production installer.

Run from the repository root:

```sh
python3 -m unittest discover -s automation/range-exercises -p 'test_*.py'
```

Acceptance receipts are under [Range evidence](../../evidence/range-exercises/live-verification.json). They record past tests, not continuous guarantees.
