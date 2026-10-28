"""Private, crash-resistant state for the existing media-index watcher."""
import json,os,pathlib,stat,tempfile
MAX_BYTES=32*1024*1024

def _read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o022:
            raise PermissionError('Untrusted watcher-state ownership or permissions')
        if st.st_size>MAX_BYTES:raise ValueError('Watcher-state size limit')
        raw=stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Watcher-state size limit')
    value=json.loads(raw)
    if not isinstance(value,dict) or not isinstance(value.get('libraries'),dict):raise ValueError('Invalid watcher-state structure')
    if not all(isinstance(r,dict) and isinstance(r.get('observed',{}),dict) and (r.get('applied') is None or isinstance(r['applied'],dict)) for r in value['libraries'].values()):raise ValueError('Invalid library-state structure')
    return value

def _directory_sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def _replace_bytes(path,body):
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            os.fchmod(stream.fileno(),0o600);stream.write(body);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path);_directory_sync(path.parent)
    finally:
        try:os.unlink(name)
        except FileNotFoundError:pass

def load_previous(path):
    """Do not let a corrupt status file recursively break the error handler."""
    path=pathlib.Path(path)
    try:return _read(path),None
    except FileNotFoundError:reason='missing'
    except (ValueError,UnicodeError):
        reason='invalid_state'
        # Only the already owner-validated regular file is copied; contents stay private.
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as stream:
            st=os.fstat(stream.fileno())
            if st.st_uid!=os.geteuid() or not stat.S_ISREG(st.st_mode) or st.st_mode&0o022:raise PermissionError('Untrusted invalid-state file')
            if st.st_size<=MAX_BYTES:_replace_bytes(path.with_name('invalid-state.json'),stream.read(MAX_BYTES+1))
    try:return _read(path.with_name('last-good.json')),reason+'_last_good'
    except FileNotFoundError:pass
    except (ValueError,UnicodeError):pass
    return {'libraries':{}},reason+'_rebuild'

def save_state(path,value):
    path=pathlib.Path(path);body=json.dumps(value,separators=(',',':')).encode()
    if len(body)>MAX_BYTES:raise ValueError('Watcher-state size limit')
    _replace_bytes(path,body)
    if value.get('state')=='healthy':
        # A hard link retains one known-good snapshot without writing the manifest twice.
        fd,name=tempfile.mkstemp(prefix='.last-good.',dir=path.parent);os.close(fd);os.unlink(name)
        try:
            os.link(path,name,follow_symlinks=False);os.replace(name,path.with_name('last-good.json'));_directory_sync(path.parent)
        finally:
            try:os.unlink(name)
            except FileNotFoundError:pass
