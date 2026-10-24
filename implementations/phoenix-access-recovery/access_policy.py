"""Recovered Handler.access excerpt; site addresses replaced with documentation values.
Not a standalone server. Offline harness supplies handler, sessions and TLS identity.
"""
import ssl,json
from urllib.parse import urlparse,quote
import session_auth
NEXT_UI_FILES={}
def access(self, mutation=False):
        path = urlparse(self.path).path
        secure = isinstance(self.connection, ssl.SSLSocket)
        internal = self.client_address[0] in ('127.0.0.1', '::1')
        try:
            host = urlparse('//'+self.headers.get('Host', '')).hostname
            allowed = {'192.0.2.20', '127.0.0.1', 'localhost', 'phoenix', 'phoenix.example.invalid', 'ctrl-01', 'ctrl-01.example.invalid', 'daemon-ctrl-01', 'daemon-ctrl-01.example.invalid'}
            if host not in allowed: raise ValueError()
        except ValueError:
            self.send_json({'error':'Unrecognized Phoenix address'}, 421)
            return False
        if not secure:
            if not mutation and internal and path.startswith('/api/') and not path.startswith('/api/v1/console/'):
                return True
            if mutation:
                self.send_json({'error':'HTTPS is required'}, 403)
            else:
                self.send_response(308)
                self.send_header('Location', 'https://'+self.headers.get('Host')+self.path)
                self.send_header('Content-Length', '0')
                self.end_headers()
            return False
        if mutation:
            if self.headers.get('X-Phoenix-Operation') != '1' or self.headers.get('Origin') not in (None, self.request_origin()):
                self.send_json({'error':'Invalid request origin'}, 403)
                return False
            if path in ('/api/v1/login','/api/v1/logout'):
                try:
                    if path.endswith('/logout'):
                        signed = session_auth.authenticated(self.headers)
                        cookie = session_auth.logout(self.headers)
                        if signed: self.security_event('logout','success','Phoenix operator admin signed out; this session is revoked.')
                    else:
                        size = int(self.headers.get('Content-Length', '0'))
                        if not 2 <= size <= 2048: raise ValueError('Invalid login size')
                        cookie = session_auth.login(json.loads(self.rfile.read(size)), self.client_address[0])
                        self.security_event('login','success','Phoenix operator admin signed in over HTTPS.')
                    self.send_json({'authenticated':path.endswith('/login'),'username':'admin' if path.endswith('/login') else None}, cookie=cookie)
                except PermissionError as exc:
                    self.security_event('login','failure','Phoenix sign-in rejected: incorrect credentials or login rate limit.')
                    self.send_json({'error':str(exc)}, 401)
                except (ValueError, TypeError) as exc:
                    self.send_json({'error':'Invalid login request'}, 400)
                return False
        elif path == '/api/v1/session':
            active = session_auth.authenticated(self.headers)
            self.send_json({'authenticated':active,'username':'admin' if active else None})
            return False
        public = not mutation and (path in ('/', '/index.html', '/next', '/legacy', '/legacy/', '/legacy.html') or path in NEXT_UI_FILES or path.startswith('/assets/'))
        if not public and not session_auth.authenticated(self.headers):
            if path in ('/console','/terminal','/legacy'):
                self.send_response(303)
                self.send_header('Location','/?return='+quote(self.path,safe=''))
                self.send_header('Content-Length','0')
                self.end_headers()
            else:
                self.send_json({'error':'Sign in to Phoenix to continue'}, 401)
            return False
        return True
