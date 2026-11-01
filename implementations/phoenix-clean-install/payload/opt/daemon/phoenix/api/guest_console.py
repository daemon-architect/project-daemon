"""Same-origin console HTTP and WebSocket forwarding; no host credentials reach browsers."""
import json, select, socket, ssl, time, urllib.request, urllib.error
import session_auth
import broker_auth
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode

def check_origin(handler, require_header=False):
    expected = handler.request_origin()
    if handler.headers.get('Origin') not in (None, expected) or (require_header and handler.headers.get('X-Phoenix-Operation') != '1'):
        raise PermissionError('Invalid request origin')

def create(handler):
    try:
        check_origin(handler, True)
        size = int(handler.headers.get('Content-Length', '0'))
        if not 2 <= size <= 4096:
            raise ValueError('Invalid console request size')
        data = json.loads(handler.rfile.read(size))
        if not isinstance(data, dict) or set(data) != {'vmid', 'name'}:
            raise ValueError('Invalid console request')
        data['client'] = handler.client_address[0]
        req = urllib.request.Request('http://127.0.0.1:9402/session', data=json.dumps(data).encode(), headers={'Content-Type': 'application/json', **broker_auth.headers('console')})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                handler.send_json(json.load(r))
        except urllib.error.HTTPError as e:
            handler.send_json(json.load(e), e.code)
    except PermissionError as e:
        handler.send_json({'error': str(e)}, 403)
    except (ValueError, OSError, urllib.error.URLError):
        handler.send_json({'error': 'Guest console unavailable'}, 400)

def route(handler):
    path = urlparse(handler.path).path
    assets = {'/assets/console-input.js': 'assets/console-input.js', '/assets/console-rfb.js': 'assets/console-rfb.js', '/assets/console-xterm.js': 'assets/console-xterm.js', '/assets/console-fit.js': 'assets/console-fit.js', '/assets/console-xterm.css': 'assets/console-xterm.css'}
    if path == '/console' or path in assets:
        filename = 'console.html' if path == '/console' else assets[path]
        body = (Path('/opt/daemon/phoenix/web') / filename).read_bytes()
        handler.send_response(200)
        handler.send_header('Content-Type', 'text/html; charset=utf-8' if path == '/console' else 'text/css; charset=utf-8' if path.endswith('.css') else 'text/javascript; charset=utf-8')
        handler.send_header('Content-Length', str(len(body)))
        handler.send_header('Cache-Control', 'no-store' if path == '/console' else 'public, max-age=3600')
        handler.send_header('X-Frame-Options', 'SAMEORIGIN')
        handler.send_header('Referrer-Policy', 'no-referrer')
        handler.end_headers()
        handler.wfile.write(body)
        return True
    if path != '/api/v1/console/socket':
        return False
    upstream = None
    upgraded = False
    try:
        check_origin(handler)
        if handler.headers.get('Upgrade', '').lower() != 'websocket':
            raise ValueError('WebSocket connection required')
        token = parse_qs(urlparse(handler.path).query).get('token', [''])[0]
        if len(token) != 43 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in token):
            raise ValueError('Invalid console session')
        upstream = socket.create_connection(('127.0.0.1', 9402), 5)
        upstream.settimeout(20)
        headers = ['GET /stream?' + urlencode({'token': token}) + ' HTTP/1.1', 'Host: 127.0.0.1:9402', 'Upgrade: websocket', 'Connection: Upgrade',
                   'X-Phoenix-Client: ' + handler.client_address[0]]
        for key in ['Sec-WebSocket-Key', 'Sec-WebSocket-Version', 'Sec-WebSocket-Protocol']:
            value = handler.headers.get(key, '')
            if not value or '\r' in value or '\n' in value:
                raise ValueError('Invalid WebSocket handshake')
            headers.append(key + ': ' + value)
        headers.append(broker_auth.HEADER + ': ' + broker_auth.credential('console'))
        upstream.sendall(('\r\n'.join(headers) + '\r\n\r\n').encode())
        response = b''
        while b'\r\n\r\n' not in response:
            chunk = upstream.recv(4096)
            if not chunk or len(response) > 16384:
                raise ValueError('Console handshake failed')
            response += chunk
        if not response.startswith(b'HTTP/1.1 101 '):
            raise ValueError('Console session expired or guest unavailable; reconnect')
        handler.wfile.flush()
        handler.connection.sendall(response)
        upgraded = True
        handler.close_connection = True
        upstream.settimeout(30)
        handler.connection.settimeout(30)
        deadline = time.monotonic() + 3605
        while time.monotonic() < deadline:
            if not session_auth.authenticated(handler.headers): return True
            pending = isinstance(handler.connection, ssl.SSLSocket) and handler.connection.pending()
            ready, _, _ = select.select([upstream, handler.connection], [], [], 0 if pending else 35)
            if pending and handler.connection not in ready: ready.append(handler.connection)
            if not ready:
                break
            for source in ready:
                data = source.recv(65536)
                if not data:
                    return True
                destination = handler.connection if source is upstream else upstream
                destination.sendall(data)
    except PermissionError as e:
        handler.send_json({'error': str(e)}, 403)
    except (ValueError, OSError) as e:
        if not upgraded:
            handler.send_json({'error': str(e) if isinstance(e, ValueError) else 'Console connection failed'}, 502)
    finally:
        if upstream:
            upstream.close()
        handler.close_connection = True
    return True
