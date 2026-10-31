import unittest
from monitoring_contracts import NAMES,TARGETS,SUPERVISION_NAME
from monitoring_metrics import metrics

def snapshot():return {'available':True,'observed_at':1000,'state':'healthy','checks':[{'name':n,'state':'healthy'} for n in sorted(NAMES)]}
class MetricsTests(unittest.TestCase):
    def text(self,value):return '\n'.join(metrics(value))
    def test_shared_registry_covers_every_producer_and_supervisor(self):
        self.assertEqual(NAMES,{x[0] for x in TARGETS}|{SUPERVISION_NAME});self.assertEqual(len(NAMES),19)
    def test_complete_snapshot_is_available(self):self.assertIn('daemon_monitoring_supervisor_available 1',self.text(snapshot()))
    def test_missing_new_source_is_not_silently_ignored(self):
        d=snapshot();d['checks']=[r for r in d['checks'] if r['name']!='services']
        self.assertIn('daemon_monitoring_supervisor_available 0',self.text(d))
    def test_duplicate_or_unknown_source_fails_closed(self):
        for extra in [snapshot()['checks'][0],{'name':'unexpected','state':'healthy'}]:
            d=snapshot();d['checks'].append(extra);self.assertIn('daemon_monitoring_supervisor_available 0',self.text(d))
    def test_findings_remain_exported_without_becoming_collector_failure(self):
        d=snapshot();row=next(r for r in d['checks'] if r['name']=='automation');row.update(state='findings',finding_count=3);text=self.text(d)
        self.assertIn('daemon_monitoring_supervisor_attention 0',text);self.assertIn('daemon_monitoring_source_findings{source="automation"} 3',text)
    def test_actual_source_attention_remains_a_failure(self):
        d=snapshot();d['checks'][0]['state']='attention';self.assertIn('daemon_monitoring_supervisor_attention 1',self.text(d))
    def test_invalid_clock_and_schema_do_not_crash_or_pass(self):
        d=snapshot();d['observed_at']=float('nan');self.assertIn('daemon_monitoring_supervisor_available 0',self.text(d))
        for value in [None,[],{'available':True,'checks':[{'name':[]}]}]:self.assertIn('daemon_monitoring_supervisor_available 0',self.text(value))
    def test_invalid_finding_count_does_not_hide_findings(self):
        d=snapshot();d['checks'][0].update(state='findings',finding_count=-1);self.assertIn('daemon_monitoring_supervisor_available 0',self.text(d))
if __name__=='__main__':unittest.main()
