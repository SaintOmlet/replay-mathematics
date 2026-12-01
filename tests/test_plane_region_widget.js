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
vm.createContext(context);['function-exercise','plane-region'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));

const api=context.window.ReplayPlaneRegion;
for(const [text,x,y,want] of [['y-x',2,3,1],['(x-1)^2+(y+2)^2-9',2,0,-4],['2x+3y',1,2,8],['-x^2',3,0,-9],['x/2-y',3,1,.5]])assert.equal(api.previewExpression(text)(x,y),want);
for(const raw of ['__import__(x)','Math.sin(x)','x;alert(1)','y=2','((x)', '9'.repeat(161)])assert.equal(api.previewExpression(raw),null);
const fields=[{key:'boundary1',kind:'expression',label:'First boundary'},{key:'sign1',kind:'choice',label:'First sign',options:['lt','le','gt','ge'].map(value=>({value,label:value}))},{key:'boundary2',kind:'expression',label:'Second boundary'},{key:'sign2',kind:'choice',label:'Second sign',options:['lt','le','gt','ge'].map(value=>({value,label:value}))},{key:'combine',kind:'choice',label:'Combine',options:['and','or'].map(value=>({value,label:value}))},{key:'projection',kind:'interval_set',label:'Projection'}];
const spec={kind:'plane_region',fields,boundaryCount:2,window:[-3,3,-3,3]};
function mount(draft=''){
 const host=new Element('div'),answer=new Element('input');answer.value=draft;const dispose=api.mount(host,spec,answer);
 return {host,answer,dispose,change(key,value){const control=all(host).find(n=>attr(n,'data-function-field')===key);control.value=value;control.dispatchEvent(new UIEvent('input',{bubbles:true}));},get svg(){return all(host).find(n=>n.tagName==='SVG');},get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},reset(){all(host).find(n=>n.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert(!all(widget.svg).some(n=>attr(n,'data-student-boundary')),'No supplied correct boundaries before own input');
for(const [key,value] of Object.entries({boundary1:'y-x',sign1:'gt',boundary2:'y-2',sign2:'le',combine:'and',projection:'(-inf;2)'}))widget.change(key,value);
const shaded=()=>all(widget.svg).find(n=>attr(n,'data-student-region'));
assert(attr(shaded(),'d').length>10);const bounds=all(widget.svg).filter(n=>attr(n,'data-student-boundary'));assert.equal(bounds.length,2);assert.equal(attr(bounds[0],'stroke-dasharray'),'6 4');assert.equal(attr(bounds[1],'stroke-dasharray'),'none');
const segments=[...attr(bounds[0],'d').matchAll(/M([\d.e+-]+),([\d.e+-]+)L([\d.e+-]+),([\d.e+-]+)/g)].map(m=>m.slice(1).map(Number)).filter(([a,b,c,d])=>Math.abs(a-c)>1e-8);assert(segments.length);segments.forEach(([x1,y1,x2,y2])=>assert(Math.abs(Math.abs(x1-x2)-Math.abs(y1-y2))<1e-7,'y=x has equal screen scales'));
assert(attr(widget.svg,'aria-label').includes('y-x > 0'));assert(attr(widget.svg,'aria-label').includes('(-inf;2)'));
const saved=widget.answer.value,oldShade=attr(shaded(),'d');const restored=mount(saved);assert.equal(restored.answer.value,saved);assert.equal(attr(all(restored.svg).find(n=>attr(n,'data-student-region')),'d'),oldShade);
widget.change('combine','or');assert.notEqual(attr(shaded(),'d'),oldShade,'Wrong union is displayed as learner input, never silently corrected');
restored.fieldset.disabled=true;restored.change('boundary1','y+x');assert.equal(restored.answer.value,saved);restored.reset();assert.equal(restored.answer.value,saved);restored.dispose();assert.equal(restored.answer.value,saved);
widget.reset();assert(!all(widget.svg).some(n=>attr(n,'data-student-boundary')));widget.dispose();
console.log('plane region widget: bounded safe parser, own whole shaded intersection/union, strictness, equal scale, accessible equations, drafts, reset and expiry passed');
