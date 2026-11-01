# Wi-Fi website exceptions

[Firewall handbook](../../../docs/infrastructure/cerberus.md) · [Earlier naming work](../../../assessments/arrakis-encryption-migration/WEBSITE-EXCEPTIONS.md)

Approved websites can use the ISP path when a shared VPN exit interferes with access. The existing Wi-Fi-only IPv4 TCP/UDP 443 rule selects the bounded external destination table before the normal Proton rule. Management/WireGuard access, other networks, NAT and the media fail-closed path are outside this exception.

On 1 November, approved websites and their observed login hosts were added. Current answers were verified in the live table and a later automatic refresh passed without a DNS or firewall restart. No user login, account change or authentication bypass was performed. Actual website identities and client traffic remain local. [Actual acceptance](verification-20261101.json).

## Source and prerequisites

[Actual worker template](refresh.template.py) contains the complete resolver/cache/table-update logic. [Provenance](SOURCE-PROVENANCE.json) identifies the exact deployed source and the hostname-only normalization. The one-minute native action must already invoke `/usr/local/sbin/daemon-website-exceptions-refresh`; the native external alias and scoped rule are specified in [the policy reference](policy-reference.json). This is an existing-policy component, not a complete fresh firewall installation. The earlier native naming procedure remains historical evidence.

The worker needs the existing OPNsense Python 3 runtime, `dns.resolver`, `pfctl` and root ownership. Keep the script root-owned and not writable by others. Every destination must resolve to globally routable IPv4; private addresses are excluded. The cache is capped at 256 addresses and expires entries after one hour. Existing approved destinations are retained. The firewall matches destination IPs, so another HTTPS hostname on the same shared CDN address can follow the same Wi-Fi route. This is not domain-level TLS inspection.

## Add an approved site

Prepare a root-only JSON hostname list outside Git, using [the example](hosts.example.json). Include the actual login hostname when applicable; a website home page and login portal can use different hosts. Supply the exact hostname, not a URL, wildcard, IP or credential. Preserve all existing approved entries.

```sh
sha256 -q /usr/local/sbin/daemon-website-exceptions-refresh
python3 configure_hosts.py \
  --hosts-file /root/protected-provision/approved-website-hosts.json \
  --expected-current-sha256 '<REVIEWED_CURRENT_WORKER_SHA256>'
```

The helper checkpoints only the worker/cache/table files locally, checks source drift and the existing exact Wi-Fi rule, appends validated hosts atomically, then refreshes the existing table. It does not create a gateway, change XML policy, reload the firewall or restart DNS. A failure restores its exact own worker and prior table/cache; unknown concurrent source changes stop rollback.

For reconstruction on an already configured firewall, fill every hostname placeholder in the worker template, review the exact source and install it at the root-owned native path. Retain the existing action and one-minute cron job. Never deploy unfilled placeholders or replace the firewall configuration with this policy excerpt. A fresh native firewall policy build and independent client authentication are separate acceptance work.

## Verification and rollback

Check the existing rule appears before the Proton rule and has only Wi-Fi source, IPv4 HTTPS and gateway `1_ISP`. Confirm all current approved A answers are present in `pfctl -t WIFI_WEBSITE_EXCEPTIONS -T show`, the root-only status at `/var/db/daemon-wifi-website-exceptions/status.json` is fresh with zero DNS errors, and its observation advances during the next native minute. Wi-Fi currently has no configured IPv6 service; this component does not create an IPv6 bypass.

Existing established sessions can retain their earlier route. Close and reopen the affected site to create a new connection. Do not flush unrelated firewall states, disable the VPN, accept a new host key or change the site account to solve a routing exception.

To roll back, checkpoint current approved inputs, wait for the existing refresh lock, verify the exact deployed worker digest, and restore the matching worker/cache/address files with prior ownership and modes. Replace only this external table from its checkpointed address file, then verify the original rule and the next scheduled refresh. No whole-configuration restore or broad state flush is needed.

The portable hostname helper has four source-input tests; its exact CLI entry point has not yet been executed on production. The live bounded change and later native refresh are verified separately in the dated receipt.

## Destination privacy

Website choices are protected local input. Publish the shared mechanism and explicit placeholders, never actual approved websites, domains, identifying branch/PR text or screenshots. See [publication rules and historical-source limits](PRIVACY.md).
