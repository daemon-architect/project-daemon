import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('freshness_policy',BASE.parent/'freshness/freshness_policy.py')
policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy);sys.modules['freshness_policy']=policy
spec=importlib.util.spec_from_file_location('current_watchdog',BASE/'watchdog_supervision.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)

class DecisionTests(unittest.TestCase):
    def check(self,**kw):
        args=dict(data={'available':True,'observed_at':1000,'state':'attention'},now=1100,paused=False,enabled='enabled',active='active',attempts=[]);args.update(kw);return w.decision(**args)
    def test_findings_current_is_workflow_healthy(self):self.assertEqual(self.check(),('healthy','guardian_current'))
    def test_missing_observation_eligible(self):self.assertEqual(self.check(data={})[1],'refresh_guardian')
    def test_stopped_timer_held_even_if_enabled(self):self.assertEqual(self.check(data={},active='inactive')[1],'schedule_stopped_or_unverified')
    def test_fresh_receipt_does_not_hide_stopped_timer(self):self.assertEqual(self.check(active='inactive')[0],'attention')
    def test_disabled_and_masked_held(self):
        for state in ['disabled','masked','static','unknown','',None]:self.assertEqual(self.check(data={},enabled=state)[1],'schedule_disabled_or_unverified')
    def test_runtime_enabled_supported(self):self.assertEqual(self.check(enabled='enabled-runtime')[0],'healthy')
    def test_unverified_active_held(self):
        for state in ['unknown','',None,'activating']:self.assertEqual(self.check(data={},active=state)[1],'schedule_stopped_or_unverified')
    def test_enabled_failed_timer_eligible(self):self.assertEqual(self.check(data={},active='failed')[1],'refresh_guardian')
    def test_pause_prevents_recovery(self):self.assertEqual(self.check(data={},paused=True),('maintenance','explicit_pause'))
    def test_observe_does_not_control(self):self.assertEqual(self.check(data={},mode='observe')[1],'observe_only_no_recovery')
    def test_observe_current_may_report_current(self):self.assertEqual(self.check(mode='observe')[0],'healthy')
    def test_running_not_duplicated(self):self.assertEqual(self.check(data={},running=True)[0],'waiting')
    def test_rewritten_timestamp_not_observation(self):self.assertEqual(self.check(data={'available':True,'updated_at':1100})[1],'refresh_guardian')
    def test_bad_and_future_timestamps_not_fresh(self):
        for stamp in [True,'1000',float('nan'),float('inf'),10**10000,1200,800,None]:
            with self.subTest(kind=type(stamp).__name__):self.assertEqual(self.check(data={'available':True,'observed_at':stamp})[1],'refresh_guardian')
    def test_bad_receipt_shape_not_current(self):self.assertEqual(self.check(data=[])[1],'refresh_guardian')
    def test_cooldown_and_limit_preserved(self):
        for attempts in [[1090],[100,500,900]]:self.assertEqual(self.check(data={},attempts=attempts)[1],'recovery_budget_or_cooldown')
    def test_exact_cooldown_boundary_eligible(self):self.assertEqual(self.check(data={},attempts=[200])[1],'refresh_guardian')
    def test_only_fixed_units_and_start(self):
        run=Mock(return_value=(0,''));self.assertTrue(w.recover(run));self.assertEqual([x.args[0] for x in run.call_args_list],[['systemctl','start','--no-block',w.UNIT+'.timer'],['systemctl','start','--no-block',w.UNIT+'.service']])
    def test_timer_submission_failure_stops_service_submission(self):
        run=Mock(return_value=(1,''));self.assertFalse(w.recover(run));self.assertEqual(run.call_count,1)
    def test_service_submission_failure_not_success(self):self.assertFalse(w.recover(Mock(side_effect=[(0,''),(1,'')])))

class HistoryAndInputTests(unittest.TestCase):
    def test_bad_history_never_becomes_empty(self):
        for value in [None,{},'broken',[True],['1000'],[float('nan')],[float('inf')],[1101],[-1],[0],[10**10000],[1]*2049]:
            with self.subTest(kind=type(value).__name__):
                with self.assertRaises(ValueError):w.recent_attempts(value,1100)
    def test_expired_valid_history_removed_only_in_memory(self):self.assertEqual(w.recent_attempts([1,99000],100000),[99000.0])
    def test_missing_history_is_first_use(self):
        p=Mock();p.lstat.side_effect=FileNotFoundError;self.assertEqual(w.load_attempts(p,1100),[])
    def test_bad_json_history_is_error(self):
        p=Mock();p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFREG|0o600,st_uid=0,st_size=5);p.read_text.return_value='bad'
        with self.assertRaises(ValueError):w.load_attempts(p,1100)
    def test_unsafe_budget_metadata_is_error(self):
        for mode,uid,size in [(stat.S_IFLNK|0o600,0,5),(stat.S_IFREG|0o640,0,5),(stat.S_IFREG|0o600,1,5),(stat.S_IFREG|0o600,0,200000)]:
            p=Mock();p.lstat.return_value=SimpleNamespace(st_mode=mode,st_uid=uid,st_size=size)
            with self.assertRaises(ValueError):w.load_attempts(p,1100)
    def test_profile_must_be_explicit_and_observe_or_recover(self):
        good={'schema':w.SCHEMA,'mode':'observe','input_state_dir':'/state'}
        for value in [{},[],dict(good,mode='enable'),dict(good,input_state_dir='<PLACEHOLDER>'),dict(good,input_state_dir='/state/../escape'),dict(good,extra=True)]:
            with patch.object(w,'protected_json',return_value=value):
                with self.assertRaises(ValueError):w.profile(Path('/profile'))
    def test_corrupt_source_is_missing_without_commands(self):
        with patch.object(w,'protected_json',side_effect=ValueError):self.assertEqual(w.read_receipt(Path('/receipt')),{})
    def test_atomic_pre_replace_failure_retains_existing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state';p.write_text('original')
            with patch.object(policy.os,'fsync',side_effect=OSError):
                with self.assertRaises(OSError):policy.atomic_json(p,{'new':True})
            self.assertEqual(p.read_text(),'original');self.assertEqual([x.name for x in Path(d).iterdir()],['state'])
    def test_atomic_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'link';p.symlink_to(Path(d)/'elsewhere')
            with self.assertRaises(ValueError):policy.atomic_json(p,{})
    def test_manifest_runtime_hashes(self):
        import install
        manifest,sources=install.bundle();self.assertEqual(len(sources),7)
    def test_embedded_acceptance_compiles(self):
        import accept_native
        compile(accept_native.LIVE_BARRIER,'live-barrier','exec')

