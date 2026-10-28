"""Read the current authoritative SLS behind a small single-node overlay.

The source is returned unchanged. Vendor files and licensing checks are neither
copied into the overlay nor modified. This reader executes no state or command.
"""
import pathlib,re,io
SOURCE_ROOTS=(pathlib.Path('/opt/so/saltstack/local/salt'),pathlib.Path('/opt/so/saltstack/default/salt'))
__virtualname__='daemon_vendor_source'
def __virtual__():return __virtualname__
def render(data,saltenv='base',sls='',**kwargs):
    if saltenv!='base' or not isinstance(sls,str) or not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*',sls):raise ValueError('Unreviewed native state namespace')
    relative=pathlib.Path(*sls.split('.'))
    for root in SOURCE_ROOTS:
        for suffix in [relative.with_suffix('.sls'),relative/'init.sls']:
            path=root/suffix
            if not path.is_file():continue
            if not path.resolve().is_relative_to(root.resolve()):raise ValueError('Native source escapes its approved root')
            if path.stat().st_size>1024*1024:raise ValueError('Native source size needs review')
            source=path.read_text();first=source.splitlines()[0] if source else ''
            if first.startswith('#!') and first.strip()!='#!jinja|yaml':raise ValueError('Native source changed renderer language; review compatibility')
            return io.StringIO(source)
    raise ValueError('Authoritative native state source is missing')
