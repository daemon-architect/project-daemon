#!/usr/bin/python3
import os,sys,io,runpy,pathlib
if os.environ.get('SSH_ORIGINAL_COMMAND')!='autonomy-probe':
    sys.exit(126)
sys.stdin=io.StringIO(pathlib.Path('/etc/daemon/autonomy-probe.json').read_text())
runpy.run_path('/usr/local/lib/daemon/automation_probe.py',run_name='__main__')
