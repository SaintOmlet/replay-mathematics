'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/regular-polygon-proof.js','utf8'),context);
const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import regular_polygon_proof_stage4 as M;print(json.dumps([M.whole_system(i,j) for i,j in [(0,0),(4,6),(9,9)]]))"],{encoding:'utf8'}));
function mount(source,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayRegularPolygonProof.mount(host,source,answer);
  const controls=new Map(all(host).filter(node=>attr(node,'data-regular-polygon-proof-field')).map(node=>[attr(node,'data-regular-polygon-proof-field'),node]));
  return {host,answer,updates,dispose,controls,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=controls.get(key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
  const spec=task.response,widget=mount(spec),answer=JSON.parse(task.answer);
  assert.equal(widget.controls.size,44);assert.equal(widget.updates.length,0);
  assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''),'A proof starts blank, without revealing center coordinates');
  assert(widget.host.textContent.includes('n — произвольное целое≥3'));assert(widget.host.textContent.includes('центр и окружности ещё не даны'));
  assert.equal(all(widget.host).filter(node=>node.tagName==='H3').length,6,'The full derivation has six readable stages');
  for(const f of spec.fields){const input=widget.controls.get(f.key);assert.equal(attr(input,'aria-label'),f.label);assert(input.required);if(f.kind==='expression')assert.equal(input.maxLength,160);}
  Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);
  assert(widget.answer.value.length>512);assert(widget.updates.some(event=>event.target===widget.answer),'Serialized proof reaches draft persistence');
  const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
  widget.change('centerX','0');widget.change('definition','cyclic_first');assert.equal(JSON.parse(widget.answer.value).centerX,'0');assert.equal(JSON.parse(widget.answer.value).definition,'cyclic_first','Wrong or circular input is preserved for server grading');
  restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('centerX','99');restored.reset();assert.equal(restored.answer.value,expired);
  restored.fieldset.disabled=false;restored.dispose();restored.dispose();restored.change('centerX','100');restored.reset();assert.equal(restored.answer.value,expired);
  assert(all(restored.host).every(node=>[...node.events.values()].every(listeners=>listeners.size===0)));
  widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();
}
const spec=tasks[0].response;
for(const source of [{...spec,kind:'unknown'}, {...spec,given:{...spec.given,domain:'integer_n_ge2'}}, {...spec,given:{...spec.given,p:true}}, {...spec,given:{...spec.given,q:11}}, {...spec,fields:spec.fields.slice(1)}, {...spec,fields:[spec.fields[0],...spec.fields.slice(0,-1)]}, {...spec,fields:spec.fields.map((f,i)=>i?f:{...f,options:[]})}]){
  const broken=mount(source);assert(broken.host.textContent.includes('Не удалось открыть'));assert.equal(broken.answer.value,'');broken.dispose();
}
for(const draft of ['not json','[]','null','{}',JSON.stringify(Object.fromEntries(spec.fields.map(f=>[f.key,4])))]){
  const broken=mount(spec,draft);assert(Object.values(JSON.parse(broken.answer.value)).every(value=>value===''));broken.dispose();
}
const invalidChoice=JSON.parse(tasks[0].answer);invalidChoice.definition='untrusted';const draft=mount(spec,JSON.stringify(invalidChoice));assert.equal(JSON.parse(draft.answer.value).definition,'');draft.dispose();
const long=mount(spec);long.change('centerX','a'.repeat(8200));assert.equal(all(long.host).find(node=>attr(node,'role')==='status').hidden,false);long.dispose();
console.log('regular polygon proof widget:44 authored fields,6 stages,3 real schemas, universal n guidance, no given center, raw wrong proofs, drafts,8192 limit, reset, expiry and cleanup passed');
