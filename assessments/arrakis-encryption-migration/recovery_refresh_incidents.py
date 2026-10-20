"""Read-only recovery-refresh failure checks; success never approves cutover."""
def incidents(observation, now):
    if observation is None:
        return []
    reason = None
    if not observation.get('available') or now-observation.get('checked_at', 0)>180:
        reason='Recovery refresh observation is unavailable or stale.'
    elif str(observation.get('state','')).startswith('STOP'):
        reason='Recovery refresh stopped or failed verification. Preserve the existing recovery copy and inspect the private receipt.'
    elif observation.get('state') in ['PREFLIGHT','REPLICATING'] and now-observation.get('observed_at',0)>180:
        reason='Recovery refresh worker heartbeat is stale.'
    if not reason:
        return []
    return [{'id':'migration:recovery-refresh','node':'host:caladan','observed_at':now,'impact':[],
             'evidence':'Guarded recovery refresh receipt','causality':'Production paths remain unchanged.',
             'title':'Arrakis recovery refresh needs attention','detail':reason+' Production cutover remains blocked.','status':'failed'}]
