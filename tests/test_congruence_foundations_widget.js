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
vm.createContext(context);vm.runInContext(readFileSync('frontend/congruence-foundations.js','utf8'),context);
const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import triangle_congruence_foundations_stage4 as M;print(json.dumps([M.make(2,4,m) for m in M.MODES]))"],{encoding:'utf8'}));
function mount(source,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayCongruenceFoundations.mount(host,source,answer);
  const controls=new Map(all(host).filter(node=>attr(node,'data-congruence-foundations-field')).map(node=>[attr(node,'data-congruence-foundations-field'),node]));
  return {host,answer,updates,dispose,controls,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=controls.get(key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
  const spec=task.response,mode=spec.given.mode,widget=mount(spec),answer=JSON.parse(task.answer);
  assert.equal(widget.controls.size,spec.fields.length);assert.equal(widget.updates.length,0);
  assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''),'Opening never reveals vertex images, rays or a proof chain');
  if(mode!=='ssa_counterexample')assert(widget.host.textContent.includes('готовый congruent запрещены'));
  if(['sss','hl'].includes(mode))assert(widget.host.textContent.includes('Пифагор запрещ'));
  for(const f of spec.fields){const input=widget.controls.get(f.key);assert.equal(attr(input,'aria-label'),f.label);assert(input.required);if(f.kind!=='choice')assert.equal(input.maxLength,160);}
  Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);
  assert(widget.updates.some(event=>event.target===widget.answer),'Full authored JSON reaches the existing draft mechanism');
  const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
  const first=spec.fields.find(f=>f.kind!=='choice').key;widget.change(first,'wrong');assert.equal(JSON.parse(widget.answer.value)[first],'wrong','Invalid input is preserved for server validation');
  if(widget.controls.has('alignment')){widget.change('alignment','target_congruent');assert.equal(JSON.parse(widget.answer.value).alignment,'target_congruent','A circular shortcut is not silently corrected by the widget');}
  restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change(first,'99');restored.reset();assert.equal(restored.answer.value,expired);
  restored.fieldset.disabled=false;restored.dispose();restored.dispose();restored.change(first,'100');restored.reset();assert.equal(restored.answer.value,expired);
  assert(all(restored.host).every(node=>[...node.events.values()].every(listeners=>listeners.size===0)));
  widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();
}
const spec=tasks[0].response;
for(const source of [{...spec,kind:'unknown'}, {...spec,given:{...spec.given,mode:'invalid'}}, {...spec,given:{...spec.given,p:true}}, {...spec,given:{...spec.given,q:11}}, {...spec,fields:spec.fields.slice(1)}, {...spec,fields:[spec.fields[0],...spec.fields.slice(0,-1)]}, {...spec,fields:spec.fields.map((f,i)=>i===1?{...f,options:[]}:f)}]){
  const broken=mount(source);assert(broken.host.textContent.includes('Не удалось открыть'));assert.equal(broken.answer.value,'');broken.dispose();
}
for(const draft of ['not json','[]','null','{}',JSON.stringify(Object.fromEntries(spec.fields.map(f=>[f.key,4])))]){
  const broken=mount(spec,draft);assert(Object.values(JSON.parse(broken.answer.value)).every(value=>value===''));broken.dispose();
}
const invalidChoice=JSON.parse(tasks[0].answer);invalidChoice.alignment='untrusted';const draft=mount(spec,JSON.stringify(invalidChoice));assert.equal(JSON.parse(draft.answer.value).alignment,'');draft.dispose();
const long=mount(spec);long.change('correspondence','A'.repeat(8200));assert.equal(all(long.host).find(node=>attr(node,'role')==='status').hidden,false);long.dispose();
console.log('congruence foundations widget:8 real universal schemas, blank vertex/ray witnesses, no target primitive, circular/wrong input preserved, drafts,8192 limit, reset, expiry and cleanup passed');
