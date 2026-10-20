from pathlib import Path
import subprocess
p=Path('/etc/systemd/system/daemon-proton-egress-supervisor.timer')
s=p.read_text()
assert 'OnUnitActiveSec=15' in s
b=Path('/var/lib/daemon/critical-path-timer-backup')
b.mkdir(exist_ok=True,mode=0o700)
assert not (b/'timer.before').exists()
(b/'timer.before').write_text(s)
p.write_text(s.replace('every 15 seconds','every 10 seconds').replace('OnUnitActiveSec=15','OnUnitActiveSec=10'))
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','restart','daemon-proton-egress-supervisor.timer'],check=True)
