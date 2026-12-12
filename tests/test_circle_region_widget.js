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
vm.createContext(context);['function-exercise','circle-region'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const names=['sector_ccw','sector_cw','segment_ccw','segment_cw'];
const numeric=['theta','arcPi','sectorPi','triangle','areaPi','areaConstant'];
const spec={kind:'circle_region',given:{radius:'2',angle:'60',unit:'deg'},request:'minor_segment',fields:[
  {key:'region',kind:'choice',label:'Выдели область',options:names.map(value=>({value,label:value}))},
  ...numeric.map(key=>({key,kind:'number',label:key})),
  {key:'operation',kind:'choice',label:'Действие',options:['subtract','add','unchanged'].map(value=>({value,label:value}))},
]};
function mount(source=spec,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push({target:event.target,raw:answer.value}));
  const dispose=context.window.ReplayCircleRegion.mount(host,source,answer);
  return {host,answer,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},get svg(){return all(host).find(node=>node.tagName==='SVG');},
    get region(){return all(host).find(node=>attr(node,'data-circle-region'));},
    change(key,value){const control=all(host).find(node=>attr(node,'data-function-field')===key);assert(control,key);control.value=value;control.dispatchEvent(new UIEvent(control.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert.equal(widget.updates.length,0);assert(!widget.region);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
assert(widget.host.textContent.includes('Выделение отражает только твой выбор'));
assert(widget.host.textContent.includes('площадь = k·π + q'));assert(widget.svg);assert(widget.svg.attributes.get('aria-label').includes('не выбрана'));
widget.change('region','segment_ccw');assert.equal(attr(widget.region,'data-circle-sweep'),'60');assert(attr(widget.region,'d').startsWith('M 300 150 A '));assert(attr(widget.region,'d').includes(' A 100 100 0 0 0 '));
assert(numeric.every(key=>JSON.parse(widget.answer.value)[key]===''),'Selecting a region must not compute or fill any metric');
widget.change('region','segment_cw');assert.equal(attr(widget.region,'data-circle-sweep'),'300');assert(attr(widget.region,'d').includes(' A 100 100 0 1 1 '));
widget.change('region','sector_ccw');assert(attr(widget.region,'d').startsWith('M 200 150 L 300 150 A '));
widget.change('region','segment_ccw');const answer={region:'segment_ccw',theta:'60',arcPi:'2/3',sectorPi:'2/3',triangle:'sqrt(3)',areaPi:'2/3',areaConstant:'-sqrt(3)',operation:'subtract'};
Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);assert(widget.updates.some(event=>event.target===widget.answer));
const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);assert.equal(attr(restored.region,'data-circle-region'),'segment_ccw');
restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('triangle','99');restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.change('triangle','88');assert.equal(restored.answer.value,expired);
widget.reset();assert(!widget.region);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
const reflex=mount({...spec,given:{radius:'3',angle:'3/2',unit:'pi'}});reflex.change('region','segment_ccw');assert.equal(attr(reflex.region,'data-circle-sweep'),'270');assert(attr(reflex.region,'d').includes(' A 100 100 0 1 0 '));
const half=mount({...spec,given:{radius:'4',angle:'180',unit:'deg'}});half.change('region','segment_ccw');const first=attr(half.region,'d');half.change('region','segment_cw');assert.notEqual(attr(half.region,'d'),first);assert.equal(attr(half.region,'data-circle-sweep'),'180');
const boundary=mount({...spec,given:{radius:'2',angle:'0',unit:'deg'}});boundary.change('region','segment_ccw');assert.equal(boundary.region.tagName,'TEXT');assert.equal(attr(boundary.region,'data-circle-sweep'),'0');boundary.change('region','segment_cw');assert.equal(boundary.region.tagName,'CIRCLE');assert.equal(attr(boundary.region,'data-circle-sweep'),'360');
const malicious=mount({...spec,given:{...spec.given,radius:'<img src=x onerror=alert(1)>'}});assert(malicious.host.textContent.includes('<img'));assert(!all(malicious.host).some(node=>node.tagName==='IMG'));
const invalid=mount({...spec,given:{radius:'2',angle:'bad','unit':'deg'}});assert.equal(invalid.svg,undefined);
[widget,reflex,half,boundary,malicious,invalid].forEach(item=>item.dispose());
console.log('circle region widget: authored sector/segment path, minor/reflex sweeps, pi radians, half/full/empty regions, no metric autofill, drafts, reset, expiry and cleanup passed');
