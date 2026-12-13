'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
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
vm.createContext(context);['function-exercise','vector-geometry'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));const api=context.window.ReplayVectorGeometry;
const number=key=>({key,kind:'number',label:key});
const spec={kind:'vector_geometry',mode:'angle',source:{A:['-3','-2'],B:['-1','-1'],C:['2','0'],D:['3','3'],O:['0','0']},fields:[...['xQ','yQ','xR','yR','angle'].map(number),{key:'arc',kind:'choice',label:'Дуга',options:[{value:'minor',label:'Меньший угол'},{value:'reflex',label:'Более180°'},{value:'undefined',label:'Не определён'}]}]};
function mount(value=spec,draft=''){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));const dispose=api.mount(host,value,answer);
  return {host,answer,drafts,dispose,get svg(){return all(host).find(node=>node.tagName==='SVG');},get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const nodes=(widget,key)=>all(widget.svg).filter(node=>attr(node,key)!==undefined);
function arcMeasure(widget){const arc=nodes(widget,'data-vector-angle')[0];const o=nodes(widget,'data-vector-point').find(node=>attr(node,'data-vector-point')==='O'),ox=Number(attr(o,'cx')),oy=Number(attr(o,'cy'));const points=attr(arc,'points').split(' ').map(pair=>pair.split(',').map(Number));const angles=points.map(([x,y])=>Math.atan2(y-oy,x-ox));return angles.slice(1).reduce((sum,value,index)=>{let delta=value-angles[index];while(delta>Math.PI)delta-=2*Math.PI;while(delta<-Math.PI)delta+=2*Math.PI;return sum+Math.abs(delta);},0);}
const first=mount();assert.deepEqual(JSON.parse(first.answer.value),{xQ:'',yQ:'',xR:'',yR:'',angle:'',arc:''});assert.equal(first.drafts.length,0);assert.equal(nodes(first,'data-vector-source').length,2);assert.equal(nodes(first,'data-vector-student').length,0);assert.equal(nodes(first,'data-vector-angle').length,0);
assert(first.host.textContent.includes('число градусов не подставляется'));assert(first.host.textContent.includes('Точные координаты'));
for(const [key,value] of Object.entries({xQ:'2',yQ:'1',xR:'1',yR:'3'}))first.change(key,value);
assert.equal(nodes(first,'data-vector-student').length,2);assert.equal(JSON.parse(first.answer.value).angle,'');assert.equal(nodes(first,'data-vector-angle').length,0,'No arc is chosen for the learner');
first.change('arc','minor');assert(Math.abs(arcMeasure(first)-Math.PI/4)<1e-9);assert.equal(JSON.parse(first.answer.value).angle,'','Drawing the chosen minor region cannot fill its numerical measure');
first.change('angle','90');assert(first.svg.textContent.includes('90°'),'Incorrect typed angle remains the learner\'s label');assert.equal(JSON.parse(first.answer.value).angle,'90');
first.change('arc','reflex');assert(Math.abs(arcMeasure(first)-7*Math.PI/4)<1e-9,'A wrong reflex selection is visibly drawn rather than auto-corrected');
first.change('arc','minor');first.change('angle','45');const draft=first.answer.value;assert(first.drafts.some(event=>event.target===first.answer));const restored=mount(spec,draft);assert.equal(restored.answer.value,draft);assert(Math.abs(arcMeasure(restored)-Math.PI/4)<1e-9);
const own=Object.fromEntries(nodes(first,'data-vector-endpoint').map(node=>[attr(node,'data-vector-endpoint'),[Number(attr(node,'cx')),Number(attr(node,'cy'))]]));const o=nodes(first,'data-vector-point').find(node=>attr(node,'data-vector-point')==='O');const ox=Number(attr(o,'cx')),oy=Number(attr(o,'cy'));
assert(Math.abs((own.Q[0]-ox)/2-(oy-own.Q[1]))<1e-9,'Both coordinate directions use one scale');
first.change('xQ','');assert.equal(nodes(first,'data-vector-endpoint').length,1);assert.equal(nodes(first,'data-vector-angle').length,0);assert.equal(JSON.parse(first.answer.value).xQ,'');
first.change('xQ','-3/2');assert.equal(JSON.parse(first.answer.value).xQ,'-3/2');
const before=restored.answer.value;restored.fieldset.disabled=true;restored.change('xQ','99');restored.change('arc','reflex');restored.reset();assert.equal(restored.answer.value,before);restored.fieldset.disabled=false;restored.dispose();restored.change('xQ','88');assert.equal(restored.answer.value,before);
first.reset();assert.equal(nodes(first,'data-vector-student').length,0);assert.equal(nodes(first,'data-vector-angle').length,0);assert.equal(nodes(first,'data-vector-source').length,2);
const zero=mount({...spec,source:{A:['1','1'],B:['1','1'],C:['2','2'],D:['2','2'],O:['0','0']}});
Object.entries({xQ:'0',yQ:'0',xR:'0',yR:'0',angle:'∅',arc:'undefined'}).forEach(([key,value])=>zero.change(key,value));assert.equal(nodes(zero,'data-vector-student').length,0);assert.equal(nodes(zero,'data-vector-endpoint').length,2,'Zero-vector endpoints still appear as authored points');assert.equal(nodes(zero,'data-vector-angle').length,0,'A zero vector never acquires a fake0°arc');assert.equal(JSON.parse(zero.answer.value).angle,'∅');
const invalid=mount({...spec,source:{...spec.source,A:['NaN','0']}});assert(invalid.host.textContent.includes('Не удалось'));
[first,zero,invalid].forEach(widget=>widget.dispose());
console.log('vector geometry widget: source arrows, full own transfers, minor/reflex arcs, no automatic angle, zero vectors, exact drafts, reset and expiry passed');
const operationsSpec={kind:'vector_geometry',mode:'operations',scalar:'-1/2',source:{A:['0','0'],B:['2','-1'],C:['1','2'],D:['-2','6'],O:['5','-2']},fields:['xSum','ySum','xScaled','yScaled','xDifference','yDifference','xS','yS','xT','yT','xW','yW'].map(number)};
const operations=mount(operationsSpec);assert(Object.values(JSON.parse(operations.answer.value)).every(value=>value===''));assert.equal(nodes(operations,'data-vector-endpoint').length,0);assert(operations.host.textContent.includes('OS,OT,OW'));
for(const [key,value] of Object.entries({xSum:'-1',ySum:'3',xScaled:'-1',yScaled:'1/2',xDifference:'5',yDifference:'-5'}))operations.change(key,value);
assert.equal(nodes(operations,'data-vector-endpoint').length,0,'Typed components must not fill or compute the three own arrow endpoints');
for(const [key,value] of Object.entries({xS:'4',yS:'1',xT:'4',yT:'-3/2',xW:'10',yW:'-7'}))operations.change(key,value);
assert.equal(nodes(operations,'data-vector-student').length,3);assert.equal(nodes(operations,'data-vector-endpoint').length,3);assert.equal(nodes(operations,'data-vector-angle').length,0);
const sumPoint=nodes(operations,'data-vector-endpoint').find(node=>attr(node,'data-vector-endpoint')==='S');const position=[attr(sumPoint,'cx'),attr(sumPoint,'cy')];
operations.change('xSum','99');const sameSum=nodes(operations,'data-vector-endpoint').find(node=>attr(node,'data-vector-endpoint')==='S');assert.deepEqual([attr(sameSum,'cx'),attr(sameSum,'cy')],position,'Component error is preserved without repairing or moving the independently authored endpoint');assert.equal(JSON.parse(operations.answer.value).xSum,'99');
const operationsDraft=operations.answer.value,operationsRestored=mount(operationsSpec,operationsDraft);assert.equal(operationsRestored.answer.value,operationsDraft);assert.equal(nodes(operationsRestored,'data-vector-student').length,3);
operationsRestored.fieldset.disabled=true;operationsRestored.change('xS','999');operationsRestored.reset();assert.equal(operationsRestored.answer.value,operationsDraft);operationsRestored.fieldset.disabled=false;operationsRestored.dispose();operationsRestored.change('xS','888');assert.equal(operationsRestored.answer.value,operationsDraft);
const basisSpec={kind:'vector_geometry',mode:'basis',source:{A:['0','0'],B:['2','1'],C:['3','0'],D:['2','3'],E:['-2','1'],F:['3','0'],O:['1','1']},fields:['lambda','mu'].map(number)};
const basis=mount(basisSpec);assert.deepEqual(JSON.parse(basis.answer.value),{lambda:'',mu:''});assert.equal(nodes(basis,'data-vector-source').length,3);assert.equal(nodes(basis,'data-vector-endpoint').length,0);assert(basis.host.textContent.includes('САМИ два коэффициента'));
basis.change('lambda','2');basis.change('mu','-1');assert.deepEqual(JSON.parse(basis.answer.value),{lambda:'2',mu:'-1'});assert.equal(nodes(basis,'data-vector-source').length,3);assert.equal(nodes(basis,'data-vector-student').length,0);
operations.reset();assert.equal(nodes(operations,'data-vector-endpoint').length,0);assert(Object.values(JSON.parse(operations.answer.value)).every(value=>value===''));[operations,basis].forEach(widget=>widget.dispose());
console.log('vector actions widget: all three own results, independent raw components/endpoints, full basis pair, source w, no prefill, drafts, reset and expiry passed');
