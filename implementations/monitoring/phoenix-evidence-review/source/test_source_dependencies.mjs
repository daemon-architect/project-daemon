import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(process.env.PHOENIX_REVIEW_SCRIPT||new URL('./interaction_contract.js',import.meta.url),'utf8');
const body=source.match(/^function neededSources\(\)\{[\s\S]*?^\}/m)?.[0];if(!body)throw Error('Missing actual source selector');
const names=['inventory','services','coverage','security','caladanNetwork','improvements','recovery','arrakis','health','traffic','operations','plex','pki','wazuh'];
function load(atlasView,extra={}){const state={page:'topology',atlasView,...extra},endpoints=Object.fromEntries(names.map(n=>[n,n])),rolloutStages=[{sources:['recovery','arrakis','health']},{sources:['operations','traffic','plex','pki','arrakis','unregistered']}];const scope={state,endpoints,rolloutStages};vm.createContext(scope);vm.runInContext(body,scope);return [...scope.neededSources()]}
test('check view fetches every registered stage dependency',()=>{for(const key of ['recovery','arrakis','health','operations','traffic','plex','pki'])assert.ok(load('checks').includes(key))});
test('rollout view fetches every registered stage dependency',()=>{for(const key of ['recovery','arrakis','health','operations','traffic','plex','pki'])assert.ok(load('rollout').includes(key))});
test('observed map does not fetch inactive stage evidence',()=>{assert.ok(!load('observed').includes('recovery'));assert.ok(!load('observed').includes('health'))});
test('design-only view does not fetch stage evidence',()=>assert.ok(!load('design').includes('recovery')));
test('dependencies are deduplicated and registered',()=>{const keys=load('checks');assert.equal(keys.filter(x=>x==='arrakis').length,1);assert.ok(!keys.includes('unregistered'))});
test('other workspaces preserve their source scope',()=>assert.deepEqual(load('observed',{page:'assets',assetView:'security'}),['wazuh','inventory']));
test('focused source remains included',()=>assert.ok(load('observed',{selected:{kind:'source',id:'pki'}}).includes('pki')));
