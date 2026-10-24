# Verified exercises and protected VPN operations

> **Historical checkpoint, archived 24 October 2026.** Earlier status statements below are retained as history, not current health or pending work. See the [archive index](README.md) for current replacements.

## What the operator can do

Phoenix now provides ten synthetic OWASP Top 10:2025 exercises with session-scoped testing, a predefined teaching fix, positive/negative verification, reset and stop controls. Each category has a legitimate control and an abuse case where applicable. The logging exercise separately checks lab Wazuh evidence.

[Inspect the implementation and runbook](../../automation/range-exercises/README.md) · [Live lifecycle acceptance](../../evidence/range-exercises/live-verification.json) · [Browser acceptance](../../evidence/range-exercises/ui-verification.json)

## Engineering decisions

- Synthetic data and in-memory SQL keep this pilot bounded. No submitted package is installed or executed.
- The browser accepts fixed actions. A separate worker reaches a fixed Range target through existing authenticated transport; arbitrary commands and targets are rejected.
- Event-driven processing avoids constant polling. Requests are bounded, session copies expire, and audit logs rotate.
- Fixture verification and external detection are separate claims. Native three-event Wazuh frequency behavior was inconsistent, so the separately identified relay rule has its own acceptance evidence.
- All ten lifecycles passed through Phoenix. Fourteen offline regression methods accompany the source.

## Proton UI and location evidence

Phoenix has a protected profile-upload page and a primary-hop location label. The collector matches the runtime peer to known profile metadata and clears unmatched/conflicting labels. The pure [location matcher and tests](../../automation/proton-location/README.md) are included. The [staging UI receipt](../../evidence/proton/staging-ui-verification.json) records authentication, request rejection and desktop/mobile checks.

The upload-only state above was the earlier staging checkpoint. Later live switching and guarded recovery passed their separately recorded acceptance: [current activation implementation](../../automation/proton-activation/README.md) and [recovery tests](../../automation/proton-activation/RECOVERY-VALIDATION.md). No VPN profile or address is exported. [Full Range guide](../showcase/range.md) covers the broader training estate.

## Remaining work

The full Range project still needs actual Kali network-path isolation acceptance, pinned Juice Shop integration, BSD workflows, delegated learner authorization, power preflight and source-edit exercises. The ten representative fixtures are not exhaustive OWASP coverage or a complete course.

Operate now separates intentionally isolated services and unmanaged downloads from real failures. Latest inspection still found a blocked Radarr import and delivery-verification exceptions. Capture-loss remediation is not declared complete solely because a recent incident list omitted it.
