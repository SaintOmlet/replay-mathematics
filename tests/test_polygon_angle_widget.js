'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{spawnSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false,cancelBubble:false},options);}stopPropagation(){this.cancelBubble=true;}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this.value='';this._text='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(v){this._text=String(v);this.replaceChildren();}get textContent(){return this._text+this.children.map(v=>v.textContent).join(' ');}
  setAttribute(k,v){this.attributes.set(k,String(v));}
  addEventListener(t,f){if(!this.events.has(t))this.events.set(t,new Set());this.events.get(t).add(f);}
  removeEventListener(t,f){this.events.get(t)?.delete(f);}
  dispatchEvent(e){e.target??=this;[...(this.events.get(e.type)||[])].forEach(f=>f(e));if(e.bubbles&&!e.cancelBubble)this.parentNode?.dispatchEvent(e);}
}
const all=n=>n.children.flatMap(v=>[v,...all(v)]),attr=(n,k)=>n.attributes.get(k);
const context={window:{},Intl,Event:UIEvent,document:{createElement:t=>new Element(t),createElementNS:(_,t)=>new Element(t)}};vm.createContext(context);
for(const name of ['function-exercise','polygon-angle-proof'])vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context);
const fixture=spawnSync('python',['-X','utf8','-B','-c','import json;from backend.polygon_angle_stage4 import concave_notch;print(json.dumps([concave_notch(0,j) for j in (0,1)]))'],{encoding:'utf8'});assert.equal(fixture.status,0,fixture.stderr);
const tasks=JSON.parse(fixture.stdout);
function mount(task,draft=''){
 const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.type='hidden';answer.value=draft;form.append(host,answer);const emitted=[];form.addEventListener('input',e=>emitted.push(e.target));
 const dispose=context.window.ReplayPolygonAngleProof.mount(host,task.response,answer);
 return {host,answer,dispose,emitted,get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},node(key){return all(host).find(n=>attr(n,'data-polygon-angle')===key);},proof(key){return all(host).find(n=>attr(n,'data-function-field')===key);},set(node,value){node.value=value;node.dispatchEvent(new UIEvent(node.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(n=>n.tagName==='BUTTON'&&n.textContent==='Очистить разбиение и общий вывод').dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
 const w=mount(task),sample=JSON.parse(task.answer);assert.equal(w.emitted.length,0);const blank=JSON.parse(w.answer.value);assert.equal(blank.triangles,'');assert.equal(blank.turns,'');assert(Object.values(blank.proof).every(v=>v===''));
 assert(w.host.textContent.includes('невыпукл')||w.host.textContent.includes('каждой')||w.host.textContent.includes('КАЖДОЙ'));
 w.set(w.node('triangles'),sample.triangles);w.set(w.node('turns'),sample.turns);for(const [key,value] of Object.entries(sample.proof))w.set(w.proof(key),value);
 assert.deepEqual(JSON.parse(w.answer.value),sample);assert(w.emitted.includes(w.answer)&&w.emitted.filter(n=>n.type==='hidden').every(n=>n===w.answer),'Only the whole hidden answer emits to the real form; nested proof proxy stays private');
 assert(all(w.host).some(n=>attr(n,'data-polygon-angle-triangle')!==undefined));
 const restored=mount(task,w.answer.value);assert.equal(restored.answer.value,w.answer.value);assert.equal(restored.node('triangles').value,sample.triangles);
 w.set(w.node('triangles'),'1,1,1');assert.equal(JSON.parse(w.answer.value).triangles,'1,1,1');assert(!all(w.host).some(n=>attr(n,'data-polygon-angle-triangle')!==undefined),'Invalid own triangles are never repaired into a correct preview');
 restored.fieldset.disabled=true;const before=restored.answer.value;restored.set(restored.node('turns'),'+');restored.set(restored.proof('edges'),'0');restored.reset();assert.equal(restored.answer.value,before);restored.fieldset.disabled=false;
 restored.dispose();restored.set(restored.node('triangles'),'1,2,3');assert.equal(restored.answer.value,before);
 w.reset();const empty=JSON.parse(w.answer.value);assert.equal(empty.triangles,'');assert.equal(empty.turns,'');assert(Object.values(empty.proof).every(v=>v===''));w.dispose();
}
const broken=mount({response:{...tasks[0].response,source:[[Infinity,0],[1,0],[0,1]]}});assert(broken.host.textContent.includes('Не удалось'));broken.dispose();
console.log('Polygon angle widget: actual CW/CCW concave schemas, authored triangulation/turns/universal proof, no proxy event leaks, preview, drafts, reset, expiry and cleanup passed');
