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
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag)}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/circle-theorem.js','utf8'),context);
const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import circle_theorems_stage4 as M;print(json.dumps([f(2,4) for f in M.FAMILIES[M.TOPIC_ID]]))"],{encoding:'utf8'}));
function mount(source,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayCircleTheorem.mount(host,source,answer);
  const controls=new Map(all(host).filter(node=>attr(node,'data-circle-theorem-field')).map(node=>[attr(node,'data-circle-theorem-field'),node]));
  return {host,answer,updates,dispose,controls,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=controls.get(key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
  const spec=task.response,widget=mount(spec),mode=spec.given.mode,answer=JSON.parse(task.answer);
  assert.equal(widget.controls.size,spec.fields.length);assert.equal(widget.updates.length,0,'Opening a certificate does not create an attempt');
  assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
  for(const f of spec.fields){const input=widget.controls.get(f.key);assert.equal(attr(input,'aria-label'),f.label);assert.equal(input.required,true);if(f.kind!=='choice')assert.equal(input.maxLength,160);}
  if(mode!=='contacts')assert(widget.host.textContent.includes('Все буквы формальны'));
  if(mode==='contacts')assert.equal(all(widget.host).filter(node=>attr(node,'data-circle-own')||attr(node,'data-circle-own-contact')).length,0,'Opening the contact problem never reveals a center or any correct foot');
  Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);
  assert(widget.updates.some(event=>event.target===widget.answer),'Authored JSON reaches the existing draft persistence listener');
  const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
  const first=spec.fields.find(f=>f.kind!=='choice').key;widget.change(first,'0');assert.equal(JSON.parse(widget.answer.value)[first],'0','Wrong values are preserved for server grading');
  restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change(first,'99');restored.reset();assert.equal(restored.answer.value,expired);
  restored.fieldset.disabled=false;restored.dispose();restored.dispose();restored.change(first,'100');restored.reset();assert.equal(restored.answer.value,expired);
  assert(all(restored.host).every(node=>[...node.events.values()].every(listeners=>listeners.size===0)),'Cleanup removes every input/change/reset listener');
  widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();
}
for(const task of tasks.filter(task=>task.response.given.mode.startsWith('angle'))){
  const widget=mount(task.response),mode=task.response.given.mode;
  const path=()=>all(widget.host).find(node=>attr(node,'data-circle-selected-arc'));
  assert.equal(path(),undefined);
  widget.change('selectedArc','no_B');assert(path());
  const selected=attr(path(),'d'),largeFlag=selected.split(' A 135 135 0 ')[1][0];
  assert.equal(largeFlag,mode==='angle_inside'?'1':'0','The arc avoiding B may exceed180 degrees');
  widget.change('selectedArc','contains_B');assert.notEqual(attr(path(),'d'),selected,'Selecting the other branch visibly changes the arc');
  widget.change('selectedArc','minor_always');assert.equal(attr(path(),'d').split(' A 135 135 0 ')[1][0],'0');
  assert.equal(JSON.parse(widget.answer.value).selectedArc,'minor_always','The drawing does not correct an incorrect premise');widget.dispose();
}
const contacts=tasks.find(task=>task.response.given.mode==='contacts'),own=mount(contacts.response);
Object.entries(JSON.parse(contacts.answer)).forEach(([key,value])=>own.change(key,value));
assert.equal(all(own.host).filter(node=>attr(node,'data-circle-own-contact')).length,4);assert.equal(all(own.host).filter(node=>attr(node,'data-circle-own')==='circle').length,1);
own.change('xAB','-999');assert.equal(JSON.parse(own.answer.value).xAB,'-999');assert(own.host.textContent.includes('AB(-999;'),'Wrong contacts remain authored coordinates, never projections');
own.change('radius','-1');assert.equal(all(own.host).filter(node=>attr(node,'data-circle-own')==='circle').length,0);
own.change('ox','1/0');assert(!all(own.host).some(node=>[...node.attributes.values()].some(value=>/NaN|Infinity/.test(value))));
own.reset();assert.equal(all(own.host).filter(node=>attr(node,'data-circle-own-contact')).length,0);own.dispose();
const circle=tasks.find(task=>task.response.given.mode==='angle_inside');
for(const angles of [null,7,[],{}, {A:1,B:0,D:180}, {A:1,B:0,C:Infinity,D:180}, {A:1,B:0,C:1e308,D:180}, {A:1,B:0,C:1,D:180}]){
  const broken=mount({...circle.response,diagram:{type:'circle',angles}});assert(broken.host.textContent.includes('Не удалось показать числовую схему'));
  assert(!all(broken.host).some(node=>[...node.attributes.values()].some(value=>/NaN|Infinity/.test(value))));broken.dispose();
}
for(const vertices of [null,[],[['0','0']], [['0','0'],['1','0'],['1','1'],['1/0','1']]]){
  const broken=mount({...contacts.response,diagram:{type:'polygon',vertices}});assert(broken.host.textContent.includes('Не удалось показать контур'));broken.dispose();
}
for(const source of [{...circle.response,kind:'unknown'}, {...circle.response,given:{mode:'unknown'}}, {...circle.response,fields:[circle.response.fields[0],circle.response.fields[0]]}, {...circle.response,fields:[{key:'bad',label:'bad',kind:'choice',options:[]}]}]){
  const broken=mount(source);assert(broken.host.textContent.includes('Не удалось открыть'));assert.equal(broken.answer.value,'');broken.dispose();
}
for(const draft of ['not json','[]','null','{}',JSON.stringify(Object.fromEntries(circle.response.fields.map(f=>[f.key,4])))]){
  const broken=mount(circle.response,draft);assert(Object.values(JSON.parse(broken.answer.value)).every(value=>value===''));broken.dispose();
}
const invalidChoice=JSON.parse(circle.answer);invalidChoice.selectedArc='untrusted';const draft=mount(circle.response,JSON.stringify(invalidChoice));assert.equal(JSON.parse(draft.answer.value).selectedArc,'');draft.dispose();
const long=mount(circle.response);long.change('triangleA','u'.repeat(8200));assert.equal(all(long.host).find(node=>attr(node,'role')==='status').hidden,false);long.dispose();
console.log('circle theorem widget:11 real backend schemas, blank authoring, drafts, lifecycle, both arc branches, reflex arc, all4 raw contacts and malformed diagram guards passed');
