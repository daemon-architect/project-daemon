"""Root ownership for native administrative files after YAML rendering.

No command execution, I/O, networking, mode/requisite changes or license changes.
The configured pipeline is required on both the master and admitted grid nodes.
"""
import copy,posixpath
__virtualname__='daemon_system_ownership'
FUNCTIONS={'recurse','managed','directory'}
def __virtual__():return __virtualname__
def _target(name):
    if not isinstance(name,str):return False
    path=posixpath.normpath(name)
    return path=='/usr/sbin' or path.startswith('/usr/sbin/')
def render(data,saltenv='base',sls='',**kwargs):
    if not isinstance(data,dict):return data
    result=copy.deepcopy(data)
    for ident,state in result.items():
        if not isinstance(state,dict):continue
        for key,arguments in list(state.items()):
            if not isinstance(key,str):continue
            if key.startswith('file.') and key[5:] in FUNCTIONS:pass
            elif key=='file' and isinstance(arguments,list) and any(a in FUNCTIONS for a in arguments if isinstance(a,str)):pass
            else:continue
            if not isinstance(arguments,list):continue
            name=ident;names=None
            for item in arguments:
                if isinstance(item,dict):
                    if 'name' in item:name=item['name']
                    if 'names' in item:names=item['names']
            if names is not None:
                if not isinstance(names,list):
                    if _target(name) or _target(names):raise ValueError('Unreviewed administrative names syntax')
                    continue
                named=[n for x in names for n in (list(x) if isinstance(x,dict) else [x])]
                if not any(_target(n) for n in named):continue
                if not all(isinstance(x,str) and _target(x) for x in names):raise ValueError('Separate mixed targets or named overrides before applying')
            elif not _target(name):continue
            clean=[]
            for item in arguments:
                if isinstance(item,dict):
                    item={k:v for k,v in item.items() if k not in ('user','group')}
                    if not item:continue
                clean.append(item)
            state[key]=clean+[{'user':'root'},{'group':'root'}]
    return result
