import asyncio,http.server,threading,pathlib,os,json,time,hashlib
from playwright.async_api import async_playwright
D=pathlib.Path(__file__).parent;P=D;old=(D/'fixtures/legacy-root-worker.js').read_bytes();scoped=(D/'fixtures/legacy-requests-worker.js').read_bytes().replace(b"const CACHE_NAME = 'offline';",b"const CACHE_NAME = 'seerr-offline-requests-v6';").replace(b'/offline.html',b'/requests/offline.html');phase={'retire':False}
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  path=self.path.split('?',1)[0];kind='text/html';body=b'<html>Fixture document</html>'
  if path=='/sw.js':body=(P/'retire-root-sw.js').read_bytes() if phase['retire'] else old;kind='application/javascript'
  elif path=='/requests/sw.js':body=scoped;kind='application/javascript'
  elif path in ['/offline.html','/requests/offline.html']:body=b'<html>You are offline</html>'
  elif path=='/prowlarr/':body=b'<html>Prowlarr fixture <input type="password"></html>'
  elif path=='/media-recovery/':body=(P/'recovery.html').read_bytes()
  elif path in ['/media-recovery/recover.js','/media-recovery/recover.css']:
   body=(P/path.rsplit('/',1)[1]).read_bytes();kind='application/javascript' if path.endswith('.js') else 'text/css'
  self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
async def main():
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url='http://127.0.0.1:'+str(server.server_port);checks=[]
 try:
  async with async_playwright() as p:
   browser=await p.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE') or None,headless=True);ctx=await browser.new_context();page=await ctx.new_page();await page.goto(url+'/fixture');await page.evaluate("async()=>{await navigator.serviceWorker.register('/sw.js');await navigator.serviceWorker.ready;}");await page.reload();await ctx.set_offline(True);await page.goto(url+'/prowlarr/');assert 'You are offline' in await page.locator('body').inner_text();checks.append('Actual old root worker reproduces misleading offline fallback on another app')
   await ctx.set_offline(False);await page.evaluate("async()=>{const r=await navigator.serviceWorker.register('/requests/sw.js');if(r.installing)await new Promise(resolve=>r.installing.addEventListener('statechange',function(){if(this.state==='activated')resolve()}));await caches.open('unrelated-fixture-cache');}");phase['retire']=True;await page.evaluate("async()=>{const r=await navigator.serviceWorker.getRegistration('/');await r.update();}");await page.wait_for_function("navigator.serviceWorker.getRegistrations().then(rs=>!rs.some(r=>new URL(r.scope).pathname==='/'))");checks.append('Replacement retires only the root registration')
   state=await page.evaluate("async()=>({scopes:(await navigator.serviceWorker.getRegistrations()).map(r=>new URL(r.scope).pathname),caches:await caches.keys()})");assert '/requests/' in state['scopes'] and 'unrelated-fixture-cache' in state['caches'] and 'offline' in state['caches'];checks.append('Scoped Seerr registration and unrelated/legacy caches remain intact')
   await page.goto(url+'/prowlarr/');assert await page.locator('input[type=password]').is_visible();checks.append('Other application navigates normally after root retirement')
   await ctx.set_offline(True);await page.goto(url+'/requests/');assert 'You are offline' in await page.locator('body').inner_text();checks.append('Scoped Seerr offline support remains functional');await ctx.close()
   # Independently verify the one-click recovery from a fresh old registration.
   phase['retire']=False;ctx=await browser.new_context();page=await ctx.new_page();await page.goto(url+'/fixture');await page.evaluate("async()=>{await navigator.serviceWorker.register('/sw.js');await navigator.serviceWorker.ready;}");await page.reload();phase['retire']=True;await page.goto(url+'/media-recovery/');await page.wait_for_url(url+'/prowlarr/');assert await page.locator('input[type=password]').is_visible();checks.append('Recovery link replaces a legacy-controlled page with the application without clearing data');await ctx.close();await browser.close()
 finally:server.shutdown();server.server_close()
 out={'observed_at':time.time(),'passed':True,'checks':checks,'retirement_source_sha256':hashlib.sha256((P/'retire-root-sw.js').read_bytes()).hexdigest(),'scope':'Actual isolated Chromium service-worker lifecycle on loopback, using the captured deployed old worker and reviewed replacement; document HTML is a fixture. No production client session, cookies, action or screenshot is used.'};print(json.dumps(out))
asyncio.run(main())
