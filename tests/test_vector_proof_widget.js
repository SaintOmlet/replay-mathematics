'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.listeners=new Map();this.attributes=new Map();this.value='';this.disabled=false;this.hidden=false;this._text='';}
  append(...nodes){for(const n of nodes){n.remove();n.parentNode=this;this.children.push(n);}}
  replaceChildren(...nodes){this.children.forEach(n=>n.parentNode=null);this.children=[];this.append(...nodes);}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.parentNode=null;}}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+' '+this.children.map(n=>n.textContent).join(' ');}
  set innerHTML(value){throw new Error('Use literal text');}
  setAttribute(k,v){this.attributes.set(k,String(v));}
  addEventListener(t,f){if(!this.listeners.has(t))this.listeners.set(t,new Set());this.listeners.get(t).add(f);}
  removeEventListener(t,f){this.listeners.get(t)?.delete(f);}
  dispatchEvent(e){if(!e.target)e.target=this;for(const f of [...(this.listeners.get(e.type)||[])])f(e);if(e.bubbles&&this.parentNode)this.parentNode.dispatchEvent(e);}
}
class Event{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
const descendants=n=>n.children.flatMap(c=>[c,...descendants(c)]);
const context={window:{},document:{createElement:tag=>new Element(tag)},Event};
vm.runInNewContext(fs.readFileSync('frontend/vector-proof.js','utf8'),context);
const api=context.window.ReplayVectorProof;
const fields=[{key:'left',kind:'expression',valueType:'scalar',coordinatesOnly:true,label:'Левая часть через координаты'},
  {key:'first',kind:'expression',valueType:'vector',label:'Собственный вектор'},
  {key:'reason',kind:'choice',label:'Обоснование',options:[{value:'all',label:'Общее тождество'},{value:'sample',label:'Численный пример'}]}];
function mount(draft='',spec={fields}){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');form.append(host,answer);answer.value=draft;
  const events=[];form.addEventListener('input',()=>events.push(answer.value));const cleanup=api.mount(host,spec,answer);
  const all=descendants(host);return {host,answer,events,cleanup,inputs:all.filter(n=>['INPUT','SELECT'].includes(n.tagName)),fieldset:all.find(n=>n.tagName==='FIELDSET'),reset:all.find(n=>n.tagName==='BUTTON')};
}
function input(w,index,value){w.inputs[index].value=value;w.inputs[index].dispatchEvent(new Event('input'));}
const w=mount();assert.equal(w.inputs.length,3);assert.equal(w.inputs[0].maxLength,240);assert.equal(w.inputs[2].tagName,'SELECT');
assert.deepEqual(JSON.parse(w.answer.value),{left:'',first:'',reason:''});assert.equal(w.events.length,0);
assert.match(w.host.textContent,/произвольные координаты/);assert.match(w.host.textContent,/Численные примеры не доказывают/);
input(w,0,'p*r+q*s');input(w,1,'(u+v)/2');input(w,2,'all');assert.deepEqual(JSON.parse(w.events.at(-1)),{left:'p*r+q*s',first:'(u+v)/2',reason:'all'});
const restored=mount(w.answer.value);assert.deepEqual(restored.inputs.map(n=>n.value),['p*r+q*s','(u+v)/2','all']);
const partial=mount(JSON.stringify({left:'p*r',first:'',reason:''}));assert.equal(partial.inputs[0].value,'p*r');
const broken=mount('{"left":"p"}');assert.ok(broken.inputs.every(n=>n.value===''));
const wrongChoice=mount(JSON.stringify({left:'p',first:'u',reason:'not-an-option'}));assert.equal(wrongChoice.inputs[2].value,'');
const literal=mount(JSON.stringify({left:'<img onerror=bad()>',first:'u',reason:'all'}));assert.equal(literal.inputs[0].value,'<img onerror=bad()>');assert.equal(descendants(literal.host).some(n=>n.tagName==='IMG'),false);
restored.reset.dispatchEvent(new Event('click'));assert.ok(restored.inputs.every(n=>n.value===''));
const before=w.answer.value;w.fieldset.disabled=true;input(w,0,'fake');w.reset.dispatchEvent(new Event('click'));assert.equal(w.answer.value,before);
const count=w.events.length;w.cleanup();w.cleanup();assert.equal(w.host.children.length,0);input(w,1,'fake');assert.equal(w.events.length,count);
const invalid=mount('',{fields:[{key:'a',kind:'unsupported',label:'bad'}]});assert.equal(invalid.inputs.length,0);assert.match(invalid.host.textContent,/Не удалось/);
for(const item of [restored,partial,broken,wrongChoice,literal,invalid])item.cleanup();
console.log('Vector proof widget PASS: authored blank fields, drafts, literal rendering, disabled state, reset and cleanup.');
