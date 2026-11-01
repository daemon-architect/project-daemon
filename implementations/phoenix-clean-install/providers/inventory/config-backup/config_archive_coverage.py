"""Explicit reconstruction-input coverage; archives are inspected, never extracted."""
import hashlib,json,os,pathlib,tempfile
MANIFEST='.daemon-host-config-coverage.json'
BASE=['etc/pve','etc/network/interfaces','etc/hosts','etc/hostname','etc/ssh','etc/daemon','etc/modprobe.d','etc/apt/sources.list.d']
ADDITIONAL=['etc/network/interfaces.d','usr/local/lib/daemon','usr/local/libexec']
FIXED_READERS=['usr/local/libexec/daemon-phoenix-inventory-reader']
SCHEMA='daemon.hypervisor-config-coverage.v3'
LEGACY_SCHEMA='daemon.hypervisor-config-coverage.v2'
def safe_name(name):
    return isinstance(name,str) and bool(name) and not name.startswith('/') and '..' not in pathlib.PurePosixPath(name).parts

def plan(root=pathlib.Path('/')):
    root=pathlib.Path(root);interfaces=(root/'etc/network/interfaces').read_text()
    for line in interfaces.splitlines():
        text=line.split('#',1)[0].strip()
        if text.startswith(('source ','source-directory ')) and text not in ('source /etc/network/interfaces.d/*','source-directory /etc/network/interfaces.d'):
            raise ValueError('Unreviewed network include directive')
    paths=list(BASE)
    for name in ADDITIONAL:
        p=root/name
        if not p.is_dir() or p.is_symlink():raise ValueError('Required coverage directory unavailable')
        paths.append(name)
    for directory in ('etc/systemd/system','usr/local/sbin'):
        for p in sorted((root/directory).glob('daemon-*')):
            if p.is_symlink():raise ValueError('Review linked automation input before archiving')
            if p.is_file() or (directory=='etc/systemd/system' and p.is_dir()):paths.append(str(p.relative_to(root)))
    readers={}
    for name in FIXED_READERS:
        p=root/name
        if not p.is_file() or p.is_symlink() or p.stat().st_size>1024*1024 or p.stat().st_mode&0o022:raise ValueError('Required fixed inventory reader is unavailable or writable')
        readers[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    if not all(safe_name(n) for n in paths):raise ValueError('Unsafe archive input')
    return paths,{'schema':SCHEMA,'selected_paths':paths,'network_include_directory':'etc/network/interfaces.d','shared_module_directory':'usr/local/lib/daemon','executor_directory':'usr/local/libexec','fixed_readers':readers,'unit_dropin_directories':[n for n in paths if n.startswith('etc/systemd/system/') and (root/n).is_dir()]}

def validate(archive):
    members=archive.getmembers();names={m.name.rstrip('/'):m for m in members}
    if not all(safe_name(m.name) for m in members):raise ValueError('Unsafe archive member path')
    if len(names)!=len(members):raise ValueError('Duplicate archive member')
    meta=names.get(MANIFEST)
    if not meta or not meta.isfile() or meta.size>32768:raise ValueError('Coverage manifest missing or too large')
    stream=archive.extractfile(meta)
    if stream is None:raise ValueError('Coverage manifest unreadable')
    with stream:coverage=json.loads(stream.read(32769))
    if not isinstance(coverage,dict) or coverage.get('schema') not in [SCHEMA,LEGACY_SCHEMA]:raise ValueError('Unrecognized coverage schema')
    selected=coverage.get('selected_paths')
    if not isinstance(selected,list) or not all(safe_name(n) for n in selected) or len(selected)!=len(set(selected)):raise ValueError('Invalid selected input list')
    current=coverage['schema']==SCHEMA
    directories=ADDITIONAL if current else ADDITIONAL[:2]
    if not set(BASE+directories)<=set(selected):raise ValueError('Required reconstruction inputs undeclared')
    if not all(n in names for n in selected):raise ValueError('Declared input missing from archive')
    if any(not names[n].isdir() for n in directories):raise ValueError('Coverage directory is not archived as a directory')
    if any(n not in names or not names[n].isfile() for n in ['etc/network/interfaces','etc/pve/storage.cfg','usr/local/lib/daemon/config_archive_coverage.py']):raise ValueError('Essential reconstruction file missing')
    dropins=coverage.get('unit_dropin_directories')
    if not isinstance(dropins,list) or not all(n in selected and n.startswith('etc/systemd/system/') and n.endswith(('.service.d','.timer.d','.target.d','.socket.d','.path.d')) and names[n].isdir() for n in dropins):raise ValueError('Invalid unit drop-in coverage')
    if current:
        readers=coverage.get('fixed_readers')
        if not isinstance(readers,dict) or set(readers)!=set(FIXED_READERS):raise ValueError('Fixed reader declaration is missing')
        for name,digest in readers.items():
            member=names.get(name)
            if not member or not member.isfile() or member.size>1024*1024 or member.uid!=0 or member.mode&0o022:raise ValueError('Fixed reader member is missing or unsafe')
            stream=archive.extractfile(member)
            if stream is None:raise ValueError('Fixed reader is unreadable')
            with stream:actual=hashlib.sha256(stream.read(1024*1024+1)).hexdigest()
            if actual!=digest:raise ValueError('Fixed reader digest differs from its manifest')
    # Presence/integrity checks describe this archive, not a live restore or a consistent disk snapshot.
    return {'coverage_schema':coverage['schema'],'current_input_coverage_verified':current,'fixed_readers_verified':current,'fixed_reader_count':len(FIXED_READERS) if current else 0,'network_includes_verified':True,'shared_modules_verified':True,'unit_dropin_directories_verified':len(dropins),'archive_member_count':len(members),'system_restore_tested':False}

def write_receipt(path,value):
    path=pathlib.Path(path);fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            os.fchmod(stream.fileno(),0o644);json.dump(value,stream);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(name,path);fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if os.path.exists(name):os.unlink(name)
