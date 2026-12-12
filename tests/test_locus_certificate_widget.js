'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs');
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
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.createContext(context);['function-exercise','locus-certificate'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const expressions=['midX','midY','normalX','normalY','leftSquared','rightSquared','difference','locus','witness'];
const spec={kind:'locus_certificate',given:{mode:'bisector',p:1,q:1},fields:[...expressions.map(key=>({key,kind:'expression',label:key,variables:['a','b','c','d','x','y'],polynomialOnly:true})),...['forward','reverse','scope'].map(key=>({key,kind:'choice',label:key,options:[{value:'all',label:'Общий переход'},{value:'numeric_trials',label:'Только примеры'}]}))]};
function mount(draft='',source=spec){const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayLocusCertificate.mount(host,source,answer);return {host,answer,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};}
const widget=mount();assert.equal(widget.updates.length,0);assert.equal(Object.keys(JSON.parse(widget.answer.value)).length,12);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
assert(widget.host.textContent.includes('формальные произвольные координаты'));assert(widget.host.textContent.includes('D=w·L'));assert(widget.host.textContent.includes('Обе импликации обязательны'));assert(widget.host.textContent.includes('Деление на переменные'));
const answer={midX:'(a+c)/2',midY:'(b+d)/2',normalX:'c-a',normalY:'d-b',leftSquared:'(x-a)^2+(y-b)^2',rightSquared:'(x-c)^2+(y-d)^2',difference:'2*(c-a)*x+2*(d-b)*y+a^2+b^2-c^2-d^2',locus:'(c-a)*(x-(a+c)/2)+(d-b)*(y-(b+d)/2)',witness:'2',forward:'all',reverse:'all',scope:'all'};
Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);assert(widget.updates.some(event=>event.target===widget.answer));
const restored=mount(widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('witness','0');restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.change('witness','99');assert.equal(restored.answer.value,expired);
widget.change('witness','0');assert.equal(JSON.parse(widget.answer.value).witness,'0','Wrong proof input remains authored, never silently corrected');
widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
const invalid=mount('',{...spec,given:{mode:'unknown'}});assert(invalid.host.textContent.includes('Не удалось'));assert.equal(invalid.answer.value,'');widget.dispose();invalid.dispose();
console.log('locus certificate widget: all authored fields, universal two-way proof guidance, no prefilled proof, raw drafts, reset, expiry and cleanup passed');
