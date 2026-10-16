# Range jail foundations

The FreeBSD Range guest has three isolated jail roots: range_web, range_app, range_db. They are foundations, not deployed application services.

The official FreeBSD 15.1 amd64 base was staged outside Git. Its HTTPS manifest checksum was checked on the controller and the receiving guest. Antivirus inspection initially exceeded its time limit; the failed receipt was retained. The extended bounded scan completed with zero detections. No detached signature was verified.

Root-owned installation uses an immutable `range_exercises/jails/base@clean-base` ZFS snapshot and three clones with 6 GiB quotas. Each jail started, returned `security.jail.jailed=1`, stopped, and received a `staged-base` snapshot. IPv4, IPv6, raw sockets and mounts are disabled; jail autostart remains off.

Inspect from the guest root console: `jls`, `zfs list -t snapshot`, `sysrc jail_enable`. Each definition is in `/etc/jail.conf.d/<name>.conf`. The installer and its log are retained under `/root/daemon-range-staging/`.

Do not reset a dataset while its jail is running. Stop the named jail first; verify the dataset and snapshot identity and preserve any work that is needed before an explicitly authorized rollback. Application packages, service networking, and exercise acceptance tests are still pending.
