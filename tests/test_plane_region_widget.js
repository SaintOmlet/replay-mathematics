'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}preventDefault(){this.defaultPrevented=true;}}
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this.style={};this.clientWidth=600;this.clientHeight=360;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  insertBefore(child,next){const index=next?this.children.indexOf(next):-1;child.parentNode=this;if(index<0)this.children.push(child);else this.children.splice(index,0,child);}
  get nextSibling(){const siblings=this.parentNode?.children||[];return siblings[siblings.indexOf(this)+1]||null;}
  set textContent(value){this._text=String(value);this.replaceChildren();}
  get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  getAttribute(key){return this.attributes.get(key)??null;}
  getBoundingClientRect(){return{left:0,top:0,width:this.clientWidth,height:this.clientHeight};}
  setPointerCapture(value){this.pointer=value;}
  focus(){context.document.activeElement=this;}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
vm.createContext(context);['input-help','graph','function-exercise','plane-region'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));

const api=context.window.ReplayPlaneRegion;
for(const [text,x,y,want] of [['y-x',2,3,1],['(x-1)^2+(y+2)^2-9',2,0,-4],['2x+3y',1,2,8],['-x^2',3,0,-9],['x/2-y',3,1,.5]])assert.equal(api.previewExpression(text)(x,y),want);
for(const raw of ['__import__(x)','Math.sin(x)','x;alert(1)','y=2','((x)', '9'.repeat(161)])assert.equal(api.previewExpression(raw),null);
const fields=[{key:'boundary1',kind:'expression',label:'First boundary'},{key:'sign1',kind:'choice',label:'First sign',options:['lt','le','gt','ge'].map(value=>({value,label:value}))},{key:'boundary2',kind:'expression',label:'Second boundary'},{key:'sign2',kind:'choice',label:'Second sign',options:['lt','le','gt','ge'].map(value=>({value,label:value}))},{key:'combine',kind:'choice',label:'Combine',options:['and','or'].map(value=>({value,label:value}))},{key:'projection',kind:'interval_set',label:'Projection'}];
const spec={kind:'plane_region',fields,boundaryCount:2,window:[-3,3,-3,3]};
function mount(draft='',value=spec){
 const host=new Element('div'),answer=new Element('input');answer.value=draft;const dispose=api.mount(host,value,answer);
 return {host,answer,dispose,change(key,value){const control=all(host).find(n=>attr(n,'data-function-field')===key);control.value=value;control.dispatchEvent(new UIEvent('input',{bubbles:true}));},get svg(){return all(host).find(n=>n.tagName==='SVG');},get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},reset(){all(host).find(n=>n.tagName==='BUTTON'&&n.textContent==='Сбросить ввод').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert(!all(widget.svg).some(n=>attr(n,'data-student-boundary')),'No supplied correct boundaries before own input');
assert(all(widget.svg).some(n=>attr(n,'data-region-grid')),'Empty input still shows the coordinate grid');
assert.equal(all(widget.svg).filter(n=>attr(n,'data-region-axis')).length,2);
assert(all(widget.svg).some(n=>attr(n,'data-region-tick')),'Coordinate ticks make the initial window readable');
assert.match(widget.host.textContent,/Задай границу ниже/);
assert.equal(attr(widget.svg,'viewBox'),'0 0 600 360');
widget.change('boundary1','y-x');widget.change('sign1','gt');
assert.equal(all(widget.svg).filter(n=>attr(n,'data-student-boundary')).length,1,'A valid first boundary remains visible while the second is blank');
assert(!all(widget.svg).some(n=>attr(n,'data-student-region')),'Partial input never pretends to be the whole region');
for(const [key,value] of Object.entries({boundary1:'y-x',sign1:'gt',boundary2:'y-2',sign2:'le',combine:'and',projection:'(-inf;2)'}))widget.change(key,value);
const shaded=()=>all(widget.svg).find(n=>attr(n,'data-student-region'));
assert(attr(shaded(),'d').length>10);const bounds=all(widget.svg).filter(n=>attr(n,'data-student-boundary'));assert.equal(bounds.length,2);assert.equal(attr(bounds[0],'stroke-dasharray'),'6 4');assert.equal(attr(bounds[1],'stroke-dasharray'),'none');
const segments=[...attr(bounds[0],'d').matchAll(/M([\d.e+-]+),([\d.e+-]+)L([\d.e+-]+),([\d.e+-]+)/g)].map(m=>m.slice(1).map(Number)).filter(([a,b,c,d])=>Math.abs(a-c)>1e-8);assert(segments.length);segments.forEach(([x1,y1,x2,y2])=>assert(Math.abs(Math.abs(x1-x2)-Math.abs(y1-y2))<1e-7,'y=x has equal screen scales'));
assert(attr(widget.svg,'aria-label').includes('y-x > 0'));assert(attr(widget.svg,'aria-label').includes('(-inf;2)'));
const saved=widget.answer.value,oldShade=attr(shaded(),'d');const restored=mount(saved);assert.equal(restored.answer.value,saved);assert.equal(attr(all(restored.svg).find(n=>attr(n,'data-student-region')),'d'),oldShade);
widget.change('combine','or');assert.notEqual(attr(shaded(),'d'),oldShade,'Wrong union is displayed as learner input, never silently corrected');
const button=(w,name)=>all(w.host).find(n=>attr(n,'data-viewport-action')===name);
const beforeView=widget.answer.value;
button(widget,'fifty').dispatchEvent(new UIEvent('click'));
assert.match(widget.host.textContent,/x: -50…50 · y: -50…50/);
assert.equal(widget.answer.value,beforeView,'Changing the graph window cannot edit the mathematical answer');
widget.svg.clientWidth=1200;widget.svg.clientHeight=360;
widget.svg.dispatchEvent(new UIEvent('pointerdown',{pointerId:7,button:0,clientX:610,clientY:170}));
widget.svg.dispatchEvent(new UIEvent('pointermove',{pointerId:7,clientX:660,clientY:170}));
widget.svg.dispatchEvent(new UIEvent('pointerup',{pointerId:7}));
assert.match(widget.host.textContent,/x: -66,67…33,33/,'SVG pan respects equal scale and horizontal letterboxing');
assert.equal(widget.answer.value,beforeView);
button(widget,'fit').dispatchEvent(new UIEvent('click'));assert.match(widget.host.textContent,/x: -3…3 · y: -3…3/);
assert.equal(widget.answer.value,beforeView);
restored.fieldset.disabled=true;restored.change('boundary1','y+x');assert.equal(restored.answer.value,saved);restored.reset();assert.equal(restored.answer.value,saved);restored.dispose();assert.equal(restored.answer.value,saved);
widget.reset();assert(!all(widget.svg).some(n=>attr(n,'data-student-boundary')));assert(all(widget.svg).some(n=>attr(n,'data-region-grid')));
widget.dispose();const frozen=widget.host.textContent;button(widget,'fifty').dispatchEvent(new UIEvent('click'));assert.equal(widget.host.textContent,frozen);
const unknown=mount('null');assert.match(unknown.host.textContent,/Задай границу ниже/);unknown.dispose();
const singular=mount(JSON.stringify({...Object.fromEntries(fields.map(field=>[field.key,''])),boundary1:'1/(x-.031)',sign1:'gt'}),{...spec,boundaryCount:1});
assert.equal(attr(all(singular.svg).find(n=>attr(n,'data-student-boundary')),'d'),'','A pole is not a zero of the entered boundary');
assert(!singular.host.textContent.includes('NaN'));singular.dispose();
console.log('plane region widget: initial grid, partial boundaries, safe parser, clipped own region, strictness, equal scale, viewport controls/letterboxing, drafts, reset and cleanup passed');
