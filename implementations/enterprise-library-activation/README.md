# Enterprise library updates and runtime activation

> Subsequent October 24 acceptance: [Forge services, nine guest processes, sudo audit delivery and restore inputs](../enterprise-runtime-acceptance/README.md). Earlier runtime counts below are historical; the operations guest remains pending.


A successful package installation can leave long-running processes using the replaced library. This component separates repository eligibility, installed package state, process activation, and recovery evidence.

## Accepted implementation — 24 October 2026

- The existing scheduled Debian rollout installed the Brotli security update on MON, LOG, issuing CA, CTRL and Forge, and the Unbound library update on Forge. These were **automatic outcomes**, not manual installations from this component.
- This session refreshed official package metadata and applied only `libbrotli1=1.1.0-2+deb13u1` on Git and the operations workstation. Exact simulated transactions, trusted Debian-Security origins, held-package checks, recent completed backup archives, service health, effective SSH configuration and unchanged boot identity were checked. No workstation reboot or broad upgrade was performed.
- Argus already had `expat 2.5.0-6.el9_8.7` and `httpd-tools 2.4.62-13.0.1.el9_8.9`. Native Security Onion status passed; its running containers were inspected. No generic DNF appliance patch was run.
- The full eleven-host passive assessment completed. Its complete result files no longer matched any of those four reported library/package names. Other package matches remain; this is not an environment-wide security clearance.
- CTRL signature updating was restarted once and verified to map the patched decoder. Initial immediate mapping inspection raced the loader; bounded readiness subsequently passed. Application and guest restarts were not added to automation.
- A new read-only probe runs inside the **existing fifteen-minute update observer**. It uses the passive assessor's actual eleven-target inventory, validates scope, and observes replaced Brotli/Unbound mappings without collecting arguments, environment variables, mapped filenames, network peers or guest/media names. Results and warnings flow through the existing Phoenix Updates and local Alertmanager paths.

Wazuh manager-collected inventories were subsequently accepted for both workstations after agent identity matching; manager, indexer and Filebeat services were active. This does not independently prove the corresponding search-index package document.

## What remains

Forge processes still retain replaced decoder mappings, including VM processes. CTRL has one remaining process in that state at the dated observation. Installation acceptance therefore does not establish complete runtime activation. Resolve through dependency-aware service/VM maintenance or migration; no unattended restart policy is introduced. The probe covers only the two named shared libraries, and agentless appliances remain outside this Linux process assessment.

A completed archive plus its backup log establishes recent backup evidence, not a newly performed VMA validation or isolated restore. The older direct Caladan recovery-store copy was initially mistaken for the newest Git backup; the configured nightly destination had five completed archives and current copies. No extra backup or retention deletion was needed.

## Source and evidence

- [Exact transaction worker](apply_library_fix.py), [read-only preflight](preflight.py), [guard tests](test_transaction.py).
- [Runtime probe](runtime_probe.py), [existing-observer extension](runtime_observer.py), [minimal hook](patch_observer.py), [installer](install_observer.py), [runtime tests](test_runtime.py) and [installation guards](test_install.py).
- [Command-level runbook](RUNBOOK.md), [sanitized receipt](verification.json), [actual desktop](runtime-attention-desktop.png) and [mobile panel](runtime-attention-mobile.png).
- Screenshot route: `/#updates`, Required attention panel, captured 24 October 2026. Counts are dated observations and change with process lifecycles. Both crops were visually reviewed; they contain only host labels, counts and operational warnings. No credentials, external addresses or personal content are shown.

## Vendor evidence

[Debian Brotli tracking](https://security-tracker.debian.org/tracker/CVE-2026-111497) identifies the fixed Debian release; [Unbound tracking](https://security-tracker.debian.org/tracker/CVE-2026-109125) identifies its Debian fix. Installed versions and official repository origins were also checked directly. [Security Onion updating](https://docs.securityonion.net/en/3/main/soup/) documents its supported update owner. Scanner matches, fixed-version availability, actual installation and runtime exposure are separate claims.
