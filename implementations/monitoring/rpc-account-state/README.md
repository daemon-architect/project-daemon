# Persistent state for a locked system account

The existing daily account check reported a missing home on all three media systems. Inspection traced it to the installed `rpcbind` package's locked, noninteractive `rpc` account. Neither RPC service nor socket was enabled. The account's `/var/lib/rpcbind` directory was absent, and no installed RPM file entry, tmpfiles rule or sysusers declaration supplied a directory policy.

[Exact deployment and rollback](RUNBOOK.md) · [Guarded provisioner](source/rpc_state.py) · [Eight safety tests](source/test_rpc_state.py) · [Boot rule](policy/daemon-rpcbind-state.conf) · [Dated acceptance](acceptance.json) · [File hashes](source-index.json) · [Integrity evidence in Phoenix](../integrity-validation/README.md)

## Decision and implementation

Create only the missing local directory, owned by `rpc:rpc`, mode `0700`, and give the native boot tmpfiles service one exact `d` rule to recreate it. This is an explicit local policy, **not a claimed vendor default or RPM-owned directory**. The rule has no cleanup age, recursive operation or service activation. The one-time provisioner is staged in a root-only checkpoint; it is not another resident agent or timer.

Before writing, the provisioner requires the exact existing account/group mapping, a locked noninteractive account, the expected home, installed package, disabled/inactive RPC units, safe root-owned parents, local filesystem, no exact fstab mount entry, and absent or already compliant target/rule. Unknown metadata, symlinks, changed rule content or changed service activation stop the operation. It never overwrites an unrelated rule. Native tmpfiles creates the directory; SELinux tools restore and verify its label. The original AIDE database hash, account metadata and RPC activation states must remain unchanged.

## What runs without Phoenix

The existing `systemd-tmpfiles-setup.service` applies the rule at boot. The unchanged daily integrity job checks account/group databases and SELinux. The existing five-minute observer forwards only bounded results into Phoenix; independent MON supervises that delivery. Removing the directory during uptime is detected by the daily check; this component does not introduce continuous automatic recreation during uptime. Configuration failure remains visible rather than weakening a check or accepting a new baseline.

## Verified result and limits

On 30 October 2026, native provisioning and repeated application passed on Plex, Media Ops and Media Download, running the previously verified Rocky Linux 10.2 / Python 3.12.15 runtime. `pwck -r` returned zero; native triage completed successfully and reported passed account, group and SELinux checks. Applicable nginx tests passed through the existing management probe. RPC stayed disabled and inactive, the account stayed locked/noninteractive, labels passed native validation, and AIDE database hashes were unchanged. The boot setup unit and daily timer were healthy. Actual post-change cold boot was not tested.

Authenticated deployed Phoenix R69.6 was checked at 1440 and 390 pixels: all three account checks passed, expanded details stayed open, and no JavaScript error or horizontal overflow was observed. The browser used a TLS exception, so this is not client certificate-trust acceptance. Independent MON represented 19 sources, with freshness/recovery alarms inactive and the existing integrity alert retained. The workflow observation reached about 26 hours; seven days and independent application/recovery acceptance remain incomplete.

Three AIDE findings remain under review. This directory repair does not authorize historical file changes, attest third-party software provenance or prove absence of malware. No application restart, package download/install, account/authentication edit, baseline acceptance or read-only sandbox change was performed.
