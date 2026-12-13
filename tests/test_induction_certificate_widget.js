"use strict";
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.listeners=new Map();this.value='';this.disabled=false;this.hidden=false;this._text='';}
  append(...nodes){for(const n of nodes){n.remove();n.parentNode=this;this.children.push(n);}}
  replaceChildren(...nodes){for(const n of this.children)n.parentNode=null;this.children=[];this.append(...nodes);}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.parentNode=null;}}
  set textContent(v){this._text=String(v);this.replaceChildren();}get textContent(){return this._text+this.children.map(n=>n.textContent).join(' ');}
  set innerHTML(value){throw new Error('Proof inputs must stay literal text');}
  setAttribute(k,v){this.attributes.set(k,String(v));}
  addEventListener(type,fn){if(!this.listeners.has(type))this.listeners.set(type,new Set());this.listeners.get(type).add(fn);}
  removeEventListener(type,fn){this.listeners.get(type)?.delete(fn);}
  dispatchEvent(event){if(!event.target)event.target=this;for(const fn of [...(this.listeners.get(event.type)||[])])fn(event);if(event.bubbles&&this.parentNode)this.parentNode.dispatchEvent(event);}
}
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
const all=node=>node.children.flatMap(child=>[child,...all(child)]);
const context={window:{},document:{createElement:tag=>new Element(tag)},Event:UIEvent};
vm.runInNewContext(readFileSync('frontend/induction-certificate.js','utf8'),context);
const api=context.window.ReplayInductionCertificate;
const fields=[{key:'n0',kind:'number',label:'Начальный индекс'},
  {key:'hypothesis',kind:'equation',label:'Гипотеза через u,v,k'},
  {key:'nextLeft',kind:'expression',label:'Следующий числитель'},
  {key:'scope',kind:'choice',label:'Область вывода',options:[{value:'all',label:'Для всех индексов'},{value:'some',label:'Только примеры'}]}];
function mount(draft='',mode='divisibility'){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);
  const events=[];form.addEventListener('input',()=>events.push(answer.value));
  const dispose=api.mount(host,{kind:'induction_extended',given:{mode},fields},answer);const nodes=all(host);
  return {host,answer,dispose,events,inputs:nodes.filter(n=>n.tagName==='INPUT'||n.tagName==='SELECT'),
    fieldset:nodes.find(n=>n.tagName==='FIELDSET'),reset:nodes.find(n=>n.tagName==='BUTTON')};
}
function input(w,i,value){w.inputs[i].value=value;w.inputs[i].dispatchEvent(new UIEvent('input'));}
const w=mount();assert.equal(w.inputs.length,4);assert.equal(w.inputs[3].tagName,'SELECT');
assert.deepEqual(JSON.parse(w.answer.value),{n0:'',hypothesis:'',nextLeft:'',scope:''});assert.equal(w.events.length,0);
input(w,0,'1');input(w,1,'u-v=2*k');input(w,2,'3*u-v');input(w,3,'all');
assert.deepEqual(JSON.parse(w.events.at(-1)),{n0:'1',hypothesis:'u-v=2*k',nextLeft:'3*u-v',scope:'all'});
const restored=mount(w.answer.value);assert.deepEqual(restored.inputs.map(n=>n.value),['1','u-v=2*k','3*u-v','all']);
const partial=mount(JSON.stringify({n0:'1',hypothesis:'',nextLeft:'',scope:''}));assert.equal(partial.inputs[0].value,'1');assert.equal(partial.inputs[1].value,'');
const invalid=mount('{"n0":"1"}');assert.equal(invalid.inputs[0].value,'');
const badChoice=mount(JSON.stringify({n0:'1',hypothesis:'u-v=k',nextLeft:'u-v',scope:'fake'}));assert.equal(badChoice.inputs[3].value,'');
const inequality=mount('','inequality');assert.match(inequality.host.textContent,/t=n−n₀/);
const literal=mount(JSON.stringify({n0:'1',hypothesis:'<img onerror=alert(1)>',nextLeft:'u-v',scope:'all'}));
assert.equal(literal.inputs[1].value,'<img onerror=alert(1)>');assert.equal(all(literal.host).some(n=>n.tagName==='IMG'),false);
restored.reset.dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(restored.answer.value),{n0:'',hypothesis:'',nextLeft:'',scope:''});
const before=w.answer.value;w.fieldset.disabled=true;input(w,1,'fake');w.reset.dispatchEvent(new UIEvent('click'));assert.equal(w.answer.value,before);
w.dispose();w.dispose();assert.equal(w.host.children.length,0);const count=w.events.length;input(w,1,'new');assert.equal(w.events.length,count);
for(const widget of [restored,partial,invalid,badChoice,inequality,literal])widget.dispose();
console.log('Induction certificate widget checks passed: authored fields, typed hypotheses, choice, drafts, expiry, reset, cleanup and literal rendering.');
