"""Explicit NAS cutover stages. Never destroys originals or rolls back released writes."""
import json, pathlib, subprocess, sys, time
from cutover_prepare import call, command
B=pathlib.Path('/var/lib/daemon/arrakis-local-encryption');D=B/'cutover'

def load():return json.loads((D/'private-checkpoint.json').read_text())
def save(d):
    d['observed_at']=time.time();p=D/'checkpoint.tmp';p.write_text(json.dumps(d,indent=2));p.chmod(0o600);p.replace(D/'private-checkpoint.json')
def stopped():
    s=[x for x in call('service.query') if x['service'] in ['cifs','nfs']]
    assert len(s)==2 and all(x['state']=='STOPPED' for x in s),'Share services must be stopped'
def stage(action):
    d=load()
    if action=='freeze':
        assert d['state'] in ['PREPARED_NOT_QUIESCED','FREEZING']
        proof=json.loads((D/'client-quiescence.json').read_text())
        assert proof['forge_paused'] and proof['log_paused'] and time.time()-proof['observed_at']<300
        d['state']='FREEZING';save(d)
        for service in ['cifs','nfs']:
            current=call('service.query',[['service','=',service]])[0]
            if current['state']!='STOPPED':call('service.stop',service,{'silent':False})
        stopped();command('zpool','sync',json.loads((B/'config.json').read_text())['pool'])
        for row in d['sources']:command('zfs','set','readonly=on',row['source'])
        d['state']='FROZEN';save(d)
    elif action=='activate':
        assert d['state']=='FROZEN' and not d['writes_released'];stopped()
        p=json.loads((B/'final-sync-plan.json').read_text());a=json.loads((B/'acceptance-watcher.json').read_text());r=json.loads((D/'final-recovery-acceptance.json').read_text())
        assert a['state']=='PASS_BOUNDED_ACCEPTANCE' and a['snapshot']==p['snapshot']
        assert r['state']=='PASS_BOUNDED_CONTENT' and r['snapshot']==p['snapshot'] and r['datasets']==len(p['datasets'])
        for row in d['sources']:
            assert command('zfs','get','-Hp','-o','value','readonly',row['source'])=='on'
            assert int(command('zfs','get','-Hp','-o','value','written@'+p['snapshot'],row['source']))==0,'Source changed after final snapshot'
            assert command('zfs','get','-Hp','-o','value','receive_resume_token',row['target'])=='-'
            if command('zfs','get','-Hp','-o','value','mounted',row['target'])=='no':command('zfs','mount',row['target'])
        d['state']='UPDATING_PATHS';save(d)
        for row in d['shares']:
            current=call('sharing.'+row['kind']+'.query',[['id','=',row['id']]])[0]
            assert current['path']==row['old_path']
            call('sharing.'+row['kind']+'.update',row['id'],{'path':row['new_path'],'enabled':False})
        for row in d['users']:
            assert call('user.query',[['id','=',row['id']]],{'select':['home']})[0]['home']==row['old_path']
            call('datastore.update','account.bsdusers',row['id'],{'home':row['new_path']},{'prefix':'bsdusr_'})
        call('etc.generate','user')
        assert all(call('user.query',[['id','=',row['id']]],{'select':['home']})[0]['home']==row['new_path'] for row in d['users'])
        for service in ['cifs','nfs']:
            if call('service.query',[['service','=',service]])[0]['state']!='STOPPED':call('service.stop',service,{'silent':False})
        stopped();d['production_paths_changed']=True;d['state']='PATHS_UPDATED_READONLY';save(d)
    elif action=='release':
        assert d['state']=='PATHS_UPDATED_READONLY';stopped()
        # Once writes can resume, restoring old sources automatically would lose new writes.
        d['writes_released']=True;d['state']='RELEASING';save(d)
        for row in d['sources']:call('pool.dataset.update',row['target'],{'readonly':'OFF'})
        for row in d['shares']:call('sharing.'+row['kind']+'.update',row['id'],{'enabled':row['original']['enabled']})
        for service in ['nfs','cifs']:
            if call('service.query',[['service','=',service]])[0]['state']!='RUNNING':call('service.start',service,{'silent':False})
        d['state']='SERVING_ENCRYPTED_PENDING_CLIENT_ACCEPTANCE';save(d)
    elif action=='rollback_before_release':
        assert not d['writes_released'],'New writes require explicit reconciliation; automatic rollback refused'
        for service in ['cifs','nfs']:
            current=call('service.query',[['service','=',service]])[0]
            if current['state']!='STOPPED':call('service.stop',service,{'silent':False})
        for row in d['shares']:call('sharing.'+row['kind']+'.update',row['id'],{'path':row['old_path'],'enabled':False})
        for row in d['users']:call('datastore.update','account.bsdusers',row['id'],{'home':row['old_path']},{'prefix':'bsdusr_'})
        call('etc.generate','user')
        for row in d['sources']:command('zfs','set','readonly='+row['properties']['readonly'],row['source'])
        for row in d['shares']:call('sharing.'+row['kind']+'.update',row['id'],{'enabled':row['original']['enabled']})
        for service in d['services']:
            if service['state']=='RUNNING':call('service.start',service['service'],{'silent':False})
        d['state']='ROLLED_BACK_BEFORE_WRITE_RELEASE';d['production_paths_changed']=False;save(d)
    else:raise ValueError('Unknown explicit stage')
    return {'state':d['state'],'production_paths_changed':d['production_paths_changed'],'writes_released':d['writes_released']}
if __name__=='__main__':
    try:print(json.dumps(stage(sys.argv[1])))
    except Exception as e:
        print(json.dumps({'state':'STOP_CUTOVER','error_type':type(e).__name__}));raise SystemExit(1)
