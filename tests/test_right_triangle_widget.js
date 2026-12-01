'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
vm.createContext(context);['function-exercise','geometry-question','right-triangle'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));const api=context.window.ReplayRightTriangle;
const spec={kind:'right_triangle',mode:'exact',fields:[{key:'possible',kind:'choice',label:'Допустимо?',options:[{value:'yes',label:'Да'},{value:'no',label:'Нет'}]},...['a','b','c','alpha','beta','sin','cos','tg','ctg'].map(key=>({key,kind:'number',label:key}))],geometryDiagram:{type:'triangle',points:{A:[3,0],B:[0,4],C:[0,0]},segments:[{from:'B',to:'C',label:'a=1'},{from:'C',to:'A',label:'b=2'},{from:'A',to:'B',label:'c=?'}],angles:[{vertex:'C',from:'A',to:'B',label:'90°',right:true},{vertex:'A',from:'C',to:'B',label:'α'}]}};
function mount(value=spec,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));const dispose=api.mount(host,value,answer);
  return {host,answer,dispose,drafts,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},get svg(){return all(host).find(node=>node.tagName==='SVG');},change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const first=mount();assert(Object.values(JSON.parse(first.answer.value)).every(value=>value===''));assert.equal(first.drafts.length,0);assert(first.host.textContent.includes('Точный режим'));assert(first.host.textContent.includes('sqrt(5)/5'));const source=first.svg.textContent;
const complete={possible:'yes',a:'1',b:'2',c:'sqrt(5)',alpha:'26.57',beta:'63.43',sin:'sqrt(5)/5',cos:'2*sqrt(5)/5',tg:'1/2',ctg:'2'};
Object.entries(complete).forEach(([key,value])=>first.change(key,value));assert.deepEqual(JSON.parse(first.answer.value),complete);assert.equal(first.svg.textContent,source,'Solving fields never replace unknowns in the given diagram');assert(first.drafts.some(event=>event.target===first.answer));
first.change('possible','no');assert.equal(JSON.parse(first.answer.value).c,'sqrt(5)','Choosing impossible must not silently fill or erase the rest of the learner answer');for(const key of Object.keys(complete).filter(key=>key!=='possible'))first.change(key,'∅');
const draft=first.answer.value,restored=mount(spec,draft);assert.equal(restored.answer.value,draft);assert(Object.entries(JSON.parse(draft)).every(([key,value])=>key==='possible'||value==='∅'));
restored.fieldset.disabled=true;restored.change('ctg','99');restored.reset();assert.equal(restored.answer.value,draft);restored.fieldset.disabled=false;restored.dispose();restored.change('ctg','88');assert.equal(restored.answer.value,draft);
const approx=mount({...spec,mode:'approx'});assert(approx.host.textContent.includes('Численный режим'));assert(approx.host.textContent.includes('до0.001'));assert(approx.host.textContent.includes('до0.0001'));approx.change('a','6.018');assert.equal(JSON.parse(approx.answer.value).a,'6.018');
const funcs=mount({...spec,mode:'functions',fields:spec.fields.filter(field=>!['a','b','c'].includes(field.key))});assert(!Object.keys(JSON.parse(funcs.answer.value)).some(key=>['a','b','c'].includes(key)),'Unknown absolute scale is not invented in a one-function problem');
first.reset();assert(Object.values(JSON.parse(first.answer.value)).every(value=>value===''));assert.equal(first.svg.textContent,source);[first,approx,funcs].forEach(widget=>widget.dispose());
console.log('right triangle widget: full manual fields, exact roots, explicit precision, impossible answers, missing scale, drafts, reset and expiry passed');
