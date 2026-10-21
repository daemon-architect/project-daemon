import unittest
from activity import windows,correlate
class ActivityTests(unittest.TestCase):
 def row(self,start,rate=400e6):return {'start':start,'at':start+60,'seconds':60,'download_bps':rate,'upload_bps':1e6,'download_bytes':rate*60/8,'upload_bytes':7500000}
 def test_merge_and_threshold(self):
  w=windows([self.row(0),self.row(60),self.row(120,2e6),self.row(400)])
  self.assertEqual(len(w),2);self.assertEqual(w[0]['end'],120)
 def test_no_short_sample(self):
  r=self.row(0);r['seconds']=5;self.assertEqual(windows([r]),[])
 def test_matching_identifier_required(self):
  e=windows([self.row(100)])[0];d={'history':[{'job':'one','completed':170,'download_seconds':60,'bytes':2e9,'status':'Completed'}]}
  m={'events':[{'job':'other','app':'radarr','event':'grab','at':100}]}
  self.assertEqual(correlate(e,d,m)['attribution'],'Unexplained')
 def test_match_is_not_exact_wan_proof(self):
  e=windows([self.row(100)])[0];d={'history':[{'job':'one','completed':170,'download_seconds':60,'bytes':2e9,'status':'Completed'}]}
  m={'events':[{'job':'one','app':'radarr','event':'grab','at':100,'source':'RSS feed'},{'job':'one','app':'radarr','event':'import','at':190}]}
  r=correlate(e,d,m);self.assertEqual(r['attribution'],'Likely media download');self.assertEqual(r['matches'][0]['imported_at'],190)
 def test_old_job_is_not_cause(self):
  e=windows([self.row(1000)])[0];d={'history':[{'job':'one','completed':170,'download_seconds':60}]}
  self.assertFalse(correlate(e,d,{'events':[]})['matches'])
 def test_upload_not_explained_by_download(self):
  e=windows([self.row(100)])[0];e['upload_bytes']=1e12
  d={'history':[{'job':'one','completed':170,'download_seconds':60,'bytes':2e9,'status':'Completed'}]}
  m={'events':[{'job':'one','app':'radarr','event':'grab','at':100,'source':'RSS feed'}]}
  self.assertEqual(correlate(e,d,m)['attribution'],'Unexplained')
if __name__=='__main__':unittest.main()
