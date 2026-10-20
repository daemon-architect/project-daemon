"""Read-only Phoenix alerts for the separate Arrakis working-copy phase."""
def incidents(observation, now):
    if observation is None:
        return []
    base = {'node': 'host:arrakis', 'observed_at': now, 'impact': [],
            'evidence': 'Guarded local encrypted-copy receipt',
            'causality': 'Separate working datasets; production paths remain unchanged.'}
    def item(key, title, detail, status='failed'):
        return dict(base, id='migration:local-' + key, title=title, detail=detail, status=status)
    if not observation.get('available') or now - observation.get('checked_at', 0) > 180:
        return [item('unavailable', 'Arrakis encryption copy monitoring unavailable',
                     'Current working-copy state cannot be verified. Do not approve cutover.')]
    if observation.get('acceptance_state') in ['STOP','STOP_TIMEOUT']:
        return [item('verification-stopped', 'Arrakis encrypted-copy verification stopped',
                     'Automatic content acceptance failed, timed out or lost its copy heartbeat. Preserve originals and inspect the local verification receipt; cutover remains blocked.')]
    state = observation.get('state')
    if state == 'PRODUCTION_ENCRYPTED_VERIFIED':
        if (observation.get('production_paths_changed') is True
                and observation.get('cutover_approved') is True
                and observation.get('completed') == observation.get('total') == 13
                and observation.get('acceptance_state') == 'PASS_BOUNDED_ACCEPTANCE'):
            return []
        return [item('completion-inconsistent', 'Arrakis cutover completion evidence is inconsistent',
                     'The completion state lacks required path, dataset or content acceptance evidence. Review the cutover receipts.')]
    if state == 'STOP':
        return [item('stopped', 'Arrakis encrypted working copy stopped',
                     'The copy failed or a safety gate stopped it. Original data and resumable receive state are retained. Review the local-copy receipt before resuming.')]
    if state in ['preflight', 'copying']:
        if now - observation.get('observed_at', 0) > 180:
            return [item('stale', 'Arrakis encryption copy heartbeat is stale',
                         'The copy worker has not refreshed its receipt for three minutes. Verify the worker and storage before proceeding.')]
        return []
    if state == 'READY_FOR_LOCAL_CONTENT_VERIFICATION' and observation.get('acceptance_state')=='PASS_BOUNDED_ACCEPTANCE':
        return [item('final-sync', 'Arrakis encrypted copy awaits final synchronization',
                     'Online catch-up and bounded content/permission checks passed. Writer quiescence, final recovery synchronization and service cutover remain required.', 'degraded')]
    if state == 'READY_FOR_LOCAL_CONTENT_VERIFICATION':
        return [item('acceptance', 'Arrakis encrypted working copy needs acceptance',
                     'Initial working-data transfer finished. Content verification, final synchronization and service cutover are still required.', 'degraded')]
    return [item('unknown', 'Arrakis encryption copy state needs review',
                 'The observer returned an unsupported state. No cutover approval is implied.')]
