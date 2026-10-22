# Per-host core activation evidence

Phoenix Updates now shows current evidence for each member of the existing Enterprise core rollout: monitoring, logging, issuing CA, controller and hypervisor. Each row includes collection time, running kernel and distribution reboot-marker result. This runs on the existing 15-minute observer schedule, independently of historical installation receipts.

## Evidence contract

A positive reboot marker calls for coordinated activation. An absent marker is **not** a full negative reboot assessment: it does not prove all installed kernels or libraries are active. The collector deliberately returns `required: null` and `available: false` when the marker is absent. The UI explicitly states this limitation. An unreachable member remains unavailable rather than healthy. The overall readiness state concerns backup gates and scheduling, not proof of complete activation.

## Implementation

- `core_reboot_evidence.py`: reads the literal TARGETS assignment from the installed rollout using Python AST. It never imports or executes rollout code. Uses the existing pinned SSH transport; does not maintain a second address inventory.
- `core-coordinator.patch`: integrates member evidence into existing authenticated Updates result tables and monitoring notifications. Positive markers and connection failures create attention entries. Existing permits, backup gates, schedules and reboot policy are unchanged.
- `test_core_reboot_evidence.py`: tests target validation, refusal of executable expressions, duplicate rejection, unavailable evidence and positive markers.
- `verification.json`: deployment and browser acceptance, without credentials, address inventories or unrelated content.

## Deployment and rollback

On the controller, compare the current `/usr/local/sbin/daemon-internet-update-control` with the patch before applying. Confirm the service is inactive; preserve a root-readable original under `/var/lib/daemon/security-hardening/`. Install the helper as `/usr/local/libexec/daemon_core_reboot_evidence.py`, root-owned mode 0644. Apply the narrow patch while preserving coordinator permissions. Validate both Python files before replacement. The actual deployment used a SHA-256 guard, a unique checkpoint and atomic file replacement.

Run `systemctl start daemon-internet-update-control.service` to refresh observation. This is the existing observer, not the package rollout. Check `/opt/daemon/state/phoenix/internet-updates-current.json` locally: the core owner must have five `reboot_members` and five `Current activation:` receipts. Open Phoenix `#updates` and confirm each row. Never publish the raw state file.

Stop if source differs unexpectedly, target validation fails, or the observer cannot complete within its five-minute service budget. Each member has a 20-second remote timeout. Roll back by restoring the recorded coordinator checkpoint atomically, removing only this helper, then rerunning the observer. Do not restore an unrelated historical coordinator.

Run tests with `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s . -p test_core_reboot_evidence.py`.

## Verified outcome and limits

Five members responded; all lacked the reboot marker. Their running kernels and observation timestamps appeared in the authenticated deployed view. No package installation, reboot or application restart was performed. Browser verification ignored certificate validation and therefore does not certify trust-chain health. No UI bundle changed; Phoenix remains R60. Full service/library activation checks remain separate follow-up work; this change does not claim a complete vulnerability or security-configuration assessment.

## Activation extension

The recurring probe now examines readable `/proc` mappings and executable symlinks for deleted system code, and compares the conventional `/vmlinuz` link with the running kernel when that link exists. Only counts and kernel identity are returned; no process command lines, environments or file contents are collected. Disappearing processes are skipped; permission failures are counted. This is a point-in-time heuristic, not a malware scan or comprehensive library-version assessment. Kernel threads without executable links are not counted. Arbitrary application paths, replaced-but-not-deleted code, and firmware boot selection are outside scope.

All five core hosts returned zero affected processes and zero permission failures. Four conventional kernel links matched; the hypervisor has no such link and remains explicitly unverified by this check. The helper update was hash-guarded and backed up independently; roll it back by restoring that helper checkpoint rather than reverting the coordinator. Six unit tests cover collection contracts and explicit unknown/error handling. No reboot, application restart or package installation was needed.
