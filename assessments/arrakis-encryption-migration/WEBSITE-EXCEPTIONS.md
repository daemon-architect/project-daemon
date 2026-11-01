# Wi-Fi Website Exceptions — 2026-10-18

Renamed Cerberus's site-specific operator labels to Wi-Fi Website Exceptions, with alias WIFI_WEBSITE_EXCEPTIONS. Updated the rule destination reference, alias description, cron description/action, configd action file, refresh helper and bounded DNS cache path together. The approved domain list remains unchanged; this did not create a generic HTTPS bypass or change the Wi-Fi source scope, TCP/443 destination port or ISP gateway.

The configuration reverse-normalization check showed only the expected six reference/label changes. Cached destinations were preserved. Configd/filter/cron reload, refresh action and firewall syntax validation passed. A subsequent read-only check found zero old active configuration references and confirmed the replacement helper/action paths. Historical checkpoints retain their original names. No new browser acceptance request was performed in this phase.

See rename_wifi_exceptions.php for the one-shot implementation, website-exceptions-verification.json for deployment evidence and website-exceptions-postcheck.json for dependency validation. Do not rerun the one-shot script on the already-renamed configuration.

## Website exception update — 1 November 2026

[Current worker, scoped policy reference, guarded hostname command, rollback and dated acceptance](../../implementations/networking/website-exceptions/README.md) capture the Wi-Fi-only HTTPS ISP exception. Approved websites and their login destinations share the same destination table; actual identities remain protected local inputs. No firewall configuration, WireGuard management, NAT or media VPN policy changed. The existing minute refresh naturally repopulates the bounded destination table. This is routing acceptance, not an account-login test.
