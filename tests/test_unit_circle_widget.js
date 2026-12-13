'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}
  get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
vm.createContext(context);['function-exercise','triangle-construction','unit-circle'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));

const api=context.window.ReplayUnitCircle;
const fields=[{key:'xP',kind:'number',label:'xP'},{key:'yP',kind:'number',label:'yP'},{key:'turns',kind:'number',label:'turns'},{key:'remainder',kind:'number',label:'remainder'},{key:'principal',kind:'number',label:'principal'}];
function mount(mode='angle',draft=''){
 const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const dispose=api.mount(host,{kind:'unit_circle',mode,fields},answer);
 return {host,answer,dispose,get svg(){return all(host).find(n=>n.tagName==='SVG');},get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},change(key,value){const input=all(host).find(n=>attr(n,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent('input',{bubbles:true}));},reset(){all(host).find(n=>n.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert.equal(all(widget.svg).filter(n=>attr(n,'data-unit-circle')).length,1);assert(!all(widget.svg).some(n=>attr(n,'data-own-point')));assert(!all(widget.svg).some(n=>attr(n,'data-own-angle')),'Target direction is not drawn automatically');
for(const [key,value] of Object.entries({xP:'sqrt(3)/2',yP:'-1/2',turns:'-1',remainder:'-1/6'}))widget.change(key,value);
const point=all(widget.svg).find(n=>attr(n,'data-own-point'));assert(Math.abs(Number(attr(point,'cx'))-(280+150*Math.sqrt(3)/2))<1e-8);assert.equal(Number(attr(point,'cy')),295);const arc=all(widget.svg).find(n=>attr(n,'data-own-angle'));const end=attr(arc,'points').split(' ').at(-1).split(',').map(Number);assert(end[1]>220,'Negative residual turns clockwise on screen');assert.equal(all(widget.svg).filter(n=>attr(n,'data-own-arrow')).length,1);assert(attr(widget.svg,'aria-label').includes('-1/6'));assert(attr(widget.svg,'aria-label').includes('-1'));
const raw=widget.answer.value;assert.equal(JSON.parse(raw).xP,'sqrt(3)/2');const restored=mount('angle',raw);assert.equal(restored.answer.value,raw);restored.fieldset.disabled=true;restored.change('xP','99');restored.reset();assert.equal(restored.answer.value,raw);restored.dispose();restored.change('yP','123');assert.equal(restored.answer.value,raw);
widget.change('xP','10');assert(!all(widget.svg).some(n=>attr(n,'data-own-point')));assert(attr(widget.svg,'aria-label').includes('за пределами окна'));widget.reset();assert(!all(widget.svg).some(n=>attr(n,'data-own-point')));assert(!all(widget.svg).some(n=>attr(n,'data-own-angle')));widget.dispose();
const principal=mount('point');principal.change('xP','0');principal.change('yP','1');assert(!all(principal.svg).some(n=>attr(n,'data-own-angle')),'Angle is never inferred and filled from the point');principal.change('principal','90');const top=attr(all(principal.svg).find(n=>attr(n,'data-own-angle')),'points').split(' ').at(-1).split(',').map(Number);assert(Math.abs(top[0]-280)<1e-8);assert.equal(top[1],155);principal.dispose();
console.log('unit circle: independent authored point/angle, exact raw roots, signed arcs, full rotations, equal scale, drafts, reset and expiry passed');
