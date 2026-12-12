'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  closest(selector){for(let el=this;el;el=el.parentNode)if(selector==='fieldset[disabled]'&&el.tagName==='FIELDSET'&&el.disabled)return el;return null;}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/compass-division-program.js','utf8'),context);

const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import compass_division_program as M;print(json.dumps([M.general_division(i,j) for i,j in [(0,0),(4,6),(9,9)]]))"],{encoding:'utf8'}));
function mount(spec,raw='') {
  const host=new Element('div'),answer=new Element('input'),outer=new Element('fieldset'),form=new Element('form');answer.value=raw;outer.append(host,answer);form.append(outer);
  let emitted=0;form.addEventListener('input',e=>{if(e.target===answer)emitted++;});
  const dispose=context.window.ReplayCompassDivisionProgram.mount(host,spec,answer);
  const controls=new Map(all(host).filter(el=>attr(el,'data-division-program-field')).map(el=>[attr(el,'data-division-program-field'),el]));
  return {host,answer,outer,dispose,controls,get emitted(){return emitted;},get fieldset(){return all(host).find(e=>e.tagName==='FIELDSET');},
    change(key,value){const el=controls.get(key);assert(el);el.value=value;el.dispatchEvent(new UIEvent('input',{bubbles:true}));},
    reset(){all(host).find(e=>e.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
for (const task of tasks) {
  const spec=task.response,w=mount(spec),key=JSON.parse(task.answer);
  assert.equal(w.controls.size,spec.fields.length);assert.equal(w.emitted,0);assert(Object.values(JSON.parse(w.answer.value)).every(v=>v===''));
  assert(w.host.textContent.includes('произвольное целое'));assert(w.host.textContent.includes('не ограничивается числовыми'));
  for(const f of spec.fields){const el=w.controls.get(f.key);assert.equal(attr(el,'aria-label'),f.label);assert(el.required);assert.equal(el.maxLength,240);}
  for(const [k,v] of Object.entries(key))w.change(k,v);
  assert.deepEqual(JSON.parse(w.answer.value),key);assert(w.emitted>0);
  assert.equal(execFileSync('python',['-X','utf8','-B','-c',"import json,sys;from backend import compass_division_program as M;q=json.loads(sys.stdin.read());print(M.matches(q['answer'],q['response']))"],{input:JSON.stringify({answer:w.answer.value,response:spec}),encoding:'utf8'}).trim(),'True');
  const raw=w.answer.value,restored=mount(spec,raw);assert.equal(restored.answer.value,raw);
  w.change('partX','0');w.change('auxLineOp','parallel(A,B)');assert.equal(JSON.parse(w.answer.value).partX,'0');assert.equal(JSON.parse(w.answer.value).auxLineOp,'parallel(A,B)');
  restored.outer.disabled=true;restored.change('partX','999');restored.reset();assert.equal(restored.answer.value,raw);
  restored.outer.disabled=false;restored.answer.disabled=true;restored.change('partX','123');restored.reset();assert.equal(restored.answer.value,raw);
  restored.answer.disabled=false;restored.dispose();restored.dispose();restored.change('partX','77');restored.reset();assert.equal(restored.answer.value,raw);
  assert(all(restored.host).every(e=>[...e.events.values()].every(fns=>fns.size===0)));
  w.reset();assert(Object.values(JSON.parse(w.answer.value)).every(v=>v===''));w.dispose();
}
const spec=tasks[0].response;
for(const bad of [{...spec,kind:'unknown'},{...spec,fields:[]},{...spec,fields:[spec.fields[0],spec.fields[0]]},{...spec,fields:spec.fields.map((f,i)=>i?f:{...f,kind:'html'})}]){const w=mount(bad);assert(w.host.textContent.includes('Не удалось'));assert.equal(w.answer.value,'');w.dispose();}
for(const raw of ['null','[]','{broken',JSON.stringify({partX:4})]){const w=mount(spec,raw);assert(Object.values(JSON.parse(w.answer.value)).every(v=>v===''));w.dispose();}
const unfinished={...JSON.parse(tasks[0].answer),partX:'(n +',auxLineOp:'<img src=x onerror=alert(1)>'};const u=mount(spec,JSON.stringify(unfinished));assert.equal(u.controls.get('partX').value,'(n +');assert.equal(u.controls.get('auxLineOp').value,unfinished.auxLineOp);u.dispose();
const long=mount(spec);long.change('partX','n'.repeat(8300));assert.equal(all(long.host).find(e=>attr(e,'role')==='status').hidden,false);long.dispose();
console.log('compass division program widget PASS: 3 actual schemas, blank authored operations/invariants, backend acceptance, wrong/unfinished drafts, outer expiry, disabled answer, reset and disposal');
