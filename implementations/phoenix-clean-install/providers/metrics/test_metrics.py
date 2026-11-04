import importlib.util
import json
import math
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('monitoring_contracts',BASE.parent/'freshness/monitoring_contracts.py');registry=importlib.util.module_from_spec(spec);spec.loader.exec_module(registry);sys.modules['monitoring_contracts']=registry
sys.path.insert(0,str(BASE))
import monitoring_metrics as mm
import control_exporter as ex
import exporter_config as cfg
import install

def snapshot():return {'available':True,'observed_at':1000,'checks':[{'name':name,'state':'healthy'} for name in sorted(registry.NAMES)]}

class MetricsTests(unittest.TestCase):
    def render(self,d,now=1100):return '\n'.join(mm.metrics(d,now))
    def test_actual_registry_has22contracts(self):self.assertEqual(len(registry.NAMES),22)
    def test_complete_current_snapshot_passes(self):self.assertIn('daemon_monitoring_supervisor_fresh 1',self.render(snapshot()))
    def test_future_clock_does_not_pass(self):
        d=snapshot();d['observed_at']=1101;self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_invalid_timestamp_types_fail_closed(self):
        for x in [True,'1000',None,float('nan'),float('inf'),10**10000]:
            d=snapshot();d['observed_at']=x;self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_stale_snapshot_not_healthy(self):
        text=self.render(snapshot(),1200);self.assertIn('daemon_monitoring_supervisor_attention 1',text);self.assertIn('daemon_monitoring_source_healthy{source="automation"} 0',text)
    def test_findings_are_not_workflow_failure(self):
        d=snapshot();next(x for x in d['checks'] if x['name']=='automation').update(state='findings',finding_count=3);text=self.render(d);self.assertIn('daemon_monitoring_supervisor_attention 0',text);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',text)
    def test_unrelated_bad_row_cannot_erase_findings(self):
        d=snapshot();next(x for x in d['checks'] if x['name']=='automation').update(state='findings',finding_count=3);d['checks'].append({'name':'unexpected','state':'attention'});text=self.render(d);self.assertIn('daemon_monitoring_supervisor_attention 1',text);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',text)
    def test_stale_still_exposes_findings(self):
        d=snapshot();next(x for x in d['checks'] if x['name']=='automation').update(state='findings',finding_count=3);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',self.render(d,1500))
    def test_duplicates_invalid_without_double_counting(self):
        d=snapshot();row=next(x for x in d['checks'] if x['name']=='automation');row.update(state='findings',finding_count=3);d['checks'].append(dict(row));text=self.render(d);self.assertIn('daemon_monitoring_supervisor_available 0',text);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',text)
    def test_negative_or_boolean_count_not_exported_as_number(self):
        for count in [-1,True,float('nan'),1000001]:
            d=snapshot();d['checks'][0].update(state='findings',finding_count=count);self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_missing_source_invalid(self):
        d=snapshot();d['checks'].pop();self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_unknown_and_nondict_shapes_do_not_crash(self):
        for d in [None,[],{'checks':[None,[],{'name':[]}]}]:self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_oversize_check_list_invalid(self):
        d=snapshot();d['checks']+=[None]*1100;self.assertIn('daemon_monitoring_supervisor_available 0',self.render(d))
    def test_expected_offline_is_not_healthy(self):
        d=snapshot();d['checks'][0]['state']='expected_offline';text=self.render(d);name=d['checks'][0]['name'];self.assertIn('daemon_monitoring_source_expected_offline{source="'+name+'"} 1',text);self.assertIn('daemon_monitoring_source_healthy{source="'+name+'"} 0',text)

class ProfileTests(unittest.TestCase):
    def good(self):return {'schema':'daemon.control-metrics.v1','bind_address':'127.0.0.1','port':9124,'state_dir':'/state','max_json_bytes':1048576}
    def test_loopback_profile_valid(self):self.assertEqual(cfg.validate(self.good())['port'],9124)
    def test_existing_wildcard_requires_explicit_profile(self):self.assertEqual(cfg.validate(dict(self.good(),bind_address='0.0.0.0'))['bind_address'],'0.0.0.0')
    def test_public_and_multicast_bind_refused(self):
        for ip in ['8.8.8.8','224.0.0.1','::1','bad']:
            with self.assertRaises(ValueError):cfg.validate(dict(self.good(),bind_address=ip))
    def test_port_must_match_access_contract(self):
        for port in [True,80,9131,65535,'9124']:
            with self.assertRaises(ValueError):cfg.validate(dict(self.good(),port=port))
    def test_schema_unknown_keys_and_paths_refused(self):
        for d in [{},[],dict(self.good(),extra=True),dict(self.good(),state_dir='<PATH>'),dict(self.good(),state_dir='/state/../escape')]:
            with self.assertRaises(ValueError):cfg.validate(d)
    def test_byte_bound_strict(self):
        for bound in [True,0,100,16*1024*1024]:
            with self.assertRaises(ValueError):cfg.validate(dict(self.good(),max_json_bytes=bound))
    def test_profile_metadata_protects_inputs(self):
        for mode,uid in [(stat.S_IFREG|0o644,0),(stat.S_IFLNK|0o600,0),(stat.S_IFREG|0o600,1000)]:
            p=Mock();p.lstat.return_value=SimpleNamespace(st_mode=mode,st_uid=uid,st_size=100)
            with self.assertRaises(ValueError):cfg.load(p)
    def test_monitor_private_address_only(self):
        self.assertEqual(install.monitor_address('192.168.10.10'),'192.168.10.10')
        for ip in ['127.0.0.1','8.8.8.8','224.0.0.1','bad']:
            with self.assertRaises(ValueError):install.monitor_address(ip)

class ExporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.profile={'schema':'daemon.control-metrics.v1','bind_address':'127.0.0.1','port':9124,'state_dir':str(self.root),'max_json_bytes':65536}
        with patch.object(ex,'load_profile',return_value=self.profile):ex.configure()
        for n,value in [('health/health-current.json',{'overall':'healthy','healthy_count':1,'unhealthy_count':0,'healthy':['host-a'],'unhealthy':[]}),('phoenix/coverage-freshness-current.json',snapshot())]:
            p=self.root/n;p.parent.mkdir(parents=True);p.write_text(json.dumps(value))
    def tearDown(self):self.tmp.cleanup()
    def test_valid_summaries_render_numeric_metrics(self):
        text=ex.generate_metrics();self.assertIn('daemon_control_health 1',text);self.assertIn('daemon_control_hosts_healthy 1',text);self.assertIn('daemon_control_summary_input_available{input="health"} 1',text)
    def test_list_json_cannot_crash_endpoint_or_pass(self):
        Path(ex.HEALTH).write_text('[]');text=ex.generate_metrics();self.assertIn('daemon_control_health 0',text);self.assertIn('daemon_control_summary_input_available{input="health"} 0',text)
    def test_dict_with_bad_counter_types_not_healthy(self):
        Path(ex.HEALTH).write_text(json.dumps({'overall':'healthy','healthy_count':True,'unhealthy_count':0,'healthy':[],'unhealthy':[]}));self.assertIn('daemon_control_health 0',ex.generate_metrics())
    def test_bad_host_lists_do_not_crash(self):
        for bad in [None,1,{},'host']:
            d={'overall':'healthy','healthy_count':0,'unhealthy_count':0,'healthy':bad,'unhealthy':[]};Path(ex.HEALTH).write_text(json.dumps(d));self.assertIn('daemon_control_health 0',ex.generate_metrics())
    def test_oversize_summary_refused(self):
        Path(ex.HEALTH).write_text(' '*70000);text=ex.generate_metrics();self.assertIn('daemon_control_summary_input_available{input="health"} 0',text)
    def test_fifo_summary_does_not_block(self):
        import os
        Path(ex.HEALTH).unlink();os.mkfifo(ex.HEALTH);self.assertIn('daemon_control_summary_input_available{input="health"} 0',ex.generate_metrics())
    def test_symlink_summary_is_unavailable(self):
        p=Path(ex.HEALTH);p.unlink();p.symlink_to(self.root/'missing');self.assertIn('daemon_control_summary_input_available{input="health"} 0',ex.generate_metrics())
    def test_malformed_json_refused(self):
        Path(ex.FRESHNESS).write_text('{bad');self.assertIn('daemon_monitoring_supervisor_available 0',ex.generate_metrics())
    def test_missing_summary_refused(self):Path(ex.HEALTH).unlink();self.assertIn('daemon_control_summary_input_available{input="health"} 0',ex.generate_metrics())
    def test_recent_history_is_bounded_without_erasure(self):
        p=Path(ex.EVENTS);p.parent.mkdir();raw=''.join(json.dumps({'type':'one','severity':'info'})+'\n' for _ in range(2200));p.write_text(raw);text=ex.generate_metrics();self.assertIn('daemon_control_events_total 2000',text);self.assertIn('daemon_control_event_window_truncated 1',text);self.assertEqual(p.read_text(),raw)
    def test_bad_label_values_are_bounded(self):self.assertEqual(ex.label(['untrusted']),'unknown');self.assertEqual(len(ex.label('x'*2000)),128)
    def test_legacy_execution_scope_explained(self):self.assertIn('legacy unguarded execution path',ex.generate_metrics());self.assertIn('daemon_control_execution_enabled 0',ex.generate_metrics())
    def test_fixed_pinned_runtime_complete(self):self.assertEqual(len(install.bundle()[1]),11)
    def test_service_has_readonly_sandbox(self):
        s=(BASE/'units/daemon-control-exporter.service.d/90-reader-hardening.conf').read_text();self.assertIn('ProtectSystem=strict',s);self.assertIn('RestrictAddressFamilies=AF_INET AF_UNIX',s)

if __name__=='__main__':unittest.main()
