# DAEMON cluster implementation

System context: [forge-01](../../../docs/infrastructure/forge-01.md) · [forge-02](../../../docs/infrastructure/forge-02.md) · [arrakis](../../../docs/infrastructure/arrakis.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

See the [ordered cluster runbook](../../../docs/runbooks/forge-cluster-quorum.md) for deployed topology, prerequisites, exact join commands, acceptance and recovery limits.

These are actual site-specific scripts executed from the operations workspace. They depend on its established `integrate`/`tls_logging` access helpers, protected SSH identities and host mappings; supply equivalents for another environment. Read and adapt each script before execution. Scripts with creation assertions deliberately stop on unexpected existing state instead of silently overwriting it.

| File | Purpose |
|---|---|
| prepare-witness.py | Official-image digest verification, encrypted quota-limited witness dataset and raw disk |
| witness-seed.py | Public-key-only bootstrap, management networking, restricted host firewall and Debian packages |
| create-witness.py | Native TrueNAS VM/device creation and initial boot; accepted VM later enabled for autostart |
| cluster-preparation.py | Protected host checkpoints and verified encrypted off-host configuration copies |
| cluster-fixed-access.py | Source-restricted public join key and pinned witness SSH checks; existing forced commands unchanged |
| phoenix-model.patch | Actual cluster/witness dependency-model changes and node-scope correction |

The witness image receipt is [included here](image-verification.json). The seeded appliance has no copied password hash or private host key. Its generated host identity was verified through the native guest agent before SSH. No secrets, generated seed, host-key files, raw configurations or encrypted backup artifacts are published.

[Subsequent host reconciliation](integration-followup.md) covers current repositories, node notes, hosts-file corrections, obsolete transient-job cleanup and the reversible login reminder customization.

[Optimization source review and security remediation](optimization-review.md) records reviewed GitHub candidates, measured existing settings, targeted changes and verified Wazuh detection delivery. The site remediation script references the shared Enterprise audit implementation; audit-privilege.py is included here for reproducibility.


## Current acceptance and historical source boundary

The initial witness bootstrap and model patch preserve their original 1 GiB allocation and pending enrollment wording. They are historical implementation evidence, not current runtime state. Current witness allocation is 3 GiB with monitoring services active and encrypted configuration backup verified. Guarded host updates are published separately. [Current guest acceptance source and receipts](../guest-acceptance/README.md) document serial console, terminal and local isolated restore verification, plus remaining scope limits. The complete witness follow-up deployment source is still pending publication; do not claim a clean rebuild from the initial scripts alone.
