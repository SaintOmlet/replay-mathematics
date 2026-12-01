'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this.value='';this._text='';this.disabled=false;}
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
vm.createContext(context);['function-exercise','observations-exercise'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const api=context.window.ReplayObservationsExercise;
const spec={kind:'observations',minObservations:6,maxObservations:24,maxVariants:8};
function mount(value=spec,draft='') {
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({value:answer.value,target:event.target}));const dispose=api.mount(host,value,answer);
  return {host,answer,drafts,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    node(key,value){return all(host).find(node=>attr(node,key)===String(value));},
    input(key,value,text){const node=this.node(key,value);assert(node,[key,value]);node.value=text;node.dispatchEvent(new UIEvent('input',{bubbles:true}));},
    click(key,value){this.node(key,value).dispatchEvent(new UIEvent('click'));}};
}
const first=mount();
const blank={topic:'',method:'',values:['','','','','',''],table:[{value:'',count:'',relative:''}],total:''};
assert.deepEqual(JSON.parse(first.answer.value),blank);assert.equal(first.drafts.length,0);assert(first.host.textContent.includes('реальное происхождение'));
assert.equal(first.node('data-observations-field','method').tagName,'TEXTAREA');
first.input('data-observations-field','topic','Длины безымянных отрезков, см');first.input('data-observations-field','method','Измеряю шесть отрезков одной линейкой последовательно.');
['1','2','1','3','2','1'].forEach((value,index)=>first.input('data-observation-value',index,value));
let saved=JSON.parse(first.answer.value);assert.equal(saved.total,'');assert.deepEqual(saved.table,[{value:'',count:'',relative:''}],'Recording data must never auto-compute the learner table');
first.click('data-observations-add','row');first.click('data-observations-add','row');
[{value:'1',count:'3',relative:'1/2'},{value:'2',count:'2',relative:'1/3'},{value:'3',count:'1',relative:'1/6'}].forEach((row,index)=>Object.entries(row).forEach(([key,value])=>first.input('data-frequency-input',index+':'+key,value)));
first.input('data-observations-field','total','6');const complete=JSON.parse(first.answer.value);assert.equal(complete.table.length,3);assert.equal(complete.table[1].relative,'1/3');
assert(first.drafts.some(event=>event.target===first.answer),'Raw answer is saved through a bubbling hidden input event');
const restored=mount(spec,first.answer.value);assert.deepEqual(JSON.parse(restored.answer.value),complete);
assert.equal(restored.node('data-frequency-input','1:relative').value,'1/3');
first.click('data-observations-add','value');saved=JSON.parse(first.answer.value);assert.equal(saved.values.length,7);assert.equal(saved.values[6],'');assert.equal(saved.total,'6');
first.input('data-observation-value',6,'-3/2');first.click('data-observation-delete',0);saved=JSON.parse(first.answer.value);assert.deepEqual(saved.values,['2','1','3','2','1','-3/2']);assert.deepEqual(saved.table,complete.table,'Deleting an observation cannot silently repair the entered table');
first.input('data-frequency-input','0:count','');const invalidDraft=first.answer.value;const invalidRestore=mount(spec,invalidDraft);assert.equal(invalidRestore.answer.value,invalidDraft,'Blank invalid cells survive draft restoration');
first.click('data-frequency-delete',1);assert.equal(JSON.parse(first.answer.value).table.length,2);assert.equal(JSON.parse(first.answer.value).values.length,6);
const before=restored.answer.value;restored.fieldset.disabled=true;restored.input('data-observation-value',0,'99');restored.input('data-observations-field','method','changed');restored.click('data-observations-add','row');restored.click('data-frequency-delete',0);restored.click('data-observations-reset','true');assert.equal(restored.answer.value,before,'All controls and stale events obey expiry');
restored.fieldset.disabled=false;restored.dispose();restored.input('data-observation-value',0,'33');restored.click('data-observations-reset','true');assert.equal(restored.answer.value,before,'Disposal removes live handlers');
first.click('data-observations-reset','true');assert.deepEqual(JSON.parse(first.answer.value),blank);first.dispose();invalidRestore.dispose();
for(const draft of ['broken','null','[]','{}',JSON.stringify({...blank,values:[1]}),JSON.stringify({...blank,extra:'wrong'}),JSON.stringify({...blank,table:[{value:'1',count:1,relative:'1'}]})]) {
  const broken=mount(spec,draft);assert.deepEqual(JSON.parse(broken.answer.value),blank);broken.dispose();
}
const limits=mount();for(let i=0;i<30;i++)limits.click('data-observations-add','value');for(let i=0;i<10;i++)limits.click('data-observations-add','row');assert.equal(JSON.parse(limits.answer.value).values.length,24);assert.equal(JSON.parse(limits.answer.value).table.length,8);assert(limits.node('data-observations-add','value').disabled);limits.dispose();
const fields=[{key:'count',kind:'number',label:'Твой ответ'}];
const polygon=mount({kind:'function',fields,statisticsDiagram:{kind:'polygon',xLabel:'Значение x',yLabel:'Абсолютная частота',points:[[-3,2],[0,0],[4,5]],headers:['Вариант','Частота'],rows:[['-3','2'],['0','0'],['4','5']]}});
const source=all(polygon.host).find(node=>node.tagName==='SVG');assert.equal(all(source).filter(node=>attr(node,'data-statistics-segment')).length,2,'A statistical polygon connects adjacent frequency points');assert.equal(all(source).filter(node=>attr(node,'data-statistics-point')!==undefined).length,3);assert.equal(JSON.parse(polygon.answer.value).count,'');
const sourceBefore=source.textContent;polygon.input('data-function-field','count','99');assert.equal(source.textContent,sourceBefore,'Entered answers cannot change the given unknown distribution');assert(polygon.host.textContent.includes('Точные исходные данные'));assert(all(polygon.host).some(node=>node.tagName==='CAPTION'));
const histogram=mount({kind:'function',fields,statisticsDiagram:{kind:'histogram',xLabel:'Интервалы x',yLabel:'Плотность h',bins:[{left:-2,right:-1,height:6},{left:-1,right:2,height:2}],headers:['Интервал','Плотность'],rows:[['[-2;-1)','6'],['[-1;2]','2']]}});
const bars=all(histogram.host).filter(node=>attr(node,'data-statistics-bin')!==undefined);assert.equal(bars.length,2);assert(Math.abs(Number(attr(bars[1],'width'))/Number(attr(bars[0],'width'))-3)<1e-9,'Histogram widths are proportional to numerical interval widths');
assert(Math.abs(Number(attr(bars[0],'height'))/Number(attr(bars[1],'height'))-3)<1e-9);assert(Math.abs(Number(attr(bars[0],'height'))*Number(attr(bars[0],'width'))-Number(attr(bars[1],'height'))*Number(attr(bars[1],'width')))<1e-7,'Equal frequencies have equal areas despite unequal heights');
assert.equal(Number(attr(bars[0],'x'))+Number(attr(bars[0],'width')),Number(attr(bars[1],'x')),'Adjacent histogram bins touch');
const chartSvg=all(histogram.host).find(node=>node.tagName==='SVG');assert(attr(chartSvg,'aria-label').includes('площадям'));
const table=mount({kind:'function',fields,statisticsDiagram:{kind:'table',headers:['x','f'],rows:[['1','3'],['2','4']]}});assert.equal(all(table.host).filter(node=>node.tagName==='SVG').length,0);assert.equal(all(table.host).filter(node=>node.tagName==='TABLE').length,1);
polygon.dispose();histogram.dispose();table.dispose();
console.log('observations widget: own raw data, manual full table, row deletion, drafts, reset, expiry and readonly statistical charts passed');
