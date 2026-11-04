"""Bounded recent-state readers. Original history is retained unchanged."""
import json
from pathlib import Path
MAX_BYTES=16*1024*1024
MAX_LINE_BYTES=1024*1024
MAX_RECORDS=2000
READ_STATUS={}
def recent_lines(path,max_records=MAX_RECORDS,max_bytes=MAX_BYTES):
 p=Path(path);meta={'scope':'bounded recent history','max_bytes':max_bytes,'max_records':max_records,'max_record_bytes':MAX_LINE_BYTES,'historical_records_retained':True,'omitted_oversize_records':0}
 try:
  with p.open('rb') as f:
   size=f.seek(0,2);offset=max(0,size-max_bytes);f.seek(offset);data=f.read(min(size,max_bytes))
  meta.update(source_bytes=size,byte_window_truncated=offset>0)
  if offset:data=data.partition(b'\n')[2]
  raw=data.splitlines();meta['record_window_truncated']=len(raw)>max_records;result=[]
  for line in raw[-max_records:]:
   if len(line)>MAX_LINE_BYTES:meta['omitted_oversize_records']+=1;continue
   result.append(line.decode('utf-8',errors='replace'))
  meta['returned_records']=len(result)
 except OSError:result=[];meta.update(unavailable=True,returned_records=0)
 READ_STATUS[str(p)]=meta
 return result

def recent_records(path,max_records=MAX_RECORDS):
 out=[]
 for line in recent_lines(path,max_records=max_records):
  try:
   value=json.loads(line)
   if isinstance(value,dict):out.append(value)
  except (ValueError,TypeError):continue
 return out
