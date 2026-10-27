# Forge-02 enrollment implementation

System context: [forge-02](../../../docs/infrastructure/forge-02.md) · [pki](../../../docs/infrastructure/pki.md) · [log](../../../docs/infrastructure/log.md) · [Automation explanation](../../../docs/reference/automation.md) · [Engineering decisions](../../../docs/decisions/README.md)

These are the deployed standard-library scripts and narrow integration patches. See [the enrollment runbook](../../../docs/runbooks/forge-02-enterprise-enrollment.md) for acceptance results, limits, dependencies and schedules.

| File | Target and purpose |
|---|---|
| renew-proxmox-cert.py | Forge-02 `/usr/local/sbin/daemon-proxmox-cert-renew`; validated mTLS renewal and application rollback |
| host-observation.py | Forge-02 `/usr/local/sbin/daemon-host-observation`; forced read-only inventory/package/coverage export |
| host-config-export.py | Forge-02 `/usr/local/sbin/daemon-host-config-export`; encrypt configuration before sending it |
| host-config-backup.py | Controller `/usr/local/sbin/daemon-forge02-config-backup`; verify encrypted archive and retain five |
| *.patch | Exact dependency changes to existing deployed Phoenix and coverage collectors |

Use dedicated source-restricted SSH identities and pinned host keys. Do not replace placeholders with secrets in Git. The backup recipient private key belongs only in protected recovery storage. The scripts depend on the deployment paths and installed packages documented in the runbook; they are not a one-command generic installer.
