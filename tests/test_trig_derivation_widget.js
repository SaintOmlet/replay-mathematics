"use strict";
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
const {execFileSync}=require('node:child_process');

// Public schemas and hidden reference answers are obtained only inside tests.
const fixtures=JSON.parse(execFileSync('python',['-c',
  'import json; from backend import trig_identities_curriculum as C; print(json.dumps([f(4,7) for f in C.FAMILIES[C.TOPIC_ID][19:]]))'
],{encoding:'utf8'}));
assert.equal(fixtures.length,6);
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.listeners=new Map();this.value='';this.disabled=false;this.hidden=false;this._text='';this.selectionStart=0;this.selectionEnd=0;}
  append(...nodes){for(const node of nodes){node.remove();node.parentNode=this;this.children.push(node);}}
  replaceChildren(...nodes){for(const node of this.children)node.parentNode=null;this.children=[];this.append(...nodes);}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(node=>node!==this);this.parentNode=null;}}
  set textContent(value){this._text=String(value);this.replaceChildren();}
  get textContent(){return this._text+this.children.map(node=>node.textContent).join(' ');}
  set innerHTML(_){throw new Error('Untrusted text must not become HTML');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  getAttribute(key){return this.attributes.get(key);}
  focus(){this.focused=true;}
  setSelectionRange(start,end){this.selectionStart=start;this.selectionEnd=end;}
  addEventListener(type,fn){if(!this.listeners.has(type))this.listeners.set(type,new Set());this.listeners.get(type).add(fn);}
  removeEventListener(type,fn){this.listeners.get(type)?.delete(fn);}
  dispatchEvent(event){if(!event.target)event.target=this;for(const fn of [...(this.listeners.get(event.type)||[])])fn(event);if(event.bubbles&&this.parentNode)this.parentNode.dispatchEvent(event);}
}
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
const descendants=node=>node.children.flatMap(child=>[child,...descendants(child)]);
const context={window:{},document:{createElement:tag=>new Element(tag)},Event:UIEvent};
vm.runInNewContext(readFileSync('frontend/input-help.js','utf8'),context);
vm.runInNewContext(readFileSync('frontend/trig-identity.js','utf8'),context);
function mount(spec,draft=''){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);
  const events=[];form.addEventListener('input',()=>events.push(answer.value));
  const dispose=context.window.ReplayTrigIdentity.mount(host,spec,answer),all=descendants(host);
  return {host,answer,events,dispose,controls:new Map(all.filter(n=>n.attributes.has('data-trig-proof-field')).map(n=>[n.attributes.get('data-trig-proof-field'),n])),fieldset:all.find(n=>n.tagName==='FIELDSET'),reset:all.find(n=>n.tagName==='BUTTON'&&n.textContent==='Сбросить ввод')};
}
function set(widget,key,value){const input=widget.controls.get(key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input'));}
function symbol(input,text){return descendants(input.parentNode).find(n=>n.tagName==='BUTTON'&&n.attributes.get('data-trig-symbol')===text);}
function blank(spec){return Object.fromEntries(spec.fields.map(f=>[f.key,'']));}
const compactProof=mount(fixtures[0].response);
const compactProofHelp=descendants(compactProof.host).find(node=>node.tagName==='DETAILS');
assert(compactProofHelp&&!compactProofHelp.open);assert.match(compactProofHelp.textContent,/Одна конечная формула не заменяет вывод/);
assert(compactProof.host.textContent.includes('Запиши выражения и выбери основания каждого шага.'));
assert(!descendants(compactProofHelp).some(node=>['INPUT','SELECT'].includes(node.tagName)));compactProof.dispose();
const authored=[];
for(const fixture of fixtures){
  const spec=fixture.response,w=mount(spec),expected=JSON.parse(fixture.answer);
  assert.equal(w.controls.size,spec.fields.length);
  assert.deepEqual(JSON.parse(w.answer.value),blank(spec),'Every authored proof step and reason starts empty');
  assert.equal(w.events.length,0,'Mount does not save a guessed answer');
  for(const field of spec.fields){
    const input=w.controls.get(field.key);assert.equal(input.required,true);assert.equal(input.getAttribute('aria-label'),field.label);
    if(field.kind==='choice'){
      assert.equal(input.tagName,'SELECT');assert.equal(input.value,'');assert.equal(input.children[0].value,'');
      assert.deepEqual(input.children.slice(1).map(o=>o.value),field.options.map(o=>o.value));
    }else{assert.equal(input.tagName,'INPUT');assert.equal(input.maxLength,384);assert.ok(symbol(input,'sin()'));}
    set(w,field.key,expected[field.key]);
  }
  assert.deepEqual(JSON.parse(w.answer.value),expected);assert.deepEqual(JSON.parse(w.events.at(-1)),expected);authored.push({response:spec,answer:w.answer.value});
  const restored=mount(spec,w.answer.value);assert.deepEqual(JSON.parse(restored.answer.value),expected);assert.equal(restored.events.length,0);
  const partial={...expected,[spec.fields[0].key]:'',rule1:''};const partialWidget=mount(spec,JSON.stringify(partial));assert.deepEqual(JSON.parse(partialWidget.answer.value),partial);
  restored.reset.dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(restored.answer.value),blank(spec));
  const before=w.answer.value,priorEvents=w.events.length;w.fieldset.disabled=true;
  for(const field of spec.fields)set(w,field.key,'changed');
  w.reset.dispatchEvent(new UIEvent('click'));
  const firstText=[...w.controls.values()].find(n=>n.tagName==='INPUT');symbol(firstText,'sin()').dispatchEvent(new UIEvent('click'));
  assert.equal(w.answer.value,before);assert.equal(w.events.length,priorEvents,'Disabled proof controls and symbol buttons cannot alter submitted draft');
  w.dispose();w.dispose();assert.equal(w.host.children.length,0);
  set(w,spec.fields[0].key,'after cleanup');w.reset.dispatchEvent(new UIEvent('click'));symbol(firstText,'cos()').dispatchEvent(new UIEvent('click'));assert.equal(w.events.length,priorEvents);
  restored.dispose();partialWidget.dispose();
}

const spec=fixtures[0].response,expected=JSON.parse(fixtures[0].answer);
for(const raw of ['broken','null','[]','{}',JSON.stringify({...expected,extra:'x'}),JSON.stringify({...expected,chord:5}),JSON.stringify({...expected,chord:'x'.repeat(385)}),JSON.stringify({...expected,rule1:'invented'})]){
  const invalid=mount(spec,raw);assert.deepEqual(JSON.parse(invalid.answer.value),blank(spec));invalid.dispose();
}
for(const fields of [null,[],[null],Array(13).fill(spec.fields[0]),[spec.fields[0],spec.fields[0]], [{key:'a',label:'A',kind:'invented'}],[{key:'a',label:'A',kind:'choice',options:[{value:'v'}]}]]){
  const invalid=mount({...spec,fields},'sentinel');assert.equal(invalid.controls.size,0);assert.match(invalid.host.textContent,/Не удалось/);assert.equal(invalid.answer.value,'sentinel');invalid.dispose();
}
const literal=mount({...spec,fields:spec.fields.map((f,i)=>i?f:{...f,label:'<img onerror=bad()>'})},JSON.stringify({...expected,chord:'<img onerror=bad()>'}));
assert.equal(literal.controls.get('chord').value,'<img onerror=bad()>');assert.match(literal.host.textContent,/<img/);assert.equal(descendants(literal.host).some(n=>n.tagName==='IMG'),false);literal.dispose();

const toolbar=mount(spec),expression=toolbar.controls.get('chord');
set(toolbar,'chord','1+x');expression.setSelectionRange(2,3);symbol(expression,'sin()').dispatchEvent(new UIEvent('click'));
assert.equal(expression.value,'1+sin(x)');assert.equal(expression.selectionStart,7);assert.equal(expression.selectionEnd,7);assert.equal(expression.focused,true);
assert.equal(JSON.parse(toolbar.answer.value).chord,'1+sin(x)');
expression.setSelectionRange(0,0);symbol(expression,'pi').dispatchEvent(new UIEvent('click'));assert.equal(expression.value,'pi1+sin(x)');
set(toolbar,'chord','x'.repeat(384));expression.setSelectionRange(384,384);const before=toolbar.events.length;symbol(expression,'cos()').dispatchEvent(new UIEvent('click'));assert.equal(expression.value.length,384);assert.equal(toolbar.events.length,before);
const equation=toolbar.controls.get('formula');set(toolbar,'formula','sin(x)');equation.setSelectionRange(6,6);symbol(equation,'=').dispatchEvent(new UIEvent('click'));assert.equal(equation.value,'sin(x)=');
const restrictions=toolbar.controls.get('restrictions');set(toolbar,'restrictions','sin(x)!=0');symbol(restrictions,'all').dispatchEvent(new UIEvent('click'));assert.equal(restrictions.value,'all','No restrictions replaces existing domain instead of appending invalid text');assert.equal(JSON.parse(toolbar.answer.value).restrictions,'all');toolbar.dispose();

const grading=execFileSync('python',['-c','import json,sys; from backend.grading import structured_matches; rows=json.load(sys.stdin); assert all(structured_matches(r["answer"],r["response"],r["answer"]) for r in rows); print("All authored widget JSON accepted by real proof grader")'],{input:JSON.stringify(authored),encoding:'utf8'});
assert.match(grading,/accepted/);
console.log('Trig derivation widget passed: six real schemas, independently authored steps, actual grader round-trip, empty reasons, drafts, invalid input, disabled controls, symbols, caret, reset and cleanup.');
