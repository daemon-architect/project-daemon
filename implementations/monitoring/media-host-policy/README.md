# Media-host policy and activation evidence

This is the non-unit portion of the retained media integrity review. It supplies eleven non-secret policy files shared by the three media roles, a read-only verifier and a process-mapping acceptance tool. It does not approve historical file changes, reset an integrity baseline or install an entire application.

[Policy manifest](MANIFEST.json) · [Verifier](verify.py) · [Safety tests](test_verify.py) · [Mapping check](check_qemu_mappings.py) · [Mapping tests](test_qemu_mappings.py) · [Native evidence](verification.json) · [Source hashes](SOURCE-MANIFEST.json) · [Existing service/role wiring](../media-unit-wiring/README.md)

## Observed inputs

The media roles run Rocky Linux 10.2 / kernel `6.12.0-211.69.1.el10_2.x86_64`. The native prerequisite query on Plex resolved Python 3.12.15, audit-rules 4.0.3, kmod 31, systemd 257, clamav-freshclam 1.4.6 and libselinux-utils 3.10 to installed RPM owners. Exact releases and command paths are recorded in the receipt. This is an observed platform, not a claim of latest packages or a throughput minimum. Restore the application accounts, mounts, CA and worker prerequisites from the linked role wiring first.

| Files | Purpose | Native result |
|---|---|---|
| `policy/etc/audit/rules.d/65-daemon-privilege-module.rules` | Privilege transitions and module-change audit events | Compiled policy current; kernel audit enabled |
| Eight `policy/etc/modprobe.d/*-blacklist.conf` files | Disable automatic loading of the listed optional modules | Eight effective blacklists; none of those modules loaded |
| `policy/etc/tmpfiles.d/daemon-rpcbind-state.conf` | Protected local RPC state directory without enabling an RPC service | Exact file bytes verified |
| `policy/etc/freshclam.conf` | Official ClamAV mirror and twelve signature checks per day | Active mirror/check directives verified; vendor comments stay local; update health remains a separate existing check |

A blacklist is an automatic-loading policy. It does not prevent explicit loading by root. The first preliminary collector incorrectly looked for install-to-false directives; the accepted verifier checks the actual blacklist semantics. SELinux is enforcing on all three hosts. These checks do not certify absence of malware.

## Validate an existing or staged host

From the complete reviewed checkout:

```sh
python3 -B -m unittest discover -s implementations/monitoring/media-host-policy -p 'test_*.py'
sudo python3 implementations/monitoring/media-host-policy/verify.py --native-checks
```

Expected: ten exact files plus one active-directive-equivalent configuration, with declared modes, eight automatic-loading blacklists, zero listed modules loaded, current compiled audit policy, enabled kernel audit and SELinux enforcing. Exit two means review is required. The verifier reads files and native status only. It starts no service, loads no module and changes no baseline. Source/file/parent symlinks, unsafe permissions, byte changes and native command failures stop acceptance.

For a private staged filesystem, use `--root /root/daemon-policy-build/root` without `--native-checks`; the latter is allowed only against the actual root. The native acceptance created owned empty prefixes on all three real hosts, reconstructed 33 file instances, checked thirty native byte matches and three active-configuration equivalents and removed every prefix. The host prerequisites already existed. That is scoped file reconstruction, not a fresh-OS or application restore.

## Fresh placement and activation order

Use an isolated prepared Rocky host first. Supply accepted packages through the existing signed update procedure; package fetching and a full base-image installer are outside this component. Stop if an account, path, kernel audit policy or application dependency is unknown. Do not overwrite an unexplained live file.

```sh
cd implementations/monitoring/media-host-policy
sudo install -D -o root -g root -m 0600 policy/etc/audit/rules.d/65-daemon-privilege-module.rules /etc/audit/rules.d/65-daemon-privilege-module.rules
sudo install -D -o root -g root -m 0600 policy/etc/freshclam.conf /etc/freshclam.conf
sudo install -D -o root -g root -m 0644 policy/etc/tmpfiles.d/daemon-rpcbind-state.conf /etc/tmpfiles.d/daemon-rpcbind-state.conf
for policy_module in l2tp_eth l2tp_ip l2tp_ip6 l2tp_netlink l2tp_ppp sctp sctp_diag tipc_diag; do
  sudo install -D -o root -g root -m 0644 "policy/etc/modprobe.d/${policy_module}-blacklist.conf" "/etc/modprobe.d/${policy_module}-blacklist.conf"
done
sudo python3 verify.py
```

These are explicit placement commands for an accepted target. The native proof used equivalent owned-prefix placement, not live replacement. Applying compiled audit rules, creating RPC state and activating signature services must follow the target's accepted audit/account/ClamAV procedure. In particular, do not change an immutable kernel audit policy or unload a module to manufacture a pass. Retain protected copies and original metadata before a live change. Restore only the selected prior files/modes if rollback is needed, validate the effective policy and keep the original integrity reports.

## Verify the old operations-guest activation task

Run on the hypervisor with the operations guest's local identifier supplied from the protected inventory:

```sh
sudo python3 implementations/monitoring/media-host-policy/check_qemu_mappings.py --vm-id '<OPERATIONS_VM_ID>'
```

The CLI confirms that the PID file and live QEMU command identify the selected guest, bounds the mapping read and checks process identity again. It does not print command-line contents or mapped file paths. A deleted distribution-code or other file-backed mapping needs review; an anonymous `/dev/zero`, shared-memory or memfd mapping does not by itself mean an old software library is active. The native operations process had zero replaced code/other file mappings and one anonymous device mapping. That satisfies the old replaced-code objective at the dated check; it does not prove every future update is active or establish full reboot/recovery readiness.

## Integrity and recovery limits

Five selected current logging/media-web certificate chains passed with more than seven days of validity and protected key metadata. Private-key contents were never read. The first web-path/root-only ownership assumptions were corrected using actual nginx/system trust paths and the service-owned downloader key; no certificate, trust or key permission was changed.

Completed package history explains nginx's intentional removal from the downloader. Existing kernel-retirement, CA-retirement and publisher-layout evidence remains linked through the prior integrity work. Older shared-library versions and removed UI chunks still need their historical artifact/authorization evidence. Current source matching, package history, generated state and protected metadata are not equivalent to approval of every old change. All three original findings, reports and baselines remain. Full historical attribution and isolated whole-environment restore remain unfinished.
