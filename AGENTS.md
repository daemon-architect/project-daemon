# Standing operator requirements

## Outbound sanitization — mandatory

Before any material leaves the lab network, remove or replace all real WAN and VPN IP addresses, passwords, API keys, access/refresh tokens, authorization headers, session cookies, private keys, recovery material and other secrets. Use explicit placeholders rather than partial disclosure.

This applies to public AND private GitHub repositories, commits, attachments, reports, downloadable exports, archives, logs, configuration examples, screenshots and tool output intended for external consumption. Review filenames, metadata and archive contents as well as text and image pixels. Never print secrets into chat or tool output.

Review the final outbound artifact. Ignore patterns and automated regex scans are supplemental, not proof of sanitization. If safe sanitization cannot be established, hold the affected material inside the network and explain the blocker without exposing it. Do not claim old exports were audited unless actually reviewed.

This is a persistent user requirement, not a one-task preference. Preserve it across project changes and session handoffs. Propagate it into instructions for any new project workspace before exporting material from that workspace.

## Git upkeep — standing requirement

After significant Project DAEMON work, update the established project Git repository as part of completing the task, without waiting for a separate reminder. Use judgment: capabilities, architecture or policy changes, meaningful fixes, automation, deployment/recovery procedures, operational lessons, and substantive UI changes warrant updates. Avoid noise from transient status, routine checks, caches, and generated bulk data.

Include relevant sanitized implementation, documentation, verification evidence, and screenshots when they materially explain the capability. Distinguish deployed and verified outcomes from planned or unverified work. Follow the repository's established publication workflow; review the exact outgoing diff and artifacts, commit coherently, and publish to the authorized project repository. A local commit alone is not a completed remote update. Never rewrite history or force-push merely to fulfill this requirement.

Outbound sanitization above remains mandatory for every publication, including private repositories and screenshots. Do not blindly stage the operations workspace or publish raw configurations, credentials, WAN/VPN addresses, or unreviewed historical artifacts. If publication or sanitization is blocked, preserve safe local work, record the exact pending Git update, and state the blocker; do not claim Git is current.

Before closing significant work, check Git coverage and report the published commit or pull request, or explicitly identify publication as pending. Carry this requirement through session handoffs and new project workspaces. This requirement authorizes routine safe Git upkeep; it does not authorize unrelated destructive changes or publication to a new public destination.
