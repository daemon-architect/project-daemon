# Standing operator requirements

## Outbound sanitization — mandatory

Before any material leaves the lab network, remove or replace all real WAN and VPN IP addresses, passwords, API keys, access/refresh tokens, authorization headers, session cookies, private keys, recovery material and other secrets. Use explicit placeholders rather than partial disclosure.

This applies to public AND private GitHub repositories, commits, attachments, reports, downloadable exports, archives, logs, configuration examples, screenshots and tool output intended for external consumption. Review filenames, metadata and archive contents as well as text and image pixels. Never print secrets into chat or tool output.

Review the final outbound artifact. Ignore patterns and automated regex scans are supplemental, not proof of sanitization. If safe sanitization cannot be established, hold the affected material inside the network and explain the blocker without exposing it. Do not claim old exports were audited unless actually reviewed.

This is a persistent user requirement, not a one-task preference. Preserve it across project changes and session handoffs. Propagate it into instructions for any new project workspace before exporting material from that workspace.
