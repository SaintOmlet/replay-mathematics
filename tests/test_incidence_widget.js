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
vm.createContext(context);['function-exercise','triangle-construction','incidence-construction'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));

const api=context.window.ReplayIncidenceConstruction;
const fields=['a','b','c','xP','yP','xQ','yQ'].map(key=>({key,kind:'number',label:key}));
function mount(draft='') {
 const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);
 const dispose=api.mount(host,{kind:'incidence_construction',mode:'line',source:{A:['2','0'],B:['2','4'],C:['3','2']},lines:[['A','B']],fields},answer);
 return {host,answer,dispose,get svg(){return all(host).find(n=>n.tagName==='SVG');},get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},change(key,value){const input=all(host).find(n=>attr(n,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent('input',{bubbles:true}));}};
}
const widget=mount();assert.equal(all(widget.svg).filter(n=>attr(n,'data-incidence-source-line')).length,1);
assert(!all(widget.svg).some(n=>attr(n,'data-incidence-own-line')));assert(!all(widget.svg).some(n=>attr(n,'data-incidence-own-point')));
for(const [key,value] of Object.entries({a:'1',b:'0',c:'-2',xP:'2',yP:'1',xQ:'3',yQ:'1'}))widget.change(key,value);
const source=all(widget.svg).find(n=>attr(n,'data-incidence-source-line')), own=all(widget.svg).find(n=>attr(n,'data-incidence-own-line'));
assert.equal(attr(source,'x1'),attr(source,'x2'),'Vertical source stays vertical');assert.equal(attr(own,'x1'),attr(own,'x2'),'Own vertical line is supported');assert.equal(attr(source,'x1'),attr(own,'x1'));
const points=all(widget.svg).filter(n=>attr(n,'data-incidence-own-point'));assert.equal(points.length,2);
const p=points.find(n=>attr(n,'data-incidence-own-point')==='P'),q=points.find(n=>attr(n,'data-incidence-own-point')==='Q');
assert.equal(attr(p,'cy'),attr(q,'cy'));assert.notEqual(attr(p,'cx'),attr(q,'cx'));
const draft=widget.answer.value,restored=mount(draft);assert.equal(restored.answer.value,draft);assert.equal(all(restored.svg).filter(n=>attr(n,'data-incidence-own-point')).length,2);
restored.fieldset.disabled=true;restored.change('a','10');assert.equal(restored.answer.value,draft);restored.dispose();restored.change('yP','99');assert.equal(restored.answer.value,draft);
widget.change('a','0');widget.change('b','0');assert(!all(widget.svg).some(n=>attr(n,'data-incidence-own-line')));
all(widget.host).find(n=>n.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));assert(!all(widget.svg).some(n=>attr(n,'data-incidence-own-point')));widget.dispose();
console.log('incidence construction: own points and vertical line, source-only start, raw exact values, drafts, reset, expiry and disposal passed');

const layoffForm=new Element('form'),layoffHost=new Element('div'),layoffAnswer=new Element('input');layoffForm.append(layoffHost,layoffAnswer);
const layoffDispose=api.mount(layoffHost,{kind:'layoff_construction',source:{A:['0','0'],B:['1','0']},lines:[],paths:[{from:'A',to:'B',kind:'ray'}],ownPaths:[{from:'A',to:'P',kind:'ray'}],fields:[{key:'xP',kind:'number',label:'xP'},{key:'yP',kind:'number',label:'yP'}]},layoffAnswer);
const layoffSvg=all(layoffHost).find(n=>n.tagName==='SVG');
assert.equal(all(layoffSvg).filter(n=>attr(n,'data-incidence-source-path')==='ray').length,1);
assert(!all(layoffSvg).some(n=>attr(n,'data-incidence-own-path')),'Own ray not filled from source');
for(const [key,value] of Object.entries({xP:'sqrt(3)',yP:'1'})){const input=all(layoffHost).find(n=>attr(n,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent('input',{bubbles:true}));}
assert.equal(all(layoffSvg).filter(n=>attr(n,'data-incidence-own-path')==='ray').length,1);
assert.equal(all(layoffSvg).filter(n=>attr(n,'data-incidence-ray-arrow')==='own').length,1);
assert.equal(JSON.parse(layoffAnswer.value).xP,'sqrt(3)');layoffDispose();
console.log('layoff drawing: source and authored rays, arrows, no autofill and exact raw radical coordinates passed');
