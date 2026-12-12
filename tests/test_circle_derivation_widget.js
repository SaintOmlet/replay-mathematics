'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>{child.parentNode=null;});this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/circle-derivation.js','utf8'),context);
const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import circle_derivation_stage4 as M;print(json.dumps([f(2,4) for f in M.FAMILIES[M.TOPIC_ID]]))"],{encoding:'utf8'}));
function mount(source,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayCircleDerivation.mount(host,source,answer);
  const controls=new Map(all(host).filter(node=>attr(node,'data-circle-derivation-field')).map(node=>[attr(node,'data-circle-derivation-field'),node]));
  return{host,answer,updates,dispose,controls,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=controls.get(key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
  const spec=task.response,widget=mount(spec),mode=spec.given.mode,answer=JSON.parse(task.answer);
  assert.equal(widget.controls.size,spec.fields.length);assert.equal(widget.updates.length,0,'Opening a proof does not submit an attempt');
  assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''),'Every proof starts genuinely blank');
  for(const f of spec.fields){const input=widget.controls.get(f.key);assert.equal(attr(input,'aria-label'),f.label);assert.equal(input.required,true);if(f.kind==='expression')assert.equal(input.maxLength,160);}
  if(mode.startsWith('real'))assert(widget.host.textContent.includes('КАЖДОГО положительного целого n'));
  if(mode.startsWith('rational'))assert(widget.host.textContent.includes('Не используй доказываемую формулу как посылку'));
  if(mode.endsWith('segment'))assert(widget.host.textContent.includes('y — неотрицательная площадь'));
  Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);
  assert(widget.updates.some(event=>event.target===widget.answer),'Raw proof drives the existing saved-draft mechanism');
  const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
  const first=spec.fields.find(f=>f.kind==='expression').key;widget.change(first,'0');assert.equal(JSON.parse(widget.answer.value)[first],'0','Wrong authored proof is never auto-corrected');
  restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change(first,'99');restored.reset();assert.equal(restored.answer.value,expired,'Expiry cannot mutate proof or draft');
  restored.fieldset.disabled=false;restored.dispose();restored.change(first,'100');assert.equal(restored.answer.value,expired,'Cleanup removes all active listeners');
  widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();
}
const real=tasks.find(task=>task.response.given.mode==='real_area'),long=mount(real.response);
for(const f of real.response.fields.filter(f=>f.kind==='expression'))long.change(f.key,'r+'.repeat(70)+'1');
assert(long.answer.value.length>512&&long.answer.value.length<4096);
assert.equal(all(long.host).find(node=>attr(node,'role')==='status').hidden,true,'Certificate has4096 total limit, not the generic512 limit');long.dispose();
const malformed=mount({...real.response,given:{mode:'unknown'}});assert(malformed.host.textContent.includes('Не удалось'));assert.equal(malformed.answer.value,'');malformed.dispose();
const duplicate=mount({...real.response,fields:[real.response.fields[0],real.response.fields[0]]});assert(duplicate.host.textContent.includes('Не удалось'));duplicate.dispose();
const brokenDraft=mount(real.response,'not json');assert(Object.values(JSON.parse(brokenDraft.answer.value)).every(value=>value===''));brokenDraft.dispose();
console.log('Circle derivation widget: seven real backend schemas, blank authored proofs, formal guidance, >512 drafts,4096 limit, reset, expiry, cleanup and invalid schema checks passed');
