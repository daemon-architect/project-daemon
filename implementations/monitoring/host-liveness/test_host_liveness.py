import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import host_liveness as h

def profile():
    return {'schema':h.SCHEMA,'ansible_config':'/config','inventory':'/inventory','identity':'/identity',
            'known_hosts':'/known_hosts','expected_hosts':['router','controller','server'],
            'local_host':'controller','local_hostname':'controller.example','state_dir':'/state',
            'lock_file':'/private/lock','phoenix_state_file':'/state/host-liveness-current.json','native':{'name':'router','path':'/native.json','expected_name':'router',
            'max_age_seconds':180,'required_checks':['Memory','Storage','Logging','SSH']}}

def native():
    return {'available':True,'observed_at':1000,'name':'router','monit':{'available':True,
        'summary':'\n'.join(x+' OK Process' for x in profile()['native']['required_checks'])}}

class Native(unittest.TestCase):
    def read(self,data,now=1100):return h.native_result(data,profile()['native'],now)
    def test_fresh_bound_core_checks_pass(self):self.assertEqual(self.read(native())['status'],'SUCCESS')
    def test_exact_freshness_boundary(self):self.assertEqual(self.read(native(),1180)['status'],'SUCCESS')
    def test_bad_clocks_fail(self):
        for stamp in [True,None,'1000',float('nan'),float('inf'),1200,1]:
            d=native();d['observed_at']=stamp
            with self.subTest(stamp=stamp):self.assertEqual(self.read(d)['status'],'FAILED')
    def test_missing_or_wrong_identity_fails(self):
        for name in ['',None,'other']:
            d=native();d['name']=name;self.assertEqual(self.read(d)['reason'],'native_identity_mismatch')
    def test_unavailable_native_fails(self):
        d=native();d['available']=False;self.assertEqual(self.read(d)['status'],'FAILED')
    def test_monit_unavailable_fails(self):
        d=native();d['monit']['available']=False;self.assertEqual(self.read(d)['status'],'FAILED')
    def test_missing_or_failed_core_cannot_be_healthy(self):
        for text in ['Memory OK Process','\n'.join(x+' FAILED Process' for x in profile()['native']['required_checks'])]:
            d=native();d['monit']['summary']=text;self.assertEqual(self.read(d)['status'],'FAILED')
    def test_duplicate_or_near_ok_status_rejected(self):
        for tail in ['\nMemory OK Process','\nStorage OKish Process']:
            d=native();d['monit']['summary']+=tail;self.assertEqual(self.read(d)['status'],'FAILED')

class Ansible(unittest.TestCase):
    def pong(self,name='server'):return name+' | SUCCESS => {"ping":"pong"}'
    def test_expected_unique_pong_passes(self):self.assertEqual(h.parse_ansible(self.pong(),{'server'},0)['server']['status'],'SUCCESS')
    def test_empty_success_exit_is_not_healthy(self):self.assertEqual(h.parse_ansible('',{'server'},0)['server']['reason'],'missing_result')
    def test_unexpected_or_duplicate_rejected(self):
        for raw in [self.pong('other'),self.pong()+'\n'+self.pong()]:
            self.assertEqual(h.parse_ansible(raw,{'server'},0)['server']['status'],'FAILED')
    def test_invalid_json_or_wrong_pong_rejected(self):
        for raw in ['server | SUCCESS => {"ping":"other"}','server | SUCCESS => {invalid}','server | FAILED! => {"ping":"pong"}']:
            self.assertEqual(h.parse_ansible(raw,{'server'},0)['server']['status'],'FAILED')
    def test_unexplained_nonzero_cannot_be_healthy(self):self.assertEqual(h.parse_ansible(self.pong(),{'server'},4)['server']['status'],'FAILED')
    def test_one_failure_keeps_confirmed_other_host_pong(self):
        raw=self.pong()+'\nother | UNREACHABLE! => {"unreachable":true}'
        r=h.parse_ansible(raw,{'server','other'},4);self.assertEqual(r['server']['status'],'SUCCESS');self.assertEqual(r['other']['status'],'FAILED')

    def test_transport_failures_have_safe_specific_causes(self):
        cases={'Host key verification failed':'ssh_host_key_untrusted','Permission denied (publickey)':'ssh_authentication_rejected',
               'Connection timed out':'connection_timed_out','setgroups: Operation not permitted':'local_ssh_permission_failure'}
        for message,reason in cases.items():
            raw='server | UNREACHABLE! => '+json.dumps({'unreachable':True,'msg':message})
            row=h.parse_ansible(raw,{'server'},4)['server'];self.assertEqual(row['reason'],reason);self.assertNotIn('msg',row);self.assertNotIn('raw',row)

