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
vm.createContext(context);['function-exercise','triangle-construction'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));const api=context.window.ReplayTriangleConstruction;
const number=(key)=>({key,kind:'number',label:key});
const spec={kind:'triangle_construction',construction:'median',source:{A:['0','2*sqrt(3)'],B:['-2','0'],C:['2','0']},fields:[number('xP'),number('yP'),{key:'coincide',kind:'choice',label:'Совпадение?',options:[{value:'yes',label:'Да'},{value:'no',label:'Нет'}]}],drawn:[{from:{fixed:'A'},to:{x:'xP',y:'yP'}}]};
function mount(value=spec,draft=''){
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));const dispose=api.mount(host,value,answer);
  return {host,answer,drafts,dispose,get svg(){return all(host).find(node=>node.tagName==='SVG');},get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);assert(input);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const nodes=(widget,key)=>all(widget.svg).filter(node=>attr(node,key)!==undefined);
for(const [raw,value] of [['0',0],['-3/2',-1.5],['sqrt(3)/2',Math.sqrt(3)/2],['2*sqrt(3)',2*Math.sqrt(3)],['-(sqrt(5)+1)/2',-(Math.sqrt(5)+1)/2],['−0,5',-.5],['2^3',8],['-2^2',-4],['2^-2',.25]])assert(Math.abs(api.previewNumber(raw)-value)<1e-10);
for(const raw of ['','NaN','Infinity','1/0','sqrt(-1)','sqrt(4)+process.exit()','globalThis.hacked=1','2^99','1e3','2sqrt(3)','('.repeat(30)+'1'+')'.repeat(30),'1'.repeat(121)])assert.equal(api.previewNumber(raw),null,raw);
assert.equal(globalThis.hacked,undefined);
const median=mount();assert.deepEqual(JSON.parse(median.answer.value),{xP:'',yP:'',coincide:''});assert.equal(median.drafts.length,0);assert.equal(nodes(median,'data-construction-student').length,0);assert.equal(nodes(median,'data-source-point').length,3);assert(median.host.textContent.includes('sqrt(3)'));
const source=Object.fromEntries(nodes(median,'data-source-point').map(node=>[attr(node,'data-source-point'),[Number(attr(node,'cx')),Number(attr(node,'cy'))]]));
assert(Math.abs(Math.hypot(source.A[0]-source.B[0],source.A[1]-source.B[1])-Math.hypot(source.B[0]-source.C[0],source.B[1]-source.C[1]))<1e-8,'The equilateral triangle remains equilateral in pixel coordinates');
median.change('xP','0');assert.equal(nodes(median,'data-construction-point').length,0);median.change('yP','0');median.change('coincide','yes');assert.equal(nodes(median,'data-construction-student').length,1);assert.equal(nodes(median,'data-construction-point').length,1);assert(median.drafts.some(event=>event.target===median.answer));
median.change('xP','sqrt(3)/2');assert.equal(JSON.parse(median.answer.value).xP,'sqrt(3)/2','Preview approximation never replaces the exact submitted string');assert.equal(nodes(median,'data-construction-point').length,1);assert(median.host.textContent.includes('sqrt(3)/2'));
median.change('xP','sqrt(-1)');assert.equal(JSON.parse(median.answer.value).xP,'sqrt(-1)');assert.equal(nodes(median,'data-construction-point').length,0,'Invalid coordinates do not create a silently correct point');
median.change('xP','0');const draft=median.answer.value;const restored=mount(spec,draft);assert.equal(restored.answer.value,draft);assert.equal(nodes(restored,'data-construction-student').length,1);
const perpSpec={...spec,construction:'perp_bisector',fields:['xP','yP','xQ','yQ'].map(number),drawn:[{from:{x:'xP',y:'yP'},to:{x:'xQ',y:'yQ'},infinite:true}]};
const perp=mount(perpSpec);[['xP','0'],['yP','0'],['xQ','0'],['yQ','3']].forEach(([key,value])=>perp.change(key,value));const line=nodes(perp,'data-construction-student')[0];assert(line);assert.equal(attr(line,'x1'),attr(line,'x2'));assert.equal(attr(line,'y1'),'365');assert.equal(attr(line,'y2'),'25','An infinite perpendicular bisector is drawn across the whole viewport');
perp.change('yQ','0');assert.equal(nodes(perp,'data-construction-student').length,0,'Identical points do not define a line');
const altSpec={kind:'triangle_construction',construction:'all_altitudes',source:{A:['-2','3'],B:['0','0'],C:['6','0']},fields:['xH','yH','xI','yI','xJ','yJ'].map(number),drawn:[{from:{fixed:'A'},to:{x:'xH',y:'yH'}},{from:{fixed:'B'},to:{x:'xI',y:'yI'}},{from:{fixed:'C'},to:{x:'xJ',y:'yJ'}}]};
const alt=mount(altSpec);assert.equal(nodes(alt,'data-construction-extension').length,3);assert.equal(nodes(alt,'data-construction-student').length,0);
Object.entries({xH:'-2',yH:'0',xI:'54/73',yI:'144/73',xJ:'24/13',yJ:'-36/13'}).forEach(([key,value])=>alt.change(key,value));assert.equal(nodes(alt,'data-construction-student').length,3);assert.equal(nodes(alt,'data-construction-point').length,3);
const before=restored.answer.value;restored.fieldset.disabled=true;restored.change('xP','99');restored.reset();assert.equal(restored.answer.value,before);restored.fieldset.disabled=false;restored.dispose();restored.change('xP','88');assert.equal(restored.answer.value,before,'Expired and disposed controls cannot mutate saved coordinates');
median.reset();assert.deepEqual(JSON.parse(median.answer.value),{xP:'',yP:'',coincide:''});assert.equal(nodes(median,'data-construction-student').length,0);assert.equal(nodes(median,'data-source-point').length,3);
const malformed=mount({...spec,source:{A:['NaN','1'],B:['0','0'],C:['1','1']}});assert(malformed.host.textContent.includes('Не удалось'));
[median,perp,alt,malformed].forEach(widget=>widget.dispose());
console.log('triangle construction widget: exact raw radicals, safe preview parsing, common scale, complete lines, three altitudes, drafts, reset and expiry passed');
