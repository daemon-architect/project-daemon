"""Bounded, consistent recent-detection reads; no changes to indexed documents."""
from datetime import datetime,timedelta,timezone
import time
FIELDS=['@timestamp','event.*','rule.*','source.*','destination.*','network.*','observer.*','host.*','related.*','tags']
def recent_hits(index,request,page_size=100,max_pages=20,max_seconds=20):
    end=datetime.now(timezone.utc);start=end-timedelta(minutes=10);pit=None;hits=[];pages=0;total=None;complete=False;deadline=time.monotonic()+max_seconds;cursor=None
    try:
        opened=request(index+'/_pit?keep_alive=1m','POST',None);pit=opened.get('id')
        if not isinstance(pit,str) or not pit:raise RuntimeError('PIT creation failed')
        if opened.get('_shards',{}).get('failed',0):raise RuntimeError('PIT has failed shards')
        while pages<max_pages and time.monotonic()<deadline:
            body={'size':page_size,'pit':{'id':pit,'keep_alive':'1m'},'sort':[{'@timestamp':{'order':'desc','unmapped_type':'date'}},{'_shard_doc':'desc'}],'track_total_hits':True,'_source':FIELDS,'query':{'range':{'@timestamp':{'gte':start.isoformat(),'lte':end.isoformat()}}}}
            if cursor is not None:body['search_after']=cursor
            reply=request('/_search','POST',body);pages+=1
            if reply.get('pit_id'):pit=reply['pit_id']
            if reply.get('error') or reply.get('timed_out') or reply.get('_shards',{}).get('failed',0):raise RuntimeError('Detection search incomplete or failed')
            result=reply.get('hits',{});batch=result.get('hits');count=result.get('total')
            if not isinstance(batch,list):raise ValueError('Missing detection hit list')
            if isinstance(count,int):total=count
            elif isinstance(count,dict) and count.get('relation')=='eq' and isinstance(count.get('value'),int):total=count['value']
            else:raise ValueError('Exact detection total unavailable')
            if not batch:
                complete=len(hits)==total;break
            last=batch[-1].get('sort')
            if not isinstance(last,list) or len(last)!=2 or last==cursor:raise ValueError('Invalid detection page cursor')
            hits.extend(batch);cursor=last
            if len(hits)>=total:complete=len(hits)==total;break
        return list(reversed(hits)),{'complete':complete,'returned':len(hits),'total':total,'pages':pages,'page_limit':max_pages,'window_start':start.isoformat(),'window_end':end.isoformat()}
    finally:
        if pit:
            closed=request('/_pit','DELETE',{'id':pit})
            if closed.get('succeeded') is not True:raise RuntimeError('PIT cleanup not confirmed')
