"""Keep update observations running while installation schedules are held."""
from pathlib import Path

INSTALLATION_TIMERS = (
    'daemon-enterprise-update-cycle.timer',
    'daemon-hypervisor-updates.timer',
    'daemon-threadfin-update.timer',
)

def installation_holds(directory):
    base = Path(directory)
    # lexists semantics: a broken symlink must never release a safety hold.
    return [name for name in INSTALLATION_TIMERS
            if (base / name).exists() or (base / name).is_symlink()]

def installation_policy(config, directory):
    holds = installation_holds(directory)
    held = bool(config.get('maintenance_hold', True)) or bool(holds)
    reason = ('Persistent installation holds remain; readiness checks continue'
              if holds else 'Maintenance hold; current recovery acceptance needs verification')
    return {'held': held, 'installation_holds': holds, 'reason': reason}
