#!/usr/bin/env python3
"""Loopback-only, guest-scoped RFB sessions over the existing Forge SSH identity."""
import asyncio, contextlib, json, secrets, shlex, time
from aiohttp import web, WSMsgType
import broker_auth
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=5', 'root@192.168.80.10']
SERIAL_PROGRAM = "import os,select,socket,sys\ns=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)\ns.connect(SOCKET_PATH)\nsys.stdout.buffer.write(b'PHOENIX-SERIAL\\n');sys.stdout.buffer.flush()\nwhile True:\n ready,_,_=select.select([s,sys.stdin],[],[])\n for source in ready:\n  data=s.recv(65536) if source is s else os.read(sys.stdin.fileno(),65536)\n  if not data:sys.exit(0)\n  if source is s:sys.stdout.buffer.write(data);sys.stdout.buffer.flush()\n  else:s.sendall(data)\n"
sessions = {}
active = 0


def console_node_ssh(node):
    import pathlib
    import re
    mapping = json.loads(pathlib.Path('/etc/daemon/phoenix-console-nodes.json').read_text())
    if node not in ('forge-01',) or node not in mapping:
        raise ValueError('Console host is not accepted')
    destination = mapping[node]
    if not isinstance(destination, str) or not re.fullmatch(r'root@[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}', destination):
        raise ValueError('Invalid console host configuration')
    return SSH[:-1] + [destination]

async def target(vmid, name):
    if type(vmid) is not int or not 100 <= vmid <= 999999 or (not isinstance(name, str)):
        raise ValueError('Invalid guest identity')
    p = await asyncio.create_subprocess_exec(*SSH, 'pvesh get /cluster/resources --type vm --output-format json', stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        out, _ = await asyncio.wait_for(p.communicate(), 12)
    finally:
        if p.returncode is None:
            p.kill()
            await p.wait()
    if p.returncode:
        raise ValueError('Forge console transport unavailable')
    matches = [g for g in json.loads(out) if g.get('vmid') == vmid and g.get('name') == name and (g.get('type') == 'qemu') and (g.get('status') == 'running') and (not g.get('template'))]
    if len(matches) != 1:
        raise ValueError('Guest is stopped, a template, or its identity changed')
    node = matches[0].get('node')
    console_node_ssh(node)
    config_proc = await asyncio.create_subprocess_exec(*SSH, 'pvesh get /nodes/' + node + '/qemu/' + str(vmid) + '/config --output-format json', stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        config_out, _ = await asyncio.wait_for(config_proc.communicate(), 12)
    finally:
        if config_proc.returncode is None:
            config_proc.kill()
            await config_proc.wait()
    if config_proc.returncode:
        raise ValueError('Guest console configuration unavailable')
    config = json.loads(config_out)
    display = str(config.get('vga', 'std')).split(',')[0]
    if display in ('serial0', 'serial1', 'serial2', 'serial3'):
        if config.get(display) != 'socket':
            raise ValueError('Guest serial console is not configured')
        return {'mode': 'serial', 'iface': display, 'node': node}
    return {'mode': 'graphical', 'node': node}

async def create(request):
    if request.remote != '127.0.0.1' or not broker_auth.authorized('console', request.headers):
        raise web.HTTPForbidden()
    try:
        data = await request.json()
        if not isinstance(data, dict) or set(data) != {'vmid', 'name', 'client'} or not isinstance(data['client'], str):
            raise ValueError('Invalid console request')
        now = time.monotonic()
        for token in list(sessions):
            if sessions[token]['expires'] < now:
                del sessions[token]
        if len(sessions) >= 32 or active >= 8:
            raise ValueError('Console sessions busy; close an unused console and retry')
        console = await target(data['vmid'], data['name'])
        token = secrets.token_urlsafe(32)
        password = secrets.token_urlsafe(24)
        sessions[token] = dict(data, **console, password=password, expires=time.monotonic() + 60)
        return web.json_response({'token': token, 'password': password, 'name': data['name'], 'expires_in': 60, 'mode': console['mode']}, headers={'Cache-Control': 'no-store'})
    except (ValueError, KeyError, OSError, asyncio.TimeoutError) as e:
        return web.json_response({'error': str(e) if isinstance(e, ValueError) else 'Console transport unavailable'}, status=400)

async def stream(request):
    global active
    if request.remote != '127.0.0.1' or not broker_auth.authorized('console', request.headers):
        raise web.HTTPForbidden()
    token = request.query.get('token', '')
    session = sessions.get(token)
    if not session or session['expires'] < time.monotonic() or session['client'] != request.headers.get('X-Phoenix-Client'):
        raise web.HTTPForbidden(text='Console session expired or invalid')
    if active >= 8:
        raise web.HTTPServiceUnavailable(text='Console sessions busy')
    del sessions[token]
    active += 1
    proc = None
    tasks = []
    ws = web.WebSocketResponse(heartbeat=30, max_msg_size=1048576, compress=False, protocols=('binary',))
    try:
        console = await target(session['vmid'], session['name'])
        if console != {k: session[k] for k in console}:
            raise ValueError('Guest console configuration changed')
        if session['mode'] == 'serial':
            socket_path = '/var/run/qemu-server/' + str(session['vmid']) + '.' + session['iface']
            program = SERIAL_PROGRAM.replace('SOCKET_PATH', repr(socket_path))
            command = shlex.join(['python3', '-u', '-c', program])
        else:
            command = shlex.join(['env', 'LC_PVE_TICKET=' + session['password'], 'qm', 'vncproxy', str(session['vmid'])])
        proc = await asyncio.create_subprocess_exec(*console_node_ssh(session['node']), command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        greeting = await asyncio.wait_for(proc.stdout.readexactly(15 if session['mode'] == 'serial' else 12), 12)
        if session['mode'] == 'serial':
            if greeting != b'PHOENIX-SERIAL\n':
                raise ValueError('Guest serial console unavailable')
        elif not greeting.startswith(b'RFB '):
            raise ValueError('Guest console is unavailable')
        await ws.prepare(request)
        if session['mode'] != 'serial':
            await ws.send_bytes(greeting)

        async def receive():
            async for message in ws:
                if message.type == WSMsgType.BINARY:
                    proc.stdin.write(message.data)
                    await proc.stdin.drain()
                elif message.type == WSMsgType.TEXT:
                    await ws.close(code=1003, message=b'Binary console traffic required')
                    break
                elif message.type == WSMsgType.ERROR:
                    break

        async def send():
            while True:
                chunk = await proc.stdout.read(65536)
                if not chunk:
                    break
                await ws.send_bytes(chunk)
        tasks = [asyncio.create_task(receive()), asyncio.create_task(send())]
        await asyncio.wait(tasks, timeout=3600, return_when=asyncio.FIRST_COMPLETED)
    except (ValueError, OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
        if not ws.prepared:
            return web.Response(status=502, text='Guest console unavailable; reconnect to retry')
    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if ws.prepared:
            with contextlib.suppress(Exception):
                await ws.close()
        if proc and proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 3)
            except asyncio.TimeoutError:
                with contextlib.suppress(ProcessLookupError):
                    proc.kill()
                await proc.wait()
        active -= 1
    return ws

app = web.Application(client_max_size=4096)
app.router.add_post('/session', create)
app.router.add_get('/stream', stream)
if __name__ == '__main__':
    web.run_app(app, host='127.0.0.1', port=9402, access_log=None, print=None)
