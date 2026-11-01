#!/usr/bin/python3
"""Refuse drift between the embedded inventory schema and fixed remote reader."""
import ast,hashlib,pathlib
B=pathlib.Path(__file__).resolve().parent

def assignment(path,name):
 tree=ast.parse(path.read_text());return ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(getattr(x,'id',None)==name for x in n.targets)))
def main():
 api=B.parent.parent/'payload/opt/daemon/phoenix/api/infrastructure_inventory.py';reader=B/'reader.py'
 assert assignment(api,'PROXMOX_READ_SCRIPT')==assignment(reader,'SCRIPT'),'Remote reader and controller contract drifted'
 inside=ast.parse(assignment(api,'PROXMOX_READ_SCRIPT'));embedded=ast.literal_eval(next(n.value for n in inside.body if isinstance(n,ast.Assign) and any(getattr(x,'id',None)=='RESTORE_PROJECTION_SOURCE' for x in n.targets)))
 assert embedded==(api.parent/'restore_projection.py').read_text(),'Canonical recovery projection drifted'
 compile(reader.read_bytes(),str(reader),'exec');print(hashlib.sha256(reader.read_bytes()).hexdigest())
if __name__=='__main__':main()
