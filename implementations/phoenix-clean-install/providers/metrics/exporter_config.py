"""Protected local exporter profile; no data or service operations on import."""
import ipaddress
import json
from pathlib import Path
import stat

def validate(value):
    if not isinstance(value,dict) or set(value)!={'schema','bind_address','port','state_dir','max_json_bytes'} or value['schema']!='daemon.control-metrics.v1':raise ValueError('Invalid exporter profile')
    addr=value['bind_address']
    if not isinstance(addr,str):raise ValueError('Explicit IPv4 bind required')
    try:ip=ipaddress.IPv4Address(addr)
    except ValueError:raise ValueError('Invalid IPv4 bind') from None
    if not (ip.is_loopback or ip.is_private or ip.is_unspecified) or ip.is_multicast:raise ValueError('Public/multicast metrics binding refused')
    if type(value['port']) is not int or value['port']!=9124:raise ValueError('Fixed metrics port9124 required')
    path=value['state_dir']
    if not isinstance(path,str) or not path.startswith('/') or '..' in Path(path).parts or any(c in path for c in ['\n','\r','\x00','<','>']):raise ValueError('Explicit local state directory required')
    if type(value['max_json_bytes']) is not int or not 65536<=value['max_json_bytes']<=8*1024*1024:raise ValueError('Invalid JSON byte bound')
    return value

def load(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or m.st_mode&0o077 or m.st_size>16384:raise ValueError('Exporter profile must be root-only regular file')
    return validate(json.loads(path.read_text()))
