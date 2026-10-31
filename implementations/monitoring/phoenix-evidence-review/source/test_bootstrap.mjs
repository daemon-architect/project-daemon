import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(process.env.PHOENIX_REVIEW_SCRIPT||new URL('./interaction_contract.js',import.meta.url),'utf8');
const fn=source.match(/^function syncPageStatus\(\)\{[\s\S]*?^\}/m)?.[0];if(!fn)throw Error('Missing actual status renderer');
test('signed-out startup does not access later module bindings',()=>{
 const element={textContent:'',dataset:{}};const scope={$:()=>element,pageDataStatus:v=>({label:v.signedIn?'Loaded':'Protected workspace',kind:'unknown'})};vm.createContext(scope);
 vm.runInContext("let state={signedIn:false};"+fn+";syncPageStatus();const fetchedAt=new Map();const PHOENIX_UI_VERSION='R_TEST';",scope);assert.equal(element.textContent,'Protected workspace');
});
test('signed-in status uses initialized scoped sources',()=>{
 const element={textContent:'',dataset:{}};let input;const scope={$:()=>element,pageDataStatus:v=>{input=v;return {label:'Loaded',kind:'good'}},neededSources:()=>['active']};vm.createContext(scope);
 vm.runInContext("let state={signedIn:true,failures:new Set()};const fetchedAt=new Map([['active',1]]);const PHOENIX_UI_VERSION='R_TEST';"+fn+";syncPageStatus();",scope);assert.equal(element.textContent,'Loaded');assert.equal(input.loaded[0],'active');
});
