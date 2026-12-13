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
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
vm.createContext(context);['function-exercise','regular-polygon'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const api=context.window.ReplayRegularPolygon;
const spec={kind:'regular_polygon',n:8,mode:'exact',given:{element:'R',value:'2'},precision:{metrics:3,angles:2},fields:[
  {key:'possible',kind:'choice',label:'Существует?',options:[{value:'yes',label:'Да'},{value:'no',label:'Нет'}]},
  ...['a','P','S','R','r','central','interior'].map(key=>({key,kind:'number',label:key})),
  {key:'areaFormula',kind:'choice',label:'Площадь',options:[{value:'Pr/2',label:'P·r/2'},{value:'PR/2',label:'P·R/2'},{value:'none',label:'Невырожденной фигуры нет'}]},
  {key:'radiusFormula',kind:'choice',label:'Радиус',options:[{value:'r/cos',label:'r/cos(π/n)'},{value:'r*cos',label:'r·cos(π/n)'},{value:'none',label:'Невырожденной фигуры нет'}]},
]};
function mount(value=spec,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push({raw:answer.value,target:event.target}));
  const dispose=api.mount(host,value,answer);
  return {host,answer,dispose,updates,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    get svg(){return all(host).find(node=>node.tagName==='SVG');},
    change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const first=mount();
assert.equal(Object.keys(JSON.parse(first.answer.value)).length,10);assert(Object.values(JSON.parse(first.answer.value)).every(value=>value===''));
assert.equal(first.updates.length,0,'Mount must not count as a student edit');
assert(first.host.textContent.includes('Точный режим'));assert(first.host.textContent.includes('sqrt(2+sqrt(2))'));
assert(first.svg);assert.equal(attr(first.svg,'viewBox'),'0 0 360 280');
assert.equal(all(first.svg).find(node=>node.tagName==='POLYGON').attributes.get('points').split(' ').length,8);
const diagram=first.svg.textContent;assert(diagram.includes('R = 2'));assert(diagram.includes('r = ?'));assert(diagram.includes('a = ?'));
const complete={possible:'yes',a:'2sqrt(2-sqrt(2))',P:'16sqrt(2-sqrt(2))',S:'8sqrt(2)',R:'2',r:'sqrt(2+sqrt(2))',central:'45',interior:'135',areaFormula:'Pr/2',radiusFormula:'r/cos'};
Object.entries(complete).forEach(([key,value])=>first.change(key,value));
assert.deepEqual(JSON.parse(first.answer.value),complete);assert(first.updates.some(event=>event.target===first.answer));
assert.equal(first.svg.textContent,diagram,'Student entries must not change the source schematic or fill unknown labels');
first.change('possible','no');assert.equal(JSON.parse(first.answer.value).r,complete.r,'Choosing impossible does not solve, clear or fill the rest');
for(const key of ['a','P','S','R','r','central','interior'])first.change(key,'∅');
for(const key of ['areaFormula','radiusFormula'])first.change(key,'none');
const draft=first.answer.value,restored=mount(spec,draft);assert.equal(restored.answer.value,draft);assert.equal(restored.svg.textContent,diagram);
restored.fieldset.disabled=true;restored.change('r','99');restored.reset();assert.equal(restored.answer.value,draft,'Expired exercise is read-only');
restored.fieldset.disabled=false;restored.dispose();restored.change('r','88');assert.equal(restored.answer.value,draft,'Disposed controls cannot mutate saved answers');
const approximate=mount({...spec,n:5,mode:'approx'});assert(approximate.host.textContent.includes('до 0.001'));assert(approximate.host.textContent.includes('до 0.01°'));assert(approximate.host.textContent.includes('Промежуточные величины не округляй'));
approximate.change('a','4,359');assert.equal(JSON.parse(approximate.answer.value).a,'4,359','Preserve raw comma input for exact backend parsing');
const invalid=mount({...spec,n:2.5});assert.equal(invalid.svg,undefined);assert(Object.values(JSON.parse(invalid.answer.value)).every(value=>value===''),'Invalid source is not answered automatically');
const malicious=mount({...spec,given:{element:'R',value:'<img src=x onerror=alert(1)>'}});assert(malicious.host.textContent.includes('<img'));assert(!all(malicious.host).some(node=>node.tagName==='IMG'));
first.reset();assert(Object.values(JSON.parse(first.answer.value)).every(value=>value===''));assert.equal(first.svg.textContent,diagram);
[first,approximate,invalid,malicious].forEach(widget=>widget.dispose());
console.log('regular polygon widget: whole manual answer, exact octagon syntax, stated rounding, source-only diagram, drafts, reset, expiry and cleanup passed');
