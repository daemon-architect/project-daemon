import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(process.env.PHOENIX_REVIEW_SCRIPT||new URL('./interaction_contract.js',import.meta.url),'utf8');
const extract=name=>{const match=source.match(new RegExp('^function '+name+'\\([^\\n]+','m'));if(!match)throw Error('Missing actual interaction function');return match[0]};
function context(blocked=[],tag='BODY',selection='Caret'){
 const pane={scrollTop:550};const env={state:{pending:true,mapDragging:false},scrollY:120,document:{querySelector:q=>q.split(',').some(s=>blocked.includes(s))?{}:null,activeElement:{tagName:tag},getSelection:()=>({type:selection})},$:()=>pane,render:()=>{pane.scrollTop=0;env.scrollY=0},scrollTo:(_x,y)=>{env.scrollY=y}};
 vm.createContext(env);vm.runInContext(extract('canRender')+'\n'+extract('flushPendingRender'),env);return {env,pane};
}
test('idle pointer over workspace permits background rendering',()=>assert.equal(context(['#workspace:hover']).env.canRender(),true));
test('open menus details and dialogs remain protected',()=>{for(const selector of ['dialog[open]','details[open]','[role=menu]:not([hidden])','[aria-haspopup][aria-expanded=true]'])assert.equal(context([selector]).env.canRender(),false)});
test('controls under pointer remain stable',()=>{for(const selector of ['#workspace button:hover','#workspace a:hover','#navigation a:hover','#workspace :active'])assert.equal(context([selector]).env.canRender(),false)});
test('typing and selecting remain protected',()=>{for(const tag of ['INPUT','SELECT','TEXTAREA'])assert.equal(context([],tag).env.canRender(),false);assert.equal(context([],'BODY','Range').env.canRender(),false)});
test('map drag remains protected',()=>{const c=context();c.env.state.mapDragging=true;assert.equal(c.env.canRender(),false)});
test('deferred render preserves both scroll containers',()=>{const c=context();c.env.flushPendingRender();assert.equal(c.pane.scrollTop,550);assert.equal(c.env.scrollY,120);assert.equal(c.env.state.pending,false)});
test('open control does not consume the pending refresh',()=>{const c=context(['details[open]']);c.env.flushPendingRender();assert.equal(c.env.state.pending,true);assert.equal(c.pane.scrollTop,550)});
