# RelayX native health scheduler

[RelayX handbook](../../docs/infrastructure/relayx.md) · [Connections](../../docs/infrastructure/connections.md) · [Automation explanation](../../docs/reference/automation.md#relayx-native-health-and-hardening) · [Switching decisions](../../docs/decisions/README.md#switching-and-link-aggregation)

The actual inline `on-event` body of RouterOS scheduler `daemon-relayx-health` was read through existing authorized management access on 26 October 2026. It is preserved in [scheduler-on-event.rsc](scheduler-on-event.rsc); [collection.json](collection.json) pins the exact source digest and records the enabled five-minute scheduler and observed run count. No configuration, port, timer or firmware changed, and the scheduler was not manually executed.

## What each part does

| Part of the native body | Reads or writes | Meaning / reason |
|---|---|---|
| `cpu-load`, global previous-state array and pressure counter | Reads native resource state; initializes in-memory globals | Keeps an observation baseline without writing flash every five minutes; baseline is lost after reboot |
| Explicit `foreach port` list | Native Ethernet monitor and stats for nine named ports | Bounds work and avoids accidental monitoring scope changes; the list must evolve with physical topology |
| Previous `status/rate` comparison | Stores next in-memory link state; emits info on recovery, warning otherwise | Reports transitions after a baseline exists; no first-run transition claim |
| `rx-fcs-error`, `rx-overflow`, `tx-drop-packet` | Compares parsed numeric counter with previous value | Logs only increases; unsupported/non-numeric values are skipped, not invented as zero |
| CPU/memory/flash pressure condition | CPU >80%, free memory <8 MiB, or flash <1.5 MiB | Increments consecutive-pressure count; warns exactly when the count reaches two, avoiding a warning every sample |
| Summary log and state replacement | Emits `DAEMON-RELAYX-HEALTH` and replaces previous in-memory array | Supplies a recurring producer heartbeat with link/rate/resource context |

## Current scope discrepancy

The recovered list is ether1, ether2, ether3, ether36, ether46 and SFP+1 through SFP+4. It covers only one of Caladan's four accepted members and none of Forge-02's two active members. ether35, ether39, ether40, ether41 and ether42 are absent. This is a verified source-coverage gap; a separate Phoenix LACP observation does not repair this scheduler's port list.

The code does not inspect RouterOS bond aggregator/collecting/distributing state or every interface; Ethernet carrier/speed and error counters are its actual scope. Prior dated deployment descriptions must not be read as full current physical coverage. Review this discrepancy as a separate switch change with management, VLAN/LACP, logging and downstream freshness acceptance.

## Operations and reconstruction

Read the current native entry without executing it:

```text
/system scheduler print detail where name="daemon-relayx-health"
```

Do not `/import` the body as if it installed the scheduler: this is the inline execution body, not a complete installer. An import would run the block once, write its global baseline and emit logs. Rebuilding requires the reviewed current port set, appropriate RouterOS execution policy, enabled native five-minute scheduler, verified logging destination/identity and a retained prior scheduler checkpoint. The full current scheduler policy/owner and logging transport configuration are not part of this extraction.

Validate native parsing on the matching RouterOS baseline before deployment; this collection ran no parser or execution test. Source digest equality establishes extraction fidelity, not operational health. A recurring run count does not prove CEF/TLS delivery or indexing. Correlate the producer's timestamp/identity with LOG and Security Onion through the [delivery procedure](../../docs/infrastructure/security.md#detection-path-proof).

Rollback of a future scheduler update means restore only its checkpointed event body/settings and confirm source-to-index delivery; do not restore an old full switch export over newer topology. It is not necessary to reboot RelayX to change this routine. Hardware/firmware updates remain manual maintenance.
