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
vm.createContext(context);['function-exercise','center-concurrency'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));

const keys=['mx','my','nx','ny','px','py','gx','gy','ratio','det'];
const spec={kind:'center_concurrency',given:{mode:'medians',p:1,q:1},fields:[...keys.map(key=>({key,kind:'expression',label:key,variables:['a','b','c','u','v'],polynomialOnly:true})),...['reason','scope'].map(key=>({key,kind:'choice',label:key,options:[{value:'all',label:'Общий вывод'},{value:'grid',label:'Числовые пробы'}]}))]};
function mount(draft='',source=spec){const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const events=[];form.addEventListener('input',event=>events.push(event));const dispose=context.window.ReplayCenterConcurrency.mount(host,source,answer);return {host,answer,events,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};}
const widget=mount();assert.equal(widget.events.length,0);assert.equal(Object.keys(JSON.parse(widget.answer.value)).length,12);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));assert(widget.host.textContent.includes('формальные переменные'));assert(widget.host.textContent.includes('делить на переменное выражение нельзя'));
const answer={mx:'(c+u)/2',my:'v/2',nx:'u/2',ny:'v/2',px:'c/2',py:'0',gx:'(c+u)/3',gy:'v/3',ratio:'2/3',det:'3*c*v/4',reason:'all',scope:'all'};
Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);assert(widget.events.some(event=>event.target===widget.answer));
const restored=mount(widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);restored.fieldset.disabled=true;const draft=restored.answer.value;restored.change('gx','0');restored.reset();assert.equal(restored.answer.value,draft);restored.fieldset.disabled=false;restored.dispose();restored.change('gx','99');assert.equal(restored.answer.value,draft);
widget.change('gx','0');assert.equal(JSON.parse(widget.answer.value).gx,'0','Wrong authored input must not be silently corrected');widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();
for(const mode of ['perpendicular_bisectors','altitudes','angle_bisectors','bisector_ratio']){const other=mount('',{...spec,given:{mode,p:1,q:1}});assert(other.fieldset);other.dispose();}
const bad=mount('',{...spec,given:{mode:'unknown'}});assert(bad.host.textContent.includes('Не удалось'));assert.equal(bad.answer.value,'');bad.dispose();
console.log('center concurrency widget: blank universal fields, raw authoring, drafts, reset, wrong inputs, expiry and cleanup passed');
