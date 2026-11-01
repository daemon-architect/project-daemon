"""Persistent operator reminders, independent of infrastructure execution."""
import fcntl,json,os,uuid
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path('/opt/daemon/state/phoenix/reminders')
def stamp():return datetime.now(timezone.utc).isoformat()
def read():
    try:data=json.loads((ROOT/'items.json').read_text())
    except FileNotFoundError:data={'items':[],'updated_at':None}
    try:data['release']=json.loads((ROOT/'release.json').read_text())
    except (FileNotFoundError,ValueError):data['release']=None
    return data
def durable_replace(path, data):
    temp=path.with_suffix('.tmp')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o640)
    with os.fdopen(fd,'w') as stream:
        os.fchmod(stream.fileno(),0o640)
        stream.write(json.dumps(data,indent=2));stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)
    try:
        directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
    except OSError:
        raise ValueError('Task file replaced, but storage durability is unconfirmed. Refresh before retrying.') from None

def submit(payload):
    if not isinstance(payload,dict) or set(payload)-{'action','id','title','notes','due_at','status','priority','expected_updated_at'}:raise ValueError('Unexpected reminder fields')
    action=payload.get('action')
    if action not in {'add','complete','reopen','update'}:raise ValueError('Unknown reminder action')
    fields={}
    if action in {'add','update'}:
        for key,limit in [('title',180),('notes',4000),('due_at',40)]:
            value=payload.get(key,'')
            if not isinstance(value,str) or len(value)>limit:raise ValueError('Invalid '+key)
            fields[key]=value.strip()
        for key,allowed,default in [('status',{'open','next','in_progress','deferred','completed','cancelled'},'open'),('priority',{'high','normal','low'},'normal')]:
            value=payload.get(key,default)
            if value not in allowed:raise ValueError('Invalid '+key)
            fields[key]=value
        if not fields['title']:raise ValueError('A reminder title is required')
        if fields['due_at']:
            try:date=datetime.fromisoformat(fields['due_at'].replace('Z','+00:00'))
            except ValueError:raise ValueError('Invalid due date')
            if date.tzinfo is None:raise ValueError('Due date must include a timezone')
            fields['due_at']=date.astimezone(timezone.utc).isoformat()
    ROOT.mkdir(parents=True,exist_ok=True,mode=0o750)
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);data=read();data.pop('release',None);now=stamp()
        if action=='add':
            item={'id':uuid.uuid4().hex,**fields,'created_at':now,'updated_at':now};data['items'].append(item)
        else:
            item=next((x for x in data['items'] if x['id']==payload.get('id')),None)
            if item is None:raise ValueError('Reminder not found')
            if payload.get('expected_updated_at') is not None and payload['expected_updated_at']!=item.get('updated_at'):raise ValueError('Item changed in another session. Refresh before saving.')
            if action=='update':item.update(fields)
            else:item['status']='completed' if action=='complete' else 'open'
            item['updated_at']=now
        data['updated_at']=now
        durable_replace(ROOT/'items.json',data)
        try:
            with (ROOT/'audit.jsonl').open('a') as audit:
                audit.write(json.dumps({'action':action,'id':item['id'],'at':now,'status':item['status'],'priority':item.get('priority','normal')})+'\n')
                audit.flush();os.fsync(audit.fileno())
            directory=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
        except OSError:
            raise ValueError('Task saved, but its audit receipt could not be confirmed. Refresh before retrying; do not add it again.') from None
        return item
