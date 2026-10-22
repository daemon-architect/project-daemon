# Post-patch evidence and obsolete-kernel retirement

Implementation for the 2026-10-21 enterprise remediation follow-up. Review the accompanying verification receipt for completed outcomes. No Range/Sandbox changes or appliance firmware updates are included.

## What changed

The passive scanner still showed pre-patch package versions. A new assessment verified that the core infrastructure and Git package fixes were installed. The remaining DAEMON-OPS ca-certificates update was installed through the authorized guest agent after an apt simulation confirmed a single-package upgrade with no removals. The package changed from `20250419` to `20250419+deb13u1`. SSH stayed active; no reboot was performed. Local trust-anchor content hashes were not compared, so the receipt does not claim that verification.

The three media hosts were already running kernel `6.12.0-211.66.1.el10_2.x86_64`. Each also retained three older versions. After checking current independent recovery gates, RPM transactions and boot entries, two obsolete versions (`211.62.1` and `211.64.1`) were removed. The current/default kernel and `211.65.1` fallback remain. Argus's current/default kernel was newer than its matched retained version; its sole fallback was preserved.

## Kernel cleanup implementation

`retire_obsolete_media_kernels.py` is an explicitly version-scoped, one-time maintenance procedure, not a general unattended removal policy. Run as root only on the reviewed Rocky Linux media hosts. It checks running/default versions, current and fallback kernel/initramfs files and grubby entries, then rejects an unexpected package set or transaction. It simulates the exact cache-only DNF removal with dependency autoremove disabled. It records the RPM/boot state and transaction privately, verifies that exactly eight intended packages were removed, and checks unchanged application service state and PIDs afterward. It requests no reboot or application restart.

The retained fallback's files and boot entry were verified; it was not boot-tested during this work. Before reusing the script on another system or version, review its recovery copy, full package transaction, driver dependencies and boot configuration. Do not broaden the version selectors to remove whatever is merely reported as vulnerable.

## Honest vulnerability context in Phoenix

`kernel_applicability.py` classifies only recognized RPM kernel-image/module packages using the installed version and observed running kernel. It distinguishes matches on the running version, other installed kernel versions and unresolved formats. It excludes userspace kernel tools from this classification. It does not delete findings, change severity, or claim exploitability. Retained kernels remain boot-selectable, and their findings stay visible.

Install the helper as `/usr/local/libexec/daemon_kernel_applicability.py` (root-owned, mode 0644), then apply `assessment.patch` to the existing `/usr/local/sbin/daemon-enterprise-vulnerability-monitor` only after confirming its source hash and inactive service state. Preserve the original monitor under a root-only checkpoint first. The deployed helper filename has the `daemon_` prefix; the test module in this directory imports the unprefixed source copy.

Run `python3 test_kernel_applicability.py` from this directory. The tests cover active/retained versions, epoch and architecture variants, userspace tools, unresolved formats and version-prefix collisions. Then start the existing `daemon-enterprise-vulnerability-monitor.service`. It uses installed package metadata, not exploit traffic, and remains under the established CPU/memory limits and daily schedule. Its database freshness and artifact gates remain unchanged.

Phoenix already renders the assessment's interpretation in each system's **Evidence & gaps → Scheduled vulnerability assessment**. The new explanation uses that existing path; it does not require another UI release or alter authorization.

## Package update and rollback

`patch_certificate_store.py` demonstrates the reviewed single-package apt update on the target guest. It rejects removals or an unexpected simulated package list, retains the installer log locally, suppresses unrelated automatic service restarts, verifies the installed version and checks SSH availability.

For the assessment change, restore the checkpointed monitor, validate its syntax and rerun the passive assessment; remove the new helper only after restoring all consumers. For kernel recovery, use the retained current/default or fallback boot entry. Restoring removed versions requires approved signed distribution packages or the verified pre-change VM recovery copy; do not reinstall arbitrary vulnerable packages to make package counts match. Keep the transaction evidence. No current kernel or service was stopped in this procedure.

## Recurrence prevention and verified outcome

The active reviewed-package updater explicitly overrode DNF with unlimited kernel retention despite each host's configured limit of three. `bound_kernel_retention.py` verifies that three-kernel policy and running-kernel protection, preserves the updater, then removes only the unlimited override. It does not execute a package transaction. Future reviewed updates now follow the existing DNF policy. All three hosts currently retain two kernels after the one-time cleanup; the future configured maximum remains three.

The post-remediation assessment completed across all eleven targets. Each media host dropped from 392 to 80 package/advisory matches; the 80 remaining matches were on the retained fallback, with zero matching its running kernel. Argus retained 64 matches on its fallback, with zero matching its running kernel; no Argus kernel was removed. All seven assessed Debian-based systems had zero matches with a published fixed version in this scan, but still had advisory matches without available fixes requiring further exposure review.

Each media host's boot free space increased from about 0.29 to 0.50 GiB. Current/default kernels, fallback boot files/entries and application service PIDs were unchanged. The authenticated Phoenix evidence overlay displayed the 80 retained-kernel matches, zero running-kernel matches and the warning that retained kernels remain boot-selectable; no JavaScript errors occurred.
