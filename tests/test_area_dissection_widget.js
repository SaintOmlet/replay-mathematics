'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this._type='';}
  set type(value){if(this.tagName==='TEXTAREA')throw new TypeError('HTMLTextAreaElement.type is read-only');this._type=value;}get type(){return this.tagName==='TEXTAREA'?'textarea':this._type;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>{child.parentNode=null;});this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/input-help.js','utf8'),context);vm.runInContext(readFileSync('frontend/area-dissection.js','utf8'),context);
const tasks=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import area_dissection_stage4 as M;print(json.dumps([f(2,7) for f in M.FAMILIES[M.TOPIC_ID]]))"],{encoding:'utf8'}));
function mount(source,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push(event));const dispose=context.window.ReplayAreaDissection.mount(host,source,answer);
  return{host,answer,updates,dispose,get fieldset(){return all(host).find(n=>n.tagName==='FIELDSET');},
    find(attribute,value){return all(host).find(n=>attr(n,attribute)===String(value));},
    piece(index,key,value){const input=all(host).find(n=>attr(n,'data-area-piece')===String(index)&&attr(n,'data-area-field')===key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    proof(key,value){const input=this.find('data-area-proof',key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    click(text){const button=all(host).find(n=>n.tagName==='BUTTON'&&n.textContent===text);assert(button,text);button.dispatchEvent(new UIEvent('click'));}};
}
for(const task of tasks){
  const spec=task.response,data=JSON.parse(task.answer),widget=mount(spec);
  assert.equal(widget.updates.length,0);const initial=JSON.parse(widget.answer.value);assert.equal(initial.pieces.length,2);assert(initial.pieces.every(piece=>Object.values(piece).every(value=>value==='')));assert(Object.values(initial.proof).every(value=>value===''));
  const charts=all(widget.host).filter(n=>n.tagName==='SVG');assert.equal(charts.length,spec.sourceCopies+1);
  const helpPanels=all(widget.host).filter(n=>n.tagName==='DETAILS');assert.equal(helpPanels.length,2);assert(helpPanels.every(node=>!node.open));
  assert(helpPanels.every(node=>!all(node).some(child=>['INPUT','TEXTAREA','SELECT','SVG'].includes(child.tagName))),'Only instructions collapse; authored controls and plots stay visible');
  if(spec.given.mode==='rhombus'){
    const visibleDefinition=all(widget.host).find(node=>node.tagName==='P'&&node.textContent==='a,b — полные диагонали любого ромба, а не коэффициенты движения.');
    assert(visibleDefinition);for(let parent=visibleDefinition.parentNode;parent;parent=parent.parentNode)assert.notEqual(parent.tagName,'DETAILS');
  }
  assert(!all(widget.host).some(n=>attr(n,'data-area-student-piece')),'Nothing is supplied as the learner cut');
  assert(widget.host.textContent.includes('проверяются')===false);assert(widget.host.textContent.includes('Цветной рисунок показывает только твои части'));
  if(spec.given.mode==='rhombus')assert(widget.host.textContent.includes('ПОЛНЫЕ диагонали любого ромба'));
  if(spec.given.mode==='parallelogram_formula')assert(widget.host.textContent.includes('ОДНОГО параллелограмма'));
  while(JSON.parse(widget.answer.value).pieces.length<data.pieces.length)widget.click('Добавить свою часть');
  data.pieces.forEach((piece,index)=>Object.entries(piece).forEach(([key,value])=>widget.piece(index,key,value)));
  Object.entries(data.proof).forEach(([key,value])=>widget.proof(key,value));assert.deepEqual(JSON.parse(widget.answer.value),data);
  assert(widget.updates.some(event=>event.target===widget.answer));
  const sourcePieces=charts.slice(0,spec.sourceCopies).flatMap(svg=>all(svg).filter(n=>attr(n,'data-area-student-piece'))),targetPieces=all(charts.at(-1)).filter(n=>attr(n,'data-area-student-piece'));
  assert.equal(sourcePieces.length,data.pieces.length);assert.equal(targetPieces.length,data.pieces.length);
  const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
  const targetBefore=attr(targetPieces[0],'points');widget.piece(0,'a','2');assert.equal(JSON.parse(widget.answer.value).pieces[0].a,'2');
  const targetAfter=all(charts.at(-1)).find(n=>attr(n,'data-area-student-piece')==='1');assert.notEqual(attr(targetAfter,'points'),targetBefore,'Even wrong nonisometric input is previewed without auto-correction');
  assert(!attr(targetAfter,'points').includes('NaN'));
  const expired=restored.answer.value;restored.fieldset.disabled=true;restored.piece(0,'tx','99');restored.proof('units','length');restored.click('Добавить свою часть');restored.click('Удалить часть 1');restored.click('Очистить все части и вывод');assert.equal(restored.answer.value,expired,'Expiry freezes cuts, matrices, proof and add/remove/reset');
  restored.fieldset.disabled=false;restored.dispose();restored.piece(0,'tx','100');assert.equal(restored.answer.value,expired,'Cleanup detaches active part listeners');
  widget.click('Удалить часть 1');assert.equal(JSON.parse(widget.answer.value).pieces.length,data.pieces.length-1);
  widget.click('Добавить свою часть');assert.equal(JSON.parse(widget.answer.value).pieces.length,data.pieces.length);
  widget.click('Очистить все части и вывод');const cleared=JSON.parse(widget.answer.value);assert.equal(cleared.pieces.length,2);assert(cleared.pieces.every(piece=>Object.values(piece).every(value=>value==='')));assert(!all(widget.host).some(n=>attr(n,'data-area-student-piece')));widget.dispose();
}
const sample=tasks[3],bad=mount({...sample.response,sourceCopies:3});assert(bad.host.textContent.includes('Не удалось'));bad.dispose();
const invalidDraft=mount(sample.response,'not json');assert(Object.values(JSON.parse(invalidDraft.answer.value).proof).every(value=>value===''));invalidDraft.dispose();
const upper=mount(sample.response);for(let i=0;i<12;i++)upper.click('Добавить свою часть');assert.equal(JSON.parse(upper.answer.value).pieces.length,8);upper.dispose();
console.log('Area dissection widget: actual seven backend schemas, rhombus/full-parallelogram formula guidance, blank own cuts/matrices, proof drafts, wrong preview, add/remove bounds, expiry and cleanup passed');
