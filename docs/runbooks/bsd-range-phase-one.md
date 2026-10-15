# BSD Range: first implemented exercises

Verified 2026-10-15. These are Range training systems, excluded from Enterprise Fleet.

## Implemented
- Source-restricted controller public-key administration; existing passwords preserved.
- OpenBSD native relayd TLS frontend to the existing native httpd service.
- PF rules scope the new TLS port to the Range and controller. Certificate/hostname verification passed from the controller; a separate disallowed source could not connect.
- Self-signed30-day training certificate; not Enterprise PKI and not globally trusted. No CA private key or server private key is stored in Git.
- FreeBSD boot remains UFS. A separate32GiB exercise disk holds the range_exercises ZFS pool, with24GiB jail and4GiB recovery dataset quotas.
- A new test file was snapshotted, deleted and successfully restored inside the disposable recovery dataset.

## OpenBSD deployment and rollback
The reviewed example is config/examples/openbsd-range-tls.sh.example. Replace placeholders with reviewed internal values. It expects no existing relayd.conf, validates relayd and PF before activation, and keeps a root-only copy of the previous PF configuration. Never run the example without reviewing the target and certificate purpose.
To withdraw this exercise, stop and disable relayd, restore the retained PF configuration, validate it with pfctl -nf, then load it with pfctl -f. Confirm SSH and the original HTTP service still work. Do not flush firewall states or alter Enterprise routing.

## FreeBSD recovery exercise
The dataset is range_exercises/recovery and the initial snapshot is baseline-20261015. Use zfs list -t snapshot and zpool status -x to inspect it. A rollback discards later dataset changes: inspect the exact dataset and snapshot first, and keep real files out of this disposable exercise. The test did not modify the boot filesystem.

## Not yet implemented
Separate web/application/database jails; internal transit firewall scenarios; multiple-backend health/failover; dedicated Range sensor; isolated logging integration; scenario controller; full exercise reset orchestration. FourGiB RAM is configured for FreeBSD and takes effect at its next boot. OpenBSD showed a delayed boot during assessment; the underlying cause is not proven resolved.
