# Project DAEMON

Maintained by Anansi. A fresh engineering project for infrastructure, security monitoring, automation, and operator experience.

## Layout
- `docs/architecture/`: current architecture and engineering decisions.
- `docs/runbooks/`: deployment, operation, recovery and rollback procedures.
- `automation/`: reviewed scripts with explicit prerequisites and failure handling.
- `config/examples/`: sanitized configuration templates using placeholders.
- `tests/`: checks for implemented functionality.
- `evidence/`: small, sanitized verification receipts.

## Working rules
Use a topic branch and a pull request for changes. Review the exact staged diff before committing. Do not execute production actions through GitHub Actions. Do not enable unattended pushes.

Never commit credentials, private keys, personal data, packet captures, media, raw appliance backups or unreviewed exports. This private repository is not a secret store. Ignore rules are supplemental and do not replace review.

No historical implementation has been imported. Capabilities are documented as verified only when backed by dated evidence.
