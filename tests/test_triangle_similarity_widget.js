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
vm.createContext(context);['function-exercise','geometry-question','triangle-similarity'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));const api=context.window.ReplayTriangleSimilarity;
const choice=(key,options)=>({key,kind:'choice',label:key,options:options.map(value=>({value,label:value}))});
const spec={kind:'triangle_similarity',fields:[{key:'maps',kind:'roots',label:'Все соответствия'},choice('conclusion',['yes','no','unknown']),choice('rule',['AA','SAS','SSS','right_hyp_leg','none']),{key:'facts',kind:'roots',label:'Данные предпосылки'},...['scale','d','e','f'].map(key=>({key,kind:'number',label:key}))],geometryDiagram:{type:'triangle',points:{A:[-5,0],B:[-1,0],C:[-3,3],D:[1,0],E:[5,0],F:[3,3]},segments:[{from:'A',to:'B',label:'2'},{from:'B',to:'C',label:'1'},{from:'C',to:'A',label:'sqrt(3)'},{from:'D',to:'E',label:'?'},{from:'E',to:'F',label:'3'},{from:'F',to:'D',label:'?'}],angles:[{vertex:'A',from:'B',to:'C',label:'30°'},{vertex:'D',from:'E',to:'F',label:'30°'}],notes:['Неизвестные размеры не измеряются по схеме.']}};
function mount(draft=''){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));const dispose=api.mount(host,spec,answer);
  return {host,answer,drafts,dispose,get svg(){return all(host).find(node=>node.tagName==='SVG');},get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const first=mount();assert.deepEqual(JSON.parse(first.answer.value),Object.fromEntries(spec.fields.map(field=>[field.key,''])));assert.equal(first.drafts.length,0);assert(first.host.textContent.includes('собственный сертификат'));assert(first.host.textContent.includes('sqrt(3)'));
assert.equal(all(first.svg).filter(node=>attr(node,'data-geometry-point')).length,6);assert.equal(all(first.svg).filter(node=>attr(node,'data-geometry-segment')!==undefined).length,6);const condition=first.svg.textContent;
for(const [key,value] of Object.entries({maps:'1;3',conclusion:'yes',rule:'AA',facts:'1;2',scale:'3',d:'3',e:'3*sqrt(3)',f:'6'}))first.change(key,value);
assert.deepEqual(JSON.parse(first.answer.value),{maps:'1;3',conclusion:'yes',rule:'AA',facts:'1;2',scale:'3',d:'3',e:'3*sqrt(3)',f:'6'});assert.equal(first.svg.textContent,condition,'Proof input never reveals or alters missing diagram measurements');assert(first.drafts.some(event=>event.target===first.answer));
first.change('rule','SAS');assert.equal(JSON.parse(first.answer.value).facts,'1;2','Changing a theorem cannot silently fill its correct premise list');first.change('facts','6');assert.equal(JSON.parse(first.answer.value).facts,'6','An incorrect certificate stays entered for server validation');
first.change('conclusion','unknown');first.change('scale','∅');first.change('e','∅');const draft=first.answer.value;const restored=mount(draft);assert.equal(restored.answer.value,draft);assert.equal(restored.svg.textContent,condition);
const before=restored.answer.value;restored.fieldset.disabled=true;restored.change('rule','AA');restored.reset();assert.equal(restored.answer.value,before);restored.fieldset.disabled=false;restored.dispose();restored.change('facts','1;2');assert.equal(restored.answer.value,before);
first.reset();assert(Object.values(JSON.parse(first.answer.value)).every(value=>value===''));assert.equal(first.svg.textContent,condition);first.dispose();
const bad=mount('broken');assert(Object.values(JSON.parse(bad.answer.value)).every(value=>value===''));bad.dispose();
console.log('triangle similarity widget: labelled source data, independent premise inputs, exact roots/unknowns, drafts, reset and expiry passed');
