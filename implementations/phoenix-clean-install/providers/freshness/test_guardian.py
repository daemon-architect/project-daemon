import copy
import importlib.util
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BASE=Path(__file__).resolve().parent
classifier_path=BASE.parents[2]/'monitoring/collector-autonomy/source/automation_outcomes.py'
classifier_spec=importlib.util.spec_from_file_location('automation_outcomes',classifier_path)
classifier=importlib.util.module_from_spec(classifier_spec);classifier_spec.loader.exec_module(classifier);sys.modules['automation_outcomes']=classifier
import freshness_policy as policy
import install
spec=importlib.util.spec_from_file_location('freshness_guardian',BASE/'freshness_guardian.py')
guardian=importlib.util.module_from_spec(spec);spec.loader.exec_module(guardian)

class Policy(unittest.TestCase):
    def test_factory_profile_is_explicit_and_strict(self):
        value={'schema':policy.SCHEMA,'mode':'observe','input_state_dir':'/owned/state'}
        self.assertEqual(policy.validate_profile(value),value)
        for bad in [{**value,'command':'anything'},{**value,'mode':'unknown'},{**value,'input_state_dir':'relative'},{**value,'input_state_dir':'/owned/../state'}]:
            with self.assertRaises(ValueError):policy.validate_profile(bad)

    def test_disabled_masked_stopped_and_observe_are_held(self):
        for mode,paused,active,enabled in [('observe',False,'active','enabled'),('recover',True,'active','enabled'),('recover',False,'active','disabled'),('recover',False,'active','masked'),('recover',False,'inactive','enabled'),('recover',False,'unknown','enabled')]:
            self.assertIsNotNone(policy.recovery_hold(mode,paused,active,enabled))

    def test_only_enabled_active_or_failed_timer_is_recoverable(self):
        for active,enabled in [('active','enabled'),('failed','enabled'),('active','enabled-runtime')]:
            self.assertIsNone(policy.recovery_hold('recover',False,active,enabled))

    def test_unknown_history_is_not_reset(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'attempts';p.write_text('not-json')
            meta=SimpleNamespace(st_mode=stat.S_IFREG|0o640,st_uid=0,st_size=p.stat().st_size)
            with patch.object(Path,'lstat',return_value=meta):
                with self.assertRaises(ValueError):policy.load_attempts(p,1000000)
            self.assertEqual(p.read_text(),'not-json')

    def test_invalid_history_values_fail_closed(self):
        for value in [[],{'a':[True]},{'a':['1']},{'a':[float('nan')]},{'a':[1000001]},{'a':[0]}]:
            with tempfile.TemporaryDirectory() as temp:
                p=Path(temp)/'attempts';p.write_text(json.dumps(value));meta=SimpleNamespace(st_mode=stat.S_IFREG|0o640,st_uid=0,st_size=p.stat().st_size)
                with patch.object(Path,'lstat',return_value=meta):
                    with self.assertRaises(ValueError):policy.load_attempts(p,1000000)

    def test_valid_history_is_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'attempts';p.write_text('{"a":[999990]}');meta=SimpleNamespace(st_mode=stat.S_IFREG|0o640,st_uid=0,st_size=p.stat().st_size)
            with patch.object(Path,'lstat',return_value=meta):self.assertEqual(policy.load_attempts(p,1000000),{'a':[999990]})

    def test_symlink_history_is_rejected(self):
        meta=SimpleNamespace(st_mode=stat.S_IFLNK|0o777,st_uid=0,st_size=10)
        with patch.object(Path,'lstat',return_value=meta):
            with self.assertRaises(ValueError):policy.load_attempts(Path('/unused'),1000000)

    def test_state_write_is_private_and_has_no_leftover_temporary(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'state';policy.atomic_json(p,{'x':1})
            self.assertEqual(json.loads(p.read_text()),{'x':1});self.assertEqual(p.stat().st_mode&0o777,0o640);self.assertEqual(len(list(p.parent.iterdir())),1)

    def test_symlink_write_does_not_touch_victim(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);victim=p/'victim';victim.write_text('original');link=p/'link';link.symlink_to(victim)
            with self.assertRaises(ValueError):policy.atomic_json(link,{})
            self.assertEqual(victim.read_text(),'original')

    def test_file_sync_failure_keeps_previous_state(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'state';p.write_text('{"old":true}')
            with patch.object(policy.os,'fsync',side_effect=OSError('synthetic failure')):
                with self.assertRaises(OSError):policy.atomic_json(p,{'new':True})
            self.assertEqual(json.loads(p.read_text()),{'old':True});self.assertEqual(len(list(p.parent.iterdir())),1)

class Worker(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.state=self.root/'state';self.private=self.root/'private';self.state.mkdir();self.private.mkdir();self.calls=[];self.enabled='enabled';self.active='active';self.substate='waiting';self.running='inactive';self.mode='recover';self.history={}
        self.stack=[]
        settings={'STATE':self.state,'PRIVATE':self.private,'OUTPUT':self.state/'guardian.json','PAUSE':self.root/'pause','CONFIG':self.root/'config','TARGETS':[('owned','input.json','owned-fixture',90,[])]}
        for name,value in settings.items():self.stack.append(patch.object(guardian,name,value))
        self.stack.extend([patch.object(guardian,'load_profile',side_effect=lambda p:{'schema':policy.SCHEMA,'mode':self.mode,'input_state_dir':str(self.state)}),patch.object(guardian,'load_attempts',side_effect=lambda p,n:copy.deepcopy(self.history)),patch.object(guardian.time,'time',return_value=1000000),patch.object(guardian,'command',side_effect=self.command)])
        for item in self.stack:item.start()
        (self.state/'watchdog-supervision-current.json').write_text(json.dumps({'observed_at':1000000,'state':'healthy'}))

    def tearDown(self):
        for item in reversed(self.stack):item.stop()
        self.temp.cleanup()

    def command(self,args):
        self.calls.append(args)
        if args[0]=='logger':return 0,''
        if args[1]=='is-enabled':return 0,self.enabled
        if args[1]=='show':return 0,self.substate
        if args[1]=='is-active':return 0,self.active if args[-1].endswith('.timer') else self.running
        return 0,''

    def mutate(self):return [x for x in self.calls if x[0]=='systemctl' and x[1] not in ['is-active','is-enabled','show']]
    def execute(self):
        guardian.main();return json.loads(guardian.OUTPUT.read_text())
    def input(self,value): (self.state/'input.json').write_text(json.dumps(value))
    def test_healthy_source_does_not_request_work(self):
        self.input({'observed_at':1000000});result=self.execute();self.assertEqual(result['state'],'healthy');self.assertEqual(self.mutate(),[])
    def test_observe_mode_cannot_refresh_missing_source(self):
        self.mode='observe';result=self.execute();self.assertEqual(self.mutate(),[]);self.assertFalse(result['policy']['recovery_enabled']);self.assertIn('observe-only',result['checks'][0]['action'])
    def test_disabled_timer_is_not_enabled_or_started(self):
        self.enabled='disabled';result=self.execute();self.assertEqual(self.mutate(),[]);self.assertIn('not enabled',result['checks'][0]['action'])
    def test_masked_timer_is_not_started(self):
        self.enabled='masked';self.execute();self.assertEqual(self.mutate(),[])
    def test_stopped_enabled_timer_is_held(self):
        self.active='inactive';result=self.execute();self.assertEqual(self.mutate(),[]);self.assertIn('inactive',result['checks'][0]['action'])
    def test_global_pause_is_held(self):
        guardian.PAUSE.touch();self.execute();self.assertEqual(self.mutate(),[])
    def test_stale_enabled_collector_gets_only_fixed_refresh(self):
        result=self.execute();self.assertEqual(self.mutate(),[['systemctl','start','--no-block','owned-fixture.service']]);self.assertIn('awaiting fresh',result['checks'][0]['action']);self.assertEqual(result['state'],'attention')
    def test_runtime_enabled_collector_is_supported(self):
        self.enabled='enabled-runtime';self.execute();self.assertEqual(len(self.mutate()),1)
    def test_failed_enabled_timer_is_started_without_enabling(self):
        self.active='failed';self.execute();self.assertEqual(self.mutate(),[['systemctl','start','owned-fixture.timer'],['systemctl','start','--no-block','owned-fixture.service']])
    def test_stranded_timer_is_rearmed_without_changing_enable_policy(self):
        self.substate='elapsed';self.execute();self.assertEqual(self.mutate(),[['systemctl','restart','owned-fixture.timer'],['systemctl','start','--no-block','owned-fixture.service']])
    def test_existing_running_collector_is_not_restarted(self):
        self.running='active';self.execute();self.assertEqual(self.mutate(),[])
    def test_cooldown_and_daily_limit_prevent_mutation(self):
        for stamps in [[999900],[999000,998000,997000]]:
            self.history={'owned':stamps};self.execute();self.assertEqual(self.mutate(),[]);self.calls=[]
    def test_shared_aliases_use_one_budget(self):
        guardian.TARGETS=[('one','input.json','owned-fixture',90,[]),('two','input2.json','owned-fixture',90,[])];self.history={'one':[999000],'two':[998000,997000]};self.execute();self.assertEqual(self.mutate(),[])
    def test_budget_reservation_failure_cannot_submit_refresh(self):
        original=guardian.write
        def write(path,value):
            if path.name=='attempts.json':raise OSError('synthetic reserve failure')
            return original(path,value)
        with patch.object(guardian,'write',side_effect=write):
            with self.assertRaises(OSError):guardian.main()
        self.assertEqual(self.mutate(),[])
    def test_corrupt_budget_does_not_start_any_inspection_or_refresh(self):
        with patch.object(guardian,'load_attempts',side_effect=ValueError('invalid history')):
            with self.assertRaises(ValueError):guardian.main()
        self.assertEqual(self.calls,[])
    def test_malformed_source_does_not_crash_other_checks(self):
        self.mode='observe';guardian.TARGETS=[('storage','input.json','owned-fixture',90,[]),('other','other.json','owned-fixture',90,[])];self.input([]);(self.state/'other.json').write_text('{"observed_at":1000000}');result=self.execute();self.assertEqual(result['checks'][0]['state'],'attention');self.assertEqual(result['checks'][1]['state'],'healthy');self.assertEqual(self.mutate(),[])
    def test_fresh_application_attention_does_not_restart_application(self):
        guardian.TARGETS=[('functional','input.json','owned-fixture',90,[])];self.input({'observed_at':1000000,'state':'attention'});self.execute();self.assertEqual(self.mutate(),[])
    def test_findings_survive_an_unrelated_schedule_problem(self):
        guardian.TARGETS=[('automation','input.json','owned-fixture',90,[])];self.input({'observed_at':1000000,'hosts':[{'available':True,'state':'attention','issues':[{'kind':'security_finding'}]}]});self.enabled='disabled';result=self.execute();self.assertEqual(result['checks'][0]['finding_count'],1);self.assertEqual(self.mutate(),[])
    def test_original_timestamp_is_not_replaced_by_file_time(self):
        self.mode='observe';self.input({'observed_at':999000});result=self.execute();self.assertEqual(result['checks'][0]['observed_at'],999000);self.assertEqual(result['checks'][0]['state'],'attention')

    def test_liveness_retry_never_starts_broad_pipeline(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.execute()
        self.assertEqual(self.mutate(),[['systemctl','start','--no-block','daemon-host-liveness.service']])
    def test_liveness_stranded_parent_is_not_rearmed(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.substate='elapsed';self.execute()
        self.assertEqual(self.mutate(),[['systemctl','start','--no-block','daemon-host-liveness.service']])
    def test_liveness_failed_parent_is_not_rearmed(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.active='failed';self.execute()
        self.assertEqual(self.mutate(),[['systemctl','start','--no-block','daemon-host-liveness.service']])
    def test_fresh_liveness_failure_remains_visible_without_retry(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.input({'observed_at':1000000,'available':True,'state':'attention','expected_host_count':1,'healthy_count':0,'unhealthy_count':1,'overall':'degraded','ansible_rc':1,'results':[{'host':'owned','status':'FAILED','reason':'connection_timed_out'}]});result=self.execute()
        self.assertEqual(self.mutate(),[]);self.assertEqual(result['checks'][0]['state'],'attention')
    def test_liveness_disabled_parent_holds_retry(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.enabled='disabled';self.execute();self.assertEqual(self.mutate(),[])
    def test_liveness_only_exact_identity_has_special_route(self):
        self.assertEqual(guardian.recovery_unit('Host liveness','other'),'other')
        self.assertEqual(guardian.recovery_unit('other','daemon-control-cycle'),'daemon-control-cycle')

    def test_liveness_timestamp_alone_is_not_a_healthy_result(self):
        guardian.TARGETS=[('Host liveness','input.json','daemon-control-cycle',90,[])]
        self.input({'observed_at':1000000,'available':True});result=self.execute()
        self.assertEqual(result['checks'][0]['state'],'attention')
        self.assertEqual(self.mutate(),[['systemctl','start','--no-block','daemon-host-liveness.service']])
    def test_liveness_duplicate_and_wrong_counts_are_invalid(self):
        d={'expected_host_count':2,'healthy_count':2,'unhealthy_count':0,'overall':'healthy','state':'healthy','ansible_rc':0,'results':[{'host':'same','status':'SUCCESS'},{'host':'same','status':'SUCCESS'}]}
        self.assertFalse(guardian.valid_liveness(d));d['results'][1]['host']='other';self.assertTrue(guardian.valid_liveness(d))
        d['healthy_count']=1;self.assertFalse(guardian.valid_liveness(d))

class Rebuild(unittest.TestCase):
    def test_source_manifest_matches_actual_runtime(self):self.assertEqual(set(install.bundle()),set(install.DESTINATIONS))
    def test_actual_registry_has22_unique_contract_names_and19_producers(self):
        self.assertEqual(len(guardian.TARGETS)+1,22);self.assertEqual(len({x[0] for x in guardian.TARGETS}),21);self.assertEqual(len({x[2] for x in guardian.TARGETS}),19)
    def test_native_acceptance_embedded_barrier_compiles(self):
        import ast
        tree=ast.parse((BASE/'accept_native.py').read_text())
        wrappers=[n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('import pathlib,sys,json,runpy')]
        self.assertEqual(len(wrappers),1)
        compile(wrappers[0],'owned_native_barrier.py','exec')
    def test_nonroot_install_refuses_before_writes(self):
        with patch.object(install.os,'geteuid',return_value=1000),patch.object(Path,'mkdir',side_effect=AssertionError('Unexpected write')):
            with self.assertRaises(PermissionError):install.install('/unused','/unused')

if __name__=='__main__':unittest.main()