class Profile(unittest.TestCase):
    def test_explicit_profile_passes(self):self.assertEqual(h.validate(profile()),profile())
    def test_missing_extra_and_duplicate_scope_rejected(self):
        for change in [{'extra':True},{'expected_hosts':['router','controller','controller']},{'identity':'relative'},{'inventory':'/a/../b'}]:
            p=profile();p.update(change)
            with self.assertRaises(ValueError):h.validate(p)
    def test_non_string_host_rejected(self):
        p=profile();p['expected_hosts']=['router','controller',[]]
        with self.assertRaises(ValueError):h.validate(p)
    def test_same_local_native_or_unregistered_rejected(self):
        for v in ['router','missing']:
            p=profile();p['local_host']=v
            with self.assertRaises(ValueError):h.validate(p)
    def test_native_deadline_cannot_be_unbounded(self):
        for age in [True,0,301,'180']:
            p=profile();p['native']['max_age_seconds']=age
            with self.assertRaises(ValueError):h.validate(p)
    def test_duplicate_native_checks_rejected(self):
        p=profile();p['native']['required_checks']=['Memory','Memory']
        with self.assertRaises(ValueError):h.validate(p)

class Collection(unittest.TestCase):
    def run_collect(self,inventory=None,hostname='controller.example'):
        p=profile();inv={'_meta':{'hostvars':{n:{} for n in p['expected_hosts']}}} if inventory is None else inventory
        def execute(args,env,timeout):
            self.assertEqual(env['ANSIBLE_HOST_KEY_CHECKING'],'True')
            for option in ['StrictHostKeyChecking=yes','ControlMaster=no','ControlPath=none','-F /dev/null']:self.assertIn(option,env['ANSIBLE_SSH_ARGS'])
            if args[0]=='ansible-inventory':return 0,json.dumps(inv)
            self.assertIn('all:!controller:!router',args);return 0,'server | SUCCESS => {"ping":"pong"}'
        with patch.object(h,'protected'),patch.object(h,'execute',side_effect=execute),patch.object(h,'read_json',return_value=native()),patch.object(h.socket,'gethostname',return_value=hostname),patch.object(h.time,'time',return_value=1100):
            return h.collect(p)
    def test_three_actual_methods_pass(self):rows,rc=self.run_collect();self.assertEqual(rc,0);self.assertTrue(all(x['status']=='SUCCESS' for x in rows))
    def test_shrunk_or_malformed_inventory_fails_closed(self):
        for inv in [{'_meta':{'hostvars':{}}},{'_meta':{'hostvars':['router','controller','server']}},{}]:
            rows,rc=self.run_collect(inv);self.assertNotEqual(rc,0);self.assertTrue(all(x['status']=='FAILED' for x in rows))
    def test_local_identity_is_not_assumed(self):
        rows,_=self.run_collect(hostname='other');self.assertEqual(next(x for x in rows if x['host']=='controller')['reason'],'local_identity_mismatch')

class Bounds(unittest.TestCase):
    def test_timeout_stops_owned_child(self):
        rc,raw=h.execute([sys.executable,'-c','import time;time.sleep(10)'],dict(os.environ),.1);self.assertEqual((rc,raw),(124,''))
    def test_oversize_child_output_rejected(self):
        rc,raw=h.execute([sys.executable,'-c','print("a"*(2*1024*1024))'],dict(os.environ),5);self.assertEqual((rc,raw),(124,''))
    def test_fifo_and_symlink_are_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ['pipe','link']:
                p=Path(tmp)/name
                if name=='pipe':os.mkfifo(p)
                else:p.symlink_to(Path(tmp)/'elsewhere')
                with self.assertRaises(ValueError):h.read_json(p)

if __name__=='__main__':unittest.main()