class MigrationTests(unittest.TestCase):
    def test_known_source_preflight_checks_every_input(self):
        import upgrade_existing as u
        manifest,sources=u.bundle();targets={}
        for name,raw in sources.items():
            p=Mock();p.parent.parents=[];p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFREG|0o644,st_uid=0,st_gid=0);p.read_bytes.return_value=raw;targets[name]=p
        with patch.object(u,'protected'):u.check_existing(manifest,targets)
        for p in targets.values():self.assertEqual(p.read_bytes.call_count,2 if p is targets['policy'] else 1)
    def test_group_writable_code_refused_before_mutation(self):
        import upgrade_existing as u
        manifest,sources=u.bundle();p=Mock();p.parent.parents=[];p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFREG|0o664,st_uid=0,st_gid=0)
        with patch.object(u,'protected'):
            with self.assertRaises(ValueError):u.check_existing(manifest,{'supervisor':p})
    def test_unknown_source_refused(self):
        import upgrade_existing as u
        manifest,sources=u.bundle();p=Mock();p.parent.parents=[];p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFREG|0o644,st_uid=0,st_gid=0);p.read_bytes.return_value=b'unknown'
        with patch.object(u,'protected'):
            with self.assertRaises(ValueError):u.check_existing(manifest,{'supervisor':p})

class WrapperTests(unittest.TestCase):
    def run_case(self,api_active,curl_ok,supervisor_ok):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);log=d/'calls';env=dict(os.environ,PATH=str(d)+':/usr/bin:/bin',CALLS=str(log))
            for name,body in {'supervise':'echo supervise >> "$CALLS"\nexit '+str(0 if supervisor_ok else 1),'systemctl':'echo "$*" >> "$CALLS"\ncase "$1" in is-active) exit '+str(0 if api_active else 1)+';; esac','curl':'echo curl >> "$CALLS"\nexit '+str(0 if curl_ok else 1),'logger':'echo logger >> "$CALLS"'}.items():
                p=d/name;p.write_text('#!/bin/bash\n'+body+'\n');p.chmod(0o700)
            wrapper=(BASE/'phoenix-watchdog.sh').read_text().replace('/usr/bin/python3 /usr/local/lib/daemon/watchdog_supervision.py',str(d/'supervise'))
            p=d/'wrapper';p.write_text(wrapper);subprocess.run(['/bin/bash',str(p)],env=env,check=True)
            return log.read_text().splitlines()
    def test_api_down_still_supervises(self):
        calls=self.run_case(False,False,True);self.assertEqual(calls[0],'supervise');self.assertIn('restart phoenix-api.service',calls)
    def test_supervisor_failure_does_not_suppress_api_recovery(self):
        calls=self.run_case(False,False,False);self.assertEqual(calls[0],'supervise');self.assertIn('logger',calls);self.assertIn('restart phoenix-api.service',calls)
    def test_http_failure_preserves_api_recovery(self):self.assertIn('restart phoenix-api.service',self.run_case(True,False,True))
    def test_all_current_never_restarts(self):self.assertFalse(any(x.startswith('restart') for x in self.run_case(True,True,True)))

if __name__=='__main__':unittest.main()
