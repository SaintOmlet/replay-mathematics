"use strict";
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');

class Element {
  constructor(tag) {this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.listeners=new Map();this.value='';this.disabled=false;this.hidden=false;this._text='';}
  append(...nodes) {for(const node of nodes){node.remove();node.parentNode=this;this.children.push(node);}}
  replaceChildren(...nodes){for(const node of this.children)node.parentNode=null;this.children=[];this.append(...nodes);}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(node=>node!==this);this.parentNode=null;}}
  set textContent(value){this._text=String(value);this.replaceChildren();}
  get textContent(){return this._text+this.children.map(node=>node.textContent).join(' ');}
  set innerHTML(value){throw new Error('Untrusted content must not be rendered as HTML');}
  setAttribute(name,value){this.attributes.set(name,String(value));}
  addEventListener(type,listener){if(!this.listeners.has(type))this.listeners.set(type,new Set());this.listeners.get(type).add(listener);}
  removeEventListener(type,listener){this.listeners.get(type)?.delete(listener);}
  dispatchEvent(event){if(!event.target)event.target=this;for(const listener of [...(this.listeners.get(event.type)||[])])listener(event);if(event.bubbles&&this.parentNode)this.parentNode.dispatchEvent(event);}
}
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
const descendants=node=>node.children.flatMap(child=>[child,...descendants(child)]);
const context={window:{},document:{createElement:tag=>new Element(tag)},Event:UIEvent};
vm.runInNewContext(readFileSync('frontend/input-help.js','utf8'),context);
vm.runInNewContext(readFileSync('frontend/trig-identity.js','utf8'),context);
const api=context.window.ReplayTrigIdentity;
function mount(draft='',spec={kind:'trig_identity',source:'(1-cos(x)^2)/sin(x)',form:'polynomial'}){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);
  const events=[];form.addEventListener('input',()=>events.push(answer.value));
  const dispose=api.mount(host,spec,answer);
  const all=descendants(host);
  return {form,host,answer,events,dispose,fields:all.filter(node=>node.tagName==='INPUT'),
    fieldset:all.find(node=>node.tagName==='FIELDSET'),status:all.find(node=>node.attributes.get('role')==='status'),
    all:all.find(node=>node.tagName==='BUTTON'&&node.textContent==='Нет исключений (all)'),
    reset:all.find(node=>node.tagName==='BUTTON'&&node.textContent==='Сбросить ввод')};
}
function input(widget,index,value){widget.fields[index].value=value;widget.fields[index].dispatchEvent(new UIEvent('input'));}
const widget=mount();
const inputHelp=descendants(widget.host).find(node=>node.tagName==='DETAILS');
assert(inputHelp&&!inputHelp.open);assert.match(inputHelp.textContent,/Вместе допускается до 512 знаков/);
assert(widget.host.textContent.includes('Введи преобразованное выражение и сохрани исходную ОДЗ.'));
assert.equal(typeof widget.dispose,'function');assert.equal(widget.fields.length,2);
assert.deepEqual(JSON.parse(widget.answer.value),{expression:'',restrictions:''},'No answer or restriction is guessed by default');
assert.equal(widget.events.length,0);
assert.equal(widget.fields[0].maxLength,384);assert.equal(widget.fields[1].maxLength,256);
assert.equal(widget.fields[0].attributes.get('aria-label'),'Преобразованное выражение');
input(widget,0,'sin(x)');input(widget,1,'sin(x)!=0');
assert.deepEqual(JSON.parse(widget.events.at(-1)),{expression:'sin(x)',restrictions:'sin(x)!=0'});
const restored=mount(widget.answer.value);
assert.equal(restored.fields[0].value,'sin(x)');assert.equal(restored.fields[1].value,'sin(x)!=0');
restored.all.dispatchEvent(new UIEvent('click'));assert.equal(JSON.parse(restored.answer.value).restrictions,'all');
restored.reset.dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(restored.answer.value),{expression:'',restrictions:''});
const partial=mount(JSON.stringify({expression:'sin(x)',restrictions:''}));assert.equal(partial.fields[0].value,'sin(x)');assert.equal(partial.fields[1].value,'');
for(const draft of ['broken','null','[]','{}','{"expression":1,"restrictions":"all"}',JSON.stringify({expression:'x'.repeat(385),restrictions:'all'})]){
  const invalid=mount(draft);assert.deepEqual(JSON.parse(invalid.answer.value),{expression:'',restrictions:''});invalid.dispose();
}
const literal=mount(JSON.stringify({expression:'<img onerror=alert(1)>',restrictions:'all'}));
assert.equal(literal.fields[0].value,'<img onerror=alert(1)>');assert.equal(descendants(literal.host).some(node=>node.tagName==='IMG'),false);
const conditional=mount('',{source:'tan(x+y)',assumptions:'cos(x)!=0;cos(y)!=0'});
const condition=descendants(conditional.host).find(node=>node.tagName==='P'&&node.textContent.startsWith('Дополнительные условия задания:'));
for(let parent=condition.parentNode;parent;parent=parent.parentNode)assert.notEqual(parent.tagName,'DETAILS','Mathematical assumptions remain visible');
assert.match(conditional.host.textContent,/Дополнительные условия задания: cos\(x\)!=0;cos\(y\)!=0/);
assert.deepEqual(JSON.parse(conditional.answer.value),{expression:'',restrictions:''},'Given assumptions are visible conditions, never an auto-filled student answer');
const literalCondition=mount('',{source:'sin(x)',assumptions:'<img onerror=bad()>'});
assert.match(literalCondition.host.textContent,/<img/);assert.equal(descendants(literalCondition.host).some(n=>n.tagName==='IMG'),false);
input(widget,0,'x'.repeat(384));input(widget,1,'s'.repeat(256));assert.equal(widget.status.hidden,false);
input(widget,0,'sin(x)');input(widget,1,'all');assert.equal(widget.status.hidden,true);
const before=widget.answer.value;widget.fieldset.disabled=true;input(widget,0,'cos(x)');widget.reset.dispatchEvent(new UIEvent('click'));
assert.equal(widget.answer.value,before,'Expired fields cannot change submitted draft through handlers');
widget.dispose();widget.dispose();assert.equal(widget.host.children.length,0);
const previous=widget.events.length;input(widget,0,'x');assert.equal(widget.events.length,previous,'Cleanup must unbind listeners');
restored.dispose();partial.dispose();literal.dispose();conditional.dispose();literalCondition.dispose();
console.log('Trig identity widget checks passed: two exact fields, empty start, complete/partial drafts, events, size status, disabled controls, cleanup and literal rendering.');
