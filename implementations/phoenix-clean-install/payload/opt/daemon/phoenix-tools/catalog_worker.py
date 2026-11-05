"""Root-only read adapter; exports only names, private scan targets and scope."""
import json,os,grp
from pathlib import Path
from core import catalog,read,INVENTORY
from diagnostics import service_catalog
from wireless import extend_catalog
p=Path('/var/lib/phoenix-tools-catalog/current.json')
registered=read(Path('/opt/daemon/state/phoenix/services-catalog.json'),{})
data=catalog(inv=read(INVENTORY,{}),services=registered.get('services',[]))
data=extend_catalog(data,read(Path('/opt/daemon/phoenix-tools/policy.json'),{}))
data['services']=service_catalog(registered,data['networks'])
t=p.with_suffix('.tmp');t.write_text(json.dumps(data));os.chown(t,0,grp.getgrnam('phoenix-web').gr_gid);t.chmod(0o640);t.replace(p)
