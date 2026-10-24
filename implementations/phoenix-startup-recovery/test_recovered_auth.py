"""Offline behavioral checks using disposable synthetic credentials only."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import session_auth as sessions
import broker_auth as brokers

class RecoveredAuth(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.salt='11'*16;self.password='synthetic-test-only'
  self.config=self.root/'auth.json';self.config.write_text(json.dumps({'salt':self.salt,'password_hash':hashlib.pbkdf2_hmac('sha256',self.password.encode(),bytes.fromhex(self.salt),310000).hex(),'session_key':'22'*32}))
  self.patch=patch.object(sessions,'CONFIG',self.config);self.patch.start();self.addCleanup(self.patch.stop)
  sessions.SESSIONS.clear();sessions.FAILURES.clear()
 def login(self):
  return {'Cookie':sessions.login({'username':'admin','password':self.password},'synthetic-client').split(';',1)[0]}
 def test_valid_session_and_logout(self):
  h=self.login();self.assertTrue(sessions.authenticated(h));sessions.logout(h);self.assertFalse(sessions.authenticated(h))
 def test_forged_cookie_rejected(self):
  h=self.login();h['Cookie']+='0';self.assertFalse(sessions.authenticated(h))
 def test_restart_loses_session(self):
  h=self.login();sessions.SESSIONS.clear();self.assertFalse(sessions.authenticated(h))
 def test_expired_session_rejected(self):
  h=self.login()
  with patch.object(sessions.time,'time',return_value=9999999999):self.assertFalse(sessions.authenticated(h))
 def test_rate_limit(self):
  for _ in range(8):
   with self.assertRaises(PermissionError):sessions.login({'username':'admin','password':'incorrect'},'synthetic-client')
  with self.assertRaisesRegex(PermissionError,'Too many'):self.login()
 def test_broker_boundaries(self):
  (self.root/'console.token').write_text('ab'*32)
  with patch.object(brokers,'ROOT',self.root):
   self.assertTrue(brokers.authorized('console',{brokers.HEADER:'ab'*32}))
   self.assertFalse(brokers.authorized('console',{brokers.HEADER:'cd'*32}))
   self.assertFalse(brokers.authorized('terminal',{brokers.HEADER:'ab'*32}))
   with self.assertRaises(ValueError):brokers.credential('../other')
if __name__=='__main__':unittest.main()
