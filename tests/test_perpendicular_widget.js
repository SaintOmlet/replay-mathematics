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
vm.createContext(context);['function-exercise','triangle-construction','incidence-construction','perpendicular-certificate'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const number=key=>({key,kind:'number',label:key});
const spec={kind:'perpendicular_construction',mode:'on',source:{A:['1','0'],B:['1','4'],P:['1','2']},lines:[['A','B']],ownPaths:[{from:'P',to:'H',kind:'segment'}],fields:[...['a','b','c','xH','yH','xQ','yQ'].map(number),{key:'position',kind:'choice',label:'Расположение P',options:[{value:'on',label:'На прямой'},{value:'off',label:'Вне прямой'}]}]};
function mount(source=spec,draft='',proof=false){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const updates=[];form.addEventListener('input',event=>updates.push(event));
  const dispose=(proof?context.window.ReplayPerpendicularCertificate:context.window.ReplayIncidenceConstruction).mount(host,source,answer);
  return {host,answer,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},get svg(){return all(host).find(node=>node.tagName==='SVG');},
    change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const native=mount();assert.equal(native.updates.length,0);assert(Object.values(JSON.parse(native.answer.value)).every(value=>value===''));assert.equal(all(native.svg).filter(node=>attr(node,'data-incidence-own-point')).length,0);
assert.equal(all(native.svg).filter(node=>attr(node,'data-incidence-source-line')).length,1);
const answer={a:'0',b:'1',c:'-2',xH:'1',yH:'2',xQ:'3',yQ:'2',position:'on'};Object.entries(answer).forEach(([key,value])=>native.change(key,value));assert.deepEqual(JSON.parse(native.answer.value),answer);
const own=all(native.svg).find(node=>attr(node,'data-incidence-own-line'));assert(own);assert.equal(Number(attr(own,'y1')),Number(attr(own,'y2')),'Own perpendicular to vertical AB is horizontal');
assert.equal(all(native.svg).filter(node=>attr(node,'data-incidence-own-point')).length,2);assert(native.host.textContent.includes('H=(1;2)'));assert(native.updates.some(event=>event.target===native.answer));
const restored=mount(spec,native.answer.value);assert.equal(restored.answer.value,native.answer.value);restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('a','99');restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.change('a','88');assert.equal(restored.answer.value,expired);
native.change('a','0');native.change('b','0');assert(!all(native.svg).some(node=>attr(node,'data-incidence-own-line')),'Zero normal is not drawn as a line');assert.equal(JSON.parse(native.answer.value).b,'0','Invalid line coefficients are not repaired');
native.reset();assert(Object.values(JSON.parse(native.answer.value)).every(value=>value===''));
const proofSpec={kind:'perpendicular_certificate',mode:'existence',given:{p:1,q:1},fields:[...['denominator','parameterNumerator','xNumerator','yNumerator','incidenceResidual','perpendicularResidual'].map(key=>({key,kind:'expression',label:key,variables:['a','b','c','d']})),...['nonzero','representation','conclusion','scope'].map(key=>({key,kind:'choice',label:key,options:[{value:'all',label:'Общее обоснование'},{value:'samples',label:'Примеры'}]}))]};
const proof=mount(proofSpec,'',true);assert.equal(proof.updates.length,0);assert.equal(Object.keys(JSON.parse(proof.answer.value)).length,10);assert(Object.values(JSON.parse(proof.answer.value)).every(value=>value===''));
assert(proof.host.textContent.includes('формальные координаты'));assert(proof.host.textContent.includes('знаменатель D вводится отдельно'));assert(proof.host.textContent.includes('числовые пробы не заменяют тождеств'));
proof.change('denominator','a^2+b^2');proof.change('parameterNumerator','a*c+b*d');proof.change('xNumerator','a*(a*c+b*d)');proof.change('yNumerator','b*(a*c+b*d)');proof.change('incidenceResidual','0');proof.change('perpendicularResidual','0');for(const key of ['nonzero','representation','conclusion','scope'])proof.change(key,'all');
const proofDraft=proof.answer.value;assert.equal(JSON.parse(proofDraft).xNumerator,'a*(a*c+b*d)');assert.equal(mount(proofSpec,proofDraft,true).answer.value,proofDraft);
proof.fieldset.disabled=true;proof.change('denominator','0');proof.reset();assert.equal(proof.answer.value,proofDraft);proof.fieldset.disabled=false;proof.reset();assert(Object.values(JSON.parse(proof.answer.value)).every(value=>value===''));
[native,proof].forEach(widget=>widget.dispose());
console.log('perpendicular widgets: native own line/foot/second point including on-line case, no repairs, universal proof numerator fields, raw drafts, reset, expiry and cleanup passed');
