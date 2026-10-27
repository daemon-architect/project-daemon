import unittest
from relayx_health_evidence import assess, CRITICAL, BONDS

def message(**overrides):
    values={p:'link-ok/1Gbps' for p in set(CRITICAL)|{p for ps in BONDS.values() for p in ps}}
    values.update(overrides)
    return 'DAEMON-RELAYX-HEALTH '+' '.join(p+'='+values[p] for p in sorted(values))+' cpu=3% free-memory=90000000 free-flash=9000000 observer-version=2 ports='+str(len(values))+' bond:bond-caladan=ether35,ether36,ether39,ether40, bond:bond-forge02=ether41,ether42,'

class HealthEvidence(unittest.TestCase):
    def test_complete_members(self):
        r=assess(message(),2);self.assertEqual(r['state'],'passed');self.assertEqual([x['reported'] for x in r['bonds']],[4,2])
    def test_lost_member_is_degraded_not_total_outage(self):
        r=assess(message(ether41='no-link/'),3);self.assertEqual(r['state'],'degraded');self.assertEqual(r['bonds'][1]['carrier_up'],1)
    def test_wrong_advertised_count(self):
        self.assertEqual(assess(message().replace('ports=14','ports=15'),2)['state'],'degraded')
    def test_missing_member(self):
        m=message().replace('ether35=link-ok/1Gbps ','').replace('ports=14','ports=13');self.assertIn(assess(m,2)['state'],['failed','degraded'])
    def test_duplicate_member(self):
        self.assertEqual(assess(message()+' ether35=link-ok/1Gbps',2)['state'],'failed')
    def test_legacy_never_passes(self):
        m=message().replace('observer-version=2 ports=14','');self.assertEqual(assess(m,2)['state'],'degraded')
    def test_bad_time(self):
        for age in [-1,720,float('nan'),float('inf'),True,None]:
            with self.subTest(age=age):self.assertEqual(assess(message(),age)['state'],'failed')
    def test_unattributed_or_empty(self):
        for m in ['',None,'OTHER '+message()]:
            self.assertEqual(assess(m,1)['state'],'failed')
    def test_physical_link_down_outside_bonds_does_not_claim_bundle_failure(self):
        self.assertEqual(assess(message(**{'sfp-sfpplus2':'no-link/'}),1)['state'],'passed')
    def test_new_bond_members_are_visible(self):
        m=message(ether43='link-ok/1Gbps').replace('bond:bond-caladan=ether35,','bond:bond-caladan=ether43,ether35,');r=assess(m,1);self.assertEqual(r['state'],'passed');self.assertEqual(r['port_count'],15);self.assertEqual(r['bonds'][0]['expected'],5)

    def test_unreported_bond_member_is_failed(self):
        self.assertEqual(assess(message().replace('bond:bond-caladan=','bond:bond-caladan=ether44,'),1)['state'],'failed')
    def test_missing_bond_metadata_is_degraded(self):
        self.assertEqual(assess(message().split(' bond:')[0],1)['state'],'degraded')

    def test_indexed_syslog_control_suffix(self):
        for suffix in ['#015','#015#012','\r\n']:
            self.assertEqual(assess(message()+suffix,1)['state'],'passed')

if __name__=='__main__':unittest.main()
