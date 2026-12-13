'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this._text='';this.open=false;}
  append(...nodes){for(const node of nodes){node.remove();node.parentNode=this;this.children.push(node);}}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.parentNode=null;}}
  set textContent(value){this._text=String(value);this.children.forEach(n=>n.parentNode=null);this.children=[];}
  get textContent(){return this._text+this.children.map(n=>n.textContent).join(' ');}
  setAttribute(name,value){this.attributes.set(name,String(value));}
  set innerHTML(_){throw Error('Help must use literal text only');}
}
const context={window:{},document:{createElement:tag=>new Element(tag)}};
vm.runInNewContext(readFileSync('frontend/input-help.js','utf8'),context);
const api=context.window.ReplayInputHelp;
const paragraph=new Element('p');paragraph.id='original-instructions';paragraph.className='mathlab__result';paragraph.textContent='Точные дроби: 2/3. <img onerror=bad()>';
const control=new Element('input');control.value='own draft';
const host=new Element('section');host.append(paragraph,control);
const help=api.prepare(paragraph,'Заполни поля.');host.append(help);
assert.equal(help.children.length,2);assert.equal(help.children[0].textContent,'Заполни поля.');
const details=help.children[1];assert.equal(details.tagName,'DETAILS');assert.equal(details.open,false);
assert.equal(details.children[0].tagName,'SUMMARY');assert.equal(details.children[0].textContent,'Как выполнить');
assert.equal(details.children[1],paragraph,'Existing node/ID remains available to aria-describedby');
assert.equal(paragraph.id,'original-instructions');assert.equal(paragraph.className,'mathlab__result');
assert.equal(paragraph.textContent,'Точные дроби: 2/3. <img onerror=bad()>');
assert.equal(host.children[0],control);assert.equal(control.value,'own draft','No answer or control is read or altered');
for(const short of ['',null,undefined,'   ']){
  const wrapped=api.prepare(new Element('p'),short,{title:'Управление графиком'});
  assert.equal(wrapped.children.length,1,'Do not render empty inline instruction');
  assert.equal(wrapped.children[0].tagName,'DETAILS');assert.equal(wrapped.children[0].children[0].textContent,'Управление графиком');
}
const english=api.prepare(new Element('p'),'Fill the fields.','Input rules');assert.equal(english.children[1].children[0].textContent,'Input rules');
const mounted=api.mount(host,'Коротко.','Длинная инструкция <script>bad()</script>');assert.equal(mounted.parentNode,host);assert.equal(mounted.children[1].children[1].textContent,'Длинная инструкция <script>bad()</script>');
const index=readFileSync('frontend/index.html','utf8');
assert.match(index,/<link[^>]+href="\/input-help\.css"/);
for(const widget of ['answer-composer','graph','function-exercise','trig-identity','geometry-proof','compass-construction'])assert(index.indexOf('src="/input-help.js"')<index.indexOf('src="/'+widget+'.js"'),'Help loads before '+widget);
console.log('Input help passed: concise hints, closed details, original ID/node, safe literal text, no input mutation, optional/English titles and production load order.');
