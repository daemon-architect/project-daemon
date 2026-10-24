# Recovered traffic-simulator implementation

[Full Range guide](../../docs/showcase/range.md) · [Evidence map](../../docs/showcase/evidence-map.md)

Recovered directly from the deployed CTRL source on 24 October 2026, not reconstructed from a narrative. [Receipt](verification.json) records original source paths/hashes and observed service/timer metadata. Addresses in the published source are explicit placeholders. The published monitor hash differs from its deployed hash because of that sanitization; the API source is unchanged.

## What the operator can do

The API accepts only `start`, `pause` and `configure`. Seven profiles are implemented: `balanced`, `browsing`, `inventory`, `health`, `mixed`, `files`, `database`. Intensities are `gentle`, `normal`, `busy`; accepted durations are 0, 15, 30, 60 or 120 minutes. Zero means no duration deadline. Optional business hours are weekdays, 09:00–17:00 America/New_York.

The controller constructs GHOSTS HTTP browsing/API/health activity. Mixed/files/database profiles also require a separate protocol generator for SMB2 and/or PostgreSQL negotiation. These are protocol activity claims, not authenticated business transactions or full application workloads.

```mermaid
flowchart LR
  UI[Phoenix traffic controls] --> API[Fixed-action API]
  API --> Q[Locked request file]
  Timer[Controller timer] --> Worker[Traffic controller]
  Q --> Worker
  Worker --> Forge[Forge identity check and guest exec]
  Forge --> Guest[Range Linux target]
  Guest --> HTTP[GHOSTS HTTP activity]
  Guest --> Protocol[Separate protocol generator]
  Guest --> Evidence[Bounded process and event observations]
  Evidence --> Result[Current result and action audit]
  Result --> UI
```

## Source and execution boundary

- [traffic.py](traffic.py): validates fields, uses an exclusive file lock, rejects an existing queued request and atomically writes a request. The web API does not control systemd.
- [traffic_monitor.py](traffic_monitor.py): checks the Forge guest identity, reaches a fixed guest through QGA, enforces desired service policy, collects process/log evidence and writes result/audit files.

**The monitor is an actuator. Do not run it to perform read-only discovery.** Even without `--action`, collection may stop/start or enable/disable guest services and update policy files. It is not a passive health probe.

The current source fixes target VM642 to `RANGE-LNX001` and checks that it is not a template. Publication does not authorize changing that target. Protected Forge SSH, QGA permissions, state ownership and guest systemd confinement are prerequisites.

## Schedule, evidence and failure behavior

The API comment expects timer consumption normally within 20 seconds; inspect the actual timer fields in the receipt rather than treating that comment as a latency measurement. Controller policy expiry is evaluated on a run, not by a separate hard-real-time deadline service.

The worker retains only bounded tails of logs (256 KiB GHOSTS, 128 KiB protocol). It exposes truncation, recent results, process identity and recovery attempts. Automatic recovery is limited to three attempts per hour per activity service; explicit start clears attempts. A failed collection marks the result unavailable, retains prior data with an attempted timestamp and records a failed control result when applicable. Old values must not be interpreted as fresh success.

Service destination policy is checked before work. The source explicitly limits that claim to simulator-service confinement: whole-VM and upstream VLAN containment are not established by this probe. The caller's HTTP authentication/authorization lives outside these two modules and must be documented separately.

## Recovery and reconstruction status

The two source modules are recovered and syntax checked. No monitor, traffic request, guest power change or active simulation was executed for collection. This is **source recovery**, not a new end-to-end acceptance result.

Still required for a standalone installation: pinned GHOSTS version/install inputs, the deployed guest protocol generator, guest services/slice and confinement files, state directory ownership, controller unit files, UI dispatch wiring and a new isolated acceptance receipt. The unit metadata in the receipt is not a substitute for complete unit files. Published address placeholders require deliberate site configuration before use.

Use queue-based configuration through the authenticated product. The standalone `--action configure` path relies on a request variable loaded by queue consumption and is not established as a supported direct CLI invocation. Do not invent a deployment command or run this snapshot against production.

No production rollback is required because collection changed no runtime files. Preserve existing deployed code/configuration before any future installation; roll back that installation as a separate controlled operation.
