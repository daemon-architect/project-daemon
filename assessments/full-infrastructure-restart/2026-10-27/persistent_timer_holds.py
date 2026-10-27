"""Run-specific persistent timer holds; never stop a service or change enable policy."""
import json, pathlib, subprocess
ALLOWED = frozenset(['daemon-archive-lifecycle.timer', 'daemon-arrakis-config-backup.timer', 'daemon-critical-backup-replica.timer', 'daemon-enterprise-update-cycle.timer', 'daemon-event-journal-archive.timer', 'daemon-forge01-config-backup.timer', 'daemon-forge02-config-backup.timer', 'daemon-hypervisor-updates.timer', 'daemon-internet-update-control.timer', 'daemon-media-backup-replica.timer', 'daemon-media-backup.timer', 'daemon-plex-backup.timer', 'daemon-quorum01-config-backup.timer', 'daemon-threadfin-update.timer', 'pve-daily-update.timer'])
SUFFIX = "91-reboot-recovery-hold-20261027.conf"
MARKER_ROOT = pathlib.Path("/var/lib/daemon/environment-restart-20261027/schedule-holds")

def synchronize(value, *, unit_root=pathlib.Path("/etc/systemd/system"), marker_root=MARKER_ROOT, run=subprocess.run, require_root=True):
    resume, held = value["units"], value["held"]
    if not isinstance(resume, list) or not isinstance(held, list):
        raise ValueError("Expected schedule lists")
    if len(resume) != len(set(resume)) or len(held) != len(set(held)) or set(resume) & set(held):
        raise ValueError("Duplicate or conflicting schedule plan")
    if not set(resume + held) <= ALLOWED:
        raise ValueError("Unexpected checkpoint schedule")
    if require_root:
        import os
        if os.geteuid() != 0:
            raise PermissionError("Root required")
    paths = {}
    for unit in resume + held:
        marker = marker_root / unit
        path = unit_root / (unit + ".d") / SUFFIX
        body = "[Unit]\nConditionPathExists=!" + str(marker) + "\n"
        for existing in [path, marker]:
            if existing.is_symlink():
                raise ValueError("Refusing symlink hold path")
            if existing.exists() and (not existing.is_file() or (require_root and existing.stat().st_uid != 0)):
                raise ValueError("Unexpected hold ownership or type")
        if path.exists() and path.read_text() != body:
            raise ValueError("Foreign override at owned path")
        if marker.exists() and marker.read_text() != "reboot-recovery-20261027\n":
            raise ValueError("Foreign hold marker")
        paths[unit] = path, marker, body
    def command(*args):
        return run(["systemctl", *args], capture_output=True, text=True, timeout=30, check=True)
    changed = False
    for unit in held:
        path, marker, body = paths[unit]
        marker.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        marker.write_text("reboot-recovery-20261027\n");marker.chmod(0o600)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
            path.write_text(body);path.chmod(0o644);changed = True
    for unit in resume:
        path, marker, body = paths[unit]
        if path.exists():path.unlink();changed = True
        if marker.exists():marker.unlink()
    if changed:command("daemon-reload")
    held_out = []
    for unit in held:
        command("stop", unit)
        state = command("show", unit, "-p", "ActiveState", "--value").stdout.strip()
        if state not in ["inactive", "failed"]:
            raise RuntimeError("Timer hold not effective")
        held_out.append({"unit": unit, "state": state, "persistent_boot_hold": True})
    restored = []
    for unit in resume:
        result = command("show", unit, "-p", "ActiveState", "-p", "UnitFileState")
        fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        if fields.get("UnitFileState") != "enabled":
            restored.append({"unit": unit, "state": "policy_hold_disabled"});continue
        if fields.get("ActiveState") != "active":command("start", unit)
        state = command("show", unit, "-p", "ActiveState", "--value").stdout.strip()
        restored.append({"unit": unit, "state": "active" if state == "active" else "not_active"})
    return {"units": restored, "held_verified": held_out, "services_stopped": False, "enable_policy_changed": False}

if __name__ == "__main__":
    import sys
    print(json.dumps(synchronize(json.load(sys.stdin))))
