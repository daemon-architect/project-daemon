"""Offline browser checks of recovered api.js; no production service or downloads."""
import asyncio,base64,json,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).parent
async def main():
 async with async_playwright() as p:
  options={'headless':True}
  if os.environ.get('BROWSER_EXECUTABLE'):options['executable_path']=os.environ['BROWSER_EXECUTABLE']
  browser=await p.chromium.launch(**options)
  context=await browser.new_context(offline=True)
  page=await context.new_page()
  await page.route("**/*", lambda route: route.fulfill(status=200,content_type="text/html",body="<!doctype html><title>Offline test</title>"))
  await page.goto("https://phoenix.example.invalid/")
  code=base64.b64encode((ROOT/'api.js').read_bytes()).decode()
  results=await page.evaluate('''async code=>{
   const m=await import('data:text/javascript;base64,'+code);const results=[];
   const check=(name,fn)=>{try{fn();results.push({name,result:'PASS'})}catch(e){results.push({name,result:'FAIL',error:String(e)})}};
   const assert=(value)=>{if(!value)throw Error('assertion failed')};
   const fail=async(name,fn,match)=>{try{await fn();results.push({name,result:'FAIL',error:'expected rejection'})}catch(e){results.push({name,result:match(e)?'PASS':'FAIL'})}};
   const savedFetch=globalThis.fetch,savedSet=globalThis.setTimeout,savedClear=globalThis.clearTimeout;
   try{
    let request;globalThis.fetch=async(url,options)=>{request={url,options};return new Response(JSON.stringify({ok:true}),{status:200})};
    const value=await m.request('health');check('same-origin request and JSON result',()=>assert(value.ok&&request.url==='/api/v1/health'&&request.options.credentials==='same-origin'));
    globalThis.fetch=async()=>new Response('{}',{status:401});
    await fail('API 401 expires session',()=>m.request('health'),e=>e instanceof m.SessionExpired);
    await fail('login 401 is not session expiry',()=>m.request('login'),e=>!(e instanceof m.SessionExpired)&&e.message.includes('Incorrect'));
    globalThis.fetch=async()=>new Response(JSON.stringify({error:'Too many attempts. Try again in five minutes.'}),{status:401});
    await fail('login rate limit explained',()=>m.request('login'),e=>e.message.includes('Wait five minutes'));
    globalThis.fetch=async()=>new Response(JSON.stringify({error:'Controlled rejection'}),{status:409});
    await fail('bounded operation error preserved',()=>m.request('operations',{method:'POST'}),e=>e.message==='Controlled rejection');
    await fail('generic errors do not expose response body',()=>m.request('health'),e=>e.message==='Source unavailable (409)');
    globalThis.fetch=async()=>{throw new TypeError('synthetic network failure')};
    await fail('network failure explains connection and trust',()=>m.request('health'),e=>e.message.includes('certificate trust'));
    let timeoutMs;globalThis.setTimeout=(fn,ms)=>{timeoutMs=ms;fn();return 1};globalThis.clearTimeout=()=>{};
    globalThis.fetch=async(url,opts)=>{if(opts.signal.aborted)throw new DOMException('aborted','AbortError');return new Response('{}')};
    await fail('owned timeout reported',()=>m.request('health'),e=>e.message.includes('timed out'));
    check('owned deadline is fifteen seconds',()=>assert(timeoutMs===15000));
    let timerUsed=false;globalThis.setTimeout=()=>{timerUsed=true;return 1};const signal=new AbortController().signal;
    await m.request('health',{signal});check('caller signal owns cancellation deadline',()=>assert(!timerUsed));
    check('explicit unavailable overrides recent timestamp',()=>assert(m.freshness({available:false,observed_at:Date.now()/1000}).label==='Unavailable'));
    check('missing timestamp is unverified',()=>assert(m.freshness({}).label==='Unverified'));
    check('old timestamp is stale',()=>assert(m.freshness({observed_at:Date.now()/1000-601}).label==='Stale'));
    check('millisecond timestamp recognized',()=>assert(m.freshness({observed_at:Date.now()}).label==='Current'));
    check('future timestamp clamps age',()=>assert(m.freshness({observed_at:Date.now()/1000+600}).age===0));
    check('unsafe URL schemes rejected',()=>assert(m.safeURL('javascript:alert(1)')===null&&m.safeURL('//example.invalid/')===null));
    check('HTTP and HTTPS allowed by URL helper',()=>assert(m.safeURL('http://example.invalid/')==='http://example.invalid/'&&m.safeURL('https://example.invalid/')==='https://example.invalid/'));
   }finally{globalThis.fetch=savedFetch;globalThis.setTimeout=savedSet;globalThis.clearTimeout=savedClear}
   return results;
  }''',code)
  await browser.close()
 print(json.dumps({'tests':len(results),'result':'PASS' if all(x['result']=='PASS' for x in results) else 'FAIL','checks':results,'network':'browser context offline; fetch stubbed','production_changed':False},indent=2))
 if not all(x['result']=='PASS' for x in results):raise SystemExit(1)
asyncio.run(main())
