'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs');
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  async emit(type){for(const fn of this.events.get(type)||[])await fn({target:this});}
}
const all=node=>[node,...node.children.flatMap(all)];
let calls=[],released=0;
const context={window:{ReplayFunctionExercise:{mount:(form,spec,answer)=>{assert.equal(spec.kind,'calculator');return ()=>released++;}}},AbortController,
  document:{createElement:tag=>new Element(tag)},fetch:async(path,options)=>{calls.push([path,options]);return {ok:true,json:async()=>({display:'6.25E-1',mantissa:'6.25',exponent:-1})};}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/calculator-exercise.js','utf8'),context);
function mount(){const host=new Element('div'),answer=new Element('input');answer.value='raw answer draft';const dispose=context.window.ReplayCalculatorExercise.mount(host,{kind:'calculator'},answer);return {host,answer,dispose,input:all(host).find(n=>n.tagName==='INPUT'),button:all(host).find(n=>n.tagName==='BUTTON'),tool:all(host).find(n=>n.tagName==='FIELDSET'),output:all(host).find(n=>n.attributes.get('role')==='status')};}
(async()=>{
  const widget=mount();await widget.button.emit('click');assert.equal(calls.length,0);assert(widget.output.textContent.includes('Сначала'));
  widget.input.value='(2+3)/8';await widget.button.emit('click');assert.equal(calls[0][0],'/api/tools/calculate');assert.equal(JSON.parse(calls[0][1].body).expression,'(2+3)/8');assert(widget.output.textContent.includes('6.25E-1'));assert.equal(widget.answer.value,'raw answer draft');
  let complete;context.fetch=()=>new Promise(resolve=>{complete=resolve;});const pending=widget.button.emit('click');widget.input.value='1/0';await widget.input.emit('input');complete({ok:true,json:async()=>({display:'OLD',exponent:1})});await pending;assert(!widget.output.textContent.includes('OLD'));
  context.fetch=async()=>({ok:false,json:async()=>({error:'Деление на0'})});await widget.button.emit('click');assert(widget.output.textContent.includes('Деление на0'));
  widget.tool.disabled=true;const total=calls.length;await widget.button.emit('click');assert.equal(calls.length,total);widget.dispose();await widget.input.emit('input');assert.equal(released,1);
  console.log('calculator widget: real request, exact raw input, manual answer transfer, stale response, errors, expiry and cleanup passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
