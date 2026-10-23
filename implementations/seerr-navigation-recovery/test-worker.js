const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[2], 'utf8');
async function scenario(preloadFails, preloadValue, fetchFails) {
  const handlers = {}; let fetched = 0;
  const context = {
    self: {addEventListener: (name, fn) => handlers[name] = fn},
    console: {log() {}},
    fetch: async () => {fetched++; if(fetchFails) throw Error('network unavailable'); return 'network';},
    caches: {open: async () => ({match: async () => 'offline'})}
  };
  vm.runInNewContext(source, context);
  let response;
  handlers.fetch({request: {mode: 'navigate'},
    preloadResponse: preloadFails ? Promise.reject(Error('preload cancelled')) : Promise.resolve(preloadValue),
    respondWith: p => response = p});
  return {result: await response, fetched};
}
(async () => {
  assert.deepStrictEqual(await scenario(true, null, false), {result:'network',fetched:1});
  assert.deepStrictEqual(await scenario(false, 'preload', false), {result:'preload',fetched:0});
  assert.deepStrictEqual(await scenario(false, null, false), {result:'network',fetched:1});
  assert.deepStrictEqual(await scenario(true, null, true), {result:'offline',fetched:1});
  console.log(JSON.stringify({passed:4}));
})().catch(() => {console.error('Service-worker regression test failed');process.exit(1);});
