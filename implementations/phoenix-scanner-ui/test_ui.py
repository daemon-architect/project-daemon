"""Offline scanner UI acceptance. Synthetic data; no production scans or downloads."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).parent
async def main():
 checks=[];posts=[];errors=[]
 async with async_playwright() as p:
  opts={'headless':True}
  if os.environ.get('BROWSER_EXECUTABLE'):opts['executable_path']=os.environ['BROWSER_EXECUTABLE']
  browser=await p.chromium.launch(**opts);context=await browser.new_context(offline=True,viewport={'width':1440,'height':900})
  profile={'ports':{'label':'Common ports','description':'Fixture'},'services':{'label':'Services'},'vulnerabilities':{'label':'Fixed checks'},'tls-vulnerabilities':{'label':'TLS'},'artifact-vulnerabilities':{'label':'Artifact'}}
  job={'id':'a'*32,'state':'completed','request':{'profile':'ports','target':'fixture'},'requested_at':2000000000,'hosts':[],'interpretation':'Synthetic result','execution':{'launched':True,'command':'nmap --fixture <unsafe>'}}
  model={'fresh':True,'origin':'Synthetic offline origin','limits':'No live scans','profiles':profile,'targets':[{'id':'fixture','name':'Fixture host','address':'192.0.2.10','network':'e','environment':'enterprise','enabled':True}],'networks':[{'id':'e','name':'Fixture network','environment':'enterprise','enabled':True}],'services':[],'artifacts':[],'jobs':[job],'maintenance':{}}
  async def route(r):
   url=r.request.url
   if r.request.method=='POST':posts.append(url);await r.fulfill(status=403,json={'error':'No operations allowed in this test'});return
   if '/api/v1/tools/results/' in url:await r.fulfill(json=job)
   elif '/api/v1/tools' in url:await r.fulfill(json=model)
   elif url.endswith('/tools/'):await r.fulfill(content_type='text/html',body=(ROOT/'index.html').read_text())
   else:await r.fulfill(status=404,body='')
  await context.route('**/*',route);page=await context.new_page();page.on('pageerror',lambda e:errors.append(type(e).__name__))
  await page.goto('https://phoenix.example.invalid/tools/');await page.wait_for_selector('[data-open]')
  assert await page.locator('#run').is_disabled();checks.append('no selection disables execution')
  await page.locator('#choose-machines').click();await page.locator('.machine-row input').check();await page.locator('#apply-machines').click()
  assert await page.locator('#run').is_enabled();checks.append('selected registered fixture enables control')
  selected=await page.locator('#selected-summary').inner_text()
  await page.locator('[data-open]').click();await page.wait_for_function("document.getElementById('detail').open");assert await page.locator('#detail').evaluate('(e)=>e.open');checks.append('evidence opens modal')
  assert await page.locator('#detail').get_attribute('aria-labelledby')=='detail-title';checks.append('dialog has accessible heading')
  assert await page.locator('#detail pre').inner_text()=='nmap --fixture <unsafe>';assert await page.locator('#detail unsafe').count()==0;checks.append('recorded command escaped')
  await page.keyboard.press('Escape');assert not await page.locator('#detail').evaluate('(e)=>e.open');checks.append('Escape dismisses evidence')
  assert await page.locator('#selected-summary').inner_text()==selected;checks.append('selection survives dismissal')
  await page.locator('[data-open]').click();await page.wait_for_function("document.getElementById('detail').open");await page.locator('#close-detail').click();assert not await page.locator('#detail').evaluate('(e)=>e.open');checks.append('close button dismisses evidence')
  await page.locator('[data-open]').click();await page.wait_for_function("document.getElementById('detail').open");await page.mouse.click(1,1);await page.wait_for_timeout(100);assert not await page.locator('#detail').evaluate('(e)=>e.open');checks.append('backdrop dismisses evidence')
  await page.set_viewport_size({'width':390,'height':844});await page.locator('[data-open]').click()
  assert await page.locator('#detail').evaluate('(e)=>{const r=e.getBoundingClientRect();return r.width<=innerWidth && r.height<=innerHeight}');checks.append('mobile dialog fits viewport')
  assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth');checks.append('mobile page has no horizontal overflow')
  await page.locator('#close-detail').click();await page.evaluate('refresh()');assert await page.locator('#selected-summary').inner_text()==selected;checks.append('refresh preserves selection')
  assert not posts;checks.append('viewing and dismissal submit no operations')
  assert not errors;checks.append('no JavaScript errors')
  await browser.close()
 print(json.dumps({'tests':len(checks),'result':'PASS','checks':checks,'network':'offline synthetic routes','production_changed':False},indent=2))
asyncio.run(main())
