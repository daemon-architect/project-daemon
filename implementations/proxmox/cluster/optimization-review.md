# Proxmox optimization source review

Reviewed community-scripts/ProxmoxVE commit `12769eb7c3361014b5a418e63f4ffefe39bec785` on 2026-10-25. Sources downloaded for inspection only; no remote shell pipeline executed. Review covered `tools/pve/post-pve-install.sh`, `scaling-governor.sh`, and `kernel-clean.sh`.

Source: https://github.com/community-scripts/ProxmoxVE/tree/12769eb7c3361014b5a418e63f4ffefe39bec785/tools/pve

| Candidate | Actual host evidence | Decision |
|---|---|---|
| Post-install repositories and reminder | Both hosts already use signed Trixie no-subscription packages; subscription-only sources disabled | Repository refresh verified; narrower reversible reminder customization deployed |
| CPU scaling governor | Both hosts use `performance` with `intel_cpufreq` | No redundant governor change or extra cron job |
| Kernel cleanup | Forge-01 still runs the previous kernel while a newer kernel is installed | Preserve boot/recovery choices until controlled activation is accepted; no indiscriminate autoremove |
| Host trim | Existing `fstrim.timer` enabled on both | Preserve existing schedule; enabled does not prove every physical device supports discard |
| Microcode | Both have the signed Debian Intel microcode package installed; fresh upgrade simulation is empty | No third-party firmware downloader needed; activation remains subject to boot state |

The post-install helper can offer HA/Corosync changes, repository rewrites, package updates and reboot. Those branches are inappropriate to run wholesale against this active cluster. The inspected scripts also source a remote telemetry helper; this was not executed. No claim is made that all scripts in that repository were audited.

Forge-01 root usage was 78 percent with about 21 GiB available; Forge-02 was 6 percent with about 112 GiB available. This is a dated observation, not evidence of a throughput bottleneck. No performance improvement is claimed without a measured workload comparison.

## Targeted security remediation

Failed Wazuh configuration checks identified missing audit collection and permissive cron paths on Forge-02. The remediation set root-only ownership/modes for cron configuration, validated SSH authentication limits/liveness settings on both hosts, and installed signed `auditd`/`audispd-plugins` packages after a no-removal simulation. Forge-02 now collects audit.log through its existing Wazuh agent. Five focused privilege/module audit rules reuse the existing Enterprise implementation.

A harmless `kmod --version` execution produced a local audit event with zero lost events and backlog. Wazuh received it under rule **120561**. No module was loaded or unloaded. Only Forge-02's Wazuh agent was restarted to apply its log collector configuration; guests, hypervisors and cluster services were not restarted.

Current connectivity is separate from benchmark compliance. The latest pre-remediation CIS assessments were 54 percent and 43 percent. No increased score is claimed until a fresh assessment completes. Generic Debian checks must be assessed against Proxmox dependencies: RPC supports the deployed NFS mounts, root key authentication supports cluster workflows, and installing a second firewall manager can conflict with native Proxmox controls. Findings must be remediated or explicitly justified, not silently excluded to inflate scores.

A subsequent Forge-02 vendor assessment completed at 2026-10-25T05:49:45Z: score 50 percent, 97 passed, 94 failed, 16 invalid. This is a measured improvement from 43 percent, not full compliance. Forge-01 still reports its earlier 54-percent assessment.
