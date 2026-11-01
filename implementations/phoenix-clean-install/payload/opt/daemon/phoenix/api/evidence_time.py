"""Bounded producer-time evidence. A copied file cannot refresh its observation."""
import datetime,math
TIME_KEYS=('observed_at','generated_at','timestamp','updated_at')
FUTURE_TOLERANCE=5

def parse_time(value):
    if isinstance(value,bool):raise ValueError('Invalid source timestamp')
    if isinstance(value,(int,float)):
        observed=float(value)
    elif isinstance(value,str) and value.strip():
        text=value.strip()
        try:observed=float(text)
        except ValueError:
            stamp=datetime.datetime.fromisoformat(text.replace('Z','+00:00'))
            if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=datetime.timezone.utc)
            observed=stamp.timestamp()
    else:raise ValueError('Invalid source timestamp')
    if not math.isfinite(observed) or observed<=0:raise ValueError('Invalid source timestamp')
    if observed>1e12:observed/=1000
    # Also verify it can be represented by the API's ISO date format.
    datetime.datetime.fromtimestamp(observed,datetime.timezone.utc)
    return observed

def artifact_time(payload,modified,now,limit=None):
    if not isinstance(payload,dict):raise ValueError('Invalid source object')
    if not math.isfinite(now) or now<=0:raise ValueError('Invalid assessment time')
    if limit is not None and (type(limit) not in [int,float] or not math.isfinite(limit) or limit<=0):raise ValueError('Invalid freshness limit')
    selected=next((key for key in TIME_KEYS if key in payload),None)
    evidence={'available':False,'file_available':True,'stale':None,'timestamp_basis':'producer' if selected else 'file_mtime','timestamp_field':selected,'timestamp_state':'invalid','observed_at':None}
    try:observed=parse_time(payload[selected] if selected else modified)
    except (ValueError,TypeError,OverflowError,OSError):
        evidence['error']='Source timestamp unavailable or invalid';return evidence
    availability=payload.get('available',True)
    if type(availability) is not bool:
        evidence['error']='Source availability is invalid';return evidence
    declared_stale=payload.get('stale')
    if declared_stale is not None and type(declared_stale) is not bool:
        evidence['error']='Source stale flag is invalid';return evidence
    age=now-observed;future=age < -FUTURE_TOLERANCE
    state='future' if future else 'unverified' if selected is None else 'stale' if declared_stale is True or limit is not None and age>limit else 'current'
    stale=future or declared_stale is True or (selected is not None and limit is not None and age>limit)
    evidence.update(available=availability,observed_at=datetime.datetime.fromtimestamp(observed,datetime.timezone.utc).isoformat(),age_seconds=round(max(0,age)),clock_skew_seconds=round(-age,3) if future else 0,stale=bool(stale),timestamp_state=state,freshness_limit_seconds=limit)
    return evidence

def observation_stale(payload,limit,now):
    """API envelope assessment; never refresh a producer-declared stale result."""
    if not isinstance(payload,dict) or payload.get('stale') is True:return True
    try:evidence=artifact_time(payload,0,now,limit)
    except (ValueError,TypeError,OverflowError,OSError):return True
    return not evidence['available'] or evidence['timestamp_basis']!='producer' or evidence['timestamp_state']!='current' or evidence['stale'] is not False
