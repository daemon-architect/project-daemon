#!/usr/bin/python3
"""Run exact pure modules in an existing Playwright/Chromium, with no HTTP."""
import argparse,asyncio,base64,json,pathlib
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
def url(text):return 'data:text/javascript;base64,'+base64.b64encode(text.encode()).decode()
async def main():
 p=argparse.ArgumentParser();p.add_argument('--chromium',required=True);a=p.parse_args();results=[]
 cases=[(ROOT/'providers/network-definitions/network_context.js',ROOT/'providers/network-definitions/test_network_context.mjs','./network_context.js'),(ROOT/'payload/opt/daemon/phoenix-next/web/assurance.js',ROOT/'tests/test_identity_render.mjs','./assurance.js')]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path=a.chromium,headless=True);page=await b.new_page()
  await page.route('http://**/*',lambda r:r.abort());await page.route('https://**/*',lambda r:r.abort())
  for source,test,reference in cases:
   value=await page.evaluate('async u=>(await import(u)).runTests()',url(test.read_text().replace("'"+reference+"'",json.dumps(url(source.read_text())))));assert value['passed'];results.append({'test':test.name,**value})
  await b.close()
 print(json.dumps({'passed':True,'modules':results,'scope':'Offline Chromium fixture contracts, not deployed acceptance.'}))
if __name__=='__main__':asyncio.run(main())
