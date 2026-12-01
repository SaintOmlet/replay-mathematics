'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this.checked=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}
  get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const attr=(node,key)=>node.attributes.get(key);
const all=node=>node.children.flatMap(child=>[child,...all(child)]);
const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{
  assert.equal(ns,'http://www.w3.org/2000/svg');const node=new Element(tag);
  Object.defineProperty(node,'className',{get:()=>({baseVal:node.attributes.get('class')||''})});
  return node;
}}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/symmetry-exercise.js','utf8'),context);
const api=context.window.ReplaySymmetryExercise;
const spec={kind:'symmetry',n:6,rotationDegrees:17,cx:2.5,cy:-1.5,radius:4,requireRotations:true};
function mount(value=spec,draft='') {
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));
  const dispose=api.mount(host,value,answer);
  return {host,answer,drafts,dispose,get svg(){return all(host).find(node=>node.tagName==='SVG');},get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    node(key,value='true'){return all(host).find(node=>attr(node,key)===String(value));},
    add(){this.node('data-symmetry-add').dispatchEvent(new UIEvent('click'));},
    select(index,endpoint,value){const select=this.node('data-symmetry-axis-input',index+':'+endpoint);select.value=value;select.dispatchEvent(new UIEvent('change',{bubbles:true}));},
    turn(k,checked){const control=this.node('data-symmetry-turn',k);control.checked=checked;control.dispatchEvent(new UIEvent('change',{bubbles:true}));},
    central(value){const control=this.node('data-graph-parameter','central');control.value=value;control.dispatchEvent(new UIEvent('change',{bubbles:true}));}};
}
const axes=widget=>all(widget.svg).filter(node=>attr(node,'data-symmetry-axis')!==undefined);
const first=mount();assert.deepEqual(JSON.parse(first.answer.value),{axes:[],turns:[],central:''});assert.equal(first.drafts.length,0);assert.equal(axes(first).length,0,'The task gives no preselected answer axes');
const polygon=all(first.svg).find(node=>attr(node,'data-symmetry-polygon'));
const vertices=attr(polygon,'points').split(' ').map(pair=>pair.split(',').map(Number));
const lengths=vertices.map((p,i)=>Math.hypot(p[0]-vertices[(i+1)%vertices.length][0],p[1]-vertices[(i+1)%vertices.length][1]));
assert.ok(lengths.every(length=>Math.abs(length-lengths[0])<1e-9),'All polygon sides have equal pixel lengths: equal scale is mandatory');
const geometry=api.geometry(spec);
for(let i=0;i<spec.n;i++) {
  const a=geometry['V'+i],b=geometry['V'+(i+1)%spec.n],mid=geometry['M'+i];assert.equal(mid[0],(a[0]+b[0])/2);assert.equal(mid[1],(a[1]+b[1])/2);
}
assert.equal(all(first.svg).filter(node=>attr(node,'data-symmetry-landmark')).length,12);
assert.ok(first.host.textContent.includes('Метки и координаты'));assert.ok(all(first.svg).some(node=>node.textContent==='V0'));
first.add();assert.deepEqual(JSON.parse(first.answer.value).axes,[['','']]);assert.equal(axes(first).length,0);
first.select(0,0,'V0');assert.equal(axes(first).length,0);first.select(0,1,'V3');assert.equal(axes(first).length,1);
const drawn=axes(first)[0];assert.equal(attr(drawn,'stroke-dasharray'),'6 4');
assert.ok([attr(drawn,'x1'),attr(drawn,'y1'),attr(drawn,'x2'),attr(drawn,'y2')].every(value=>Number.isFinite(Number(value))));
first.select(0,1,'V1');assert.equal(axes(first).length,1,'A wrong chosen axis stays visible; it is not corrected to the true answer');
assert.deepEqual(JSON.parse(first.answer.value).axes,[['V0','V1']]);
first.select(0,1,'V0');assert.equal(axes(first).length,0,'Two identical landmarks do not define a straight line');
first.select(0,1,'V3');first.add();first.select(1,0,'M0');first.select(1,1,'M3');assert.equal(axes(first).length,2);
first.turn(1,true);first.turn(3,true);first.central('yes');
assert.deepEqual(JSON.parse(first.answer.value),{axes:[['V0','V3'],['M0','M3']],turns:['1','3'],central:'yes'});
assert.ok(first.drafts.some(event=>event.target===first.answer),'Hidden input bubbles into normal draft storage');
const restored=mount(spec,first.answer.value);assert.deepEqual(JSON.parse(restored.answer.value),JSON.parse(first.answer.value));assert.equal(axes(restored).length,2);
restored.node('data-symmetry-remove',0).dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(restored.answer.value).axes,[['M0','M3']]);assert.equal(axes(restored).length,1);
const before=first.answer.value;first.fieldset.disabled=true;first.select(0,0,'V2');first.turn(2,true);first.central('no');first.add();first.node('data-symmetry-remove',0).dispatchEvent(new UIEvent('click'));first.node('data-symmetry-reset').dispatchEvent(new UIEvent('click'));assert.equal(first.answer.value,before,'Expired controls and stale events cannot mutate the saved answer');
first.fieldset.disabled=false;first.dispose();first.add();first.central('no');assert.equal(first.answer.value,before,'Disposal removes all live event handlers');
restored.node('data-symmetry-reset').dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(restored.answer.value),{axes:[],turns:[],central:''});assert.equal(axes(restored).length,0);restored.dispose();
for(const raw of ['broken','[]','null','{}','{"axes":[],"turns":[]}',JSON.stringify({axes:[],turns:[],central:'yes',extra:1}),JSON.stringify({axes:'3',turns:[],central:'yes'})]) {
  const bad=mount(spec,raw);assert.deepEqual(JSON.parse(bad.answer.value),{axes:[],turns:[],central:''});bad.dispose();
}
const invalid=mount(spec,JSON.stringify({axes:[['V99','M2']],turns:['99'],central:'unknown'}));assert.deepEqual(JSON.parse(invalid.answer.value),{axes:[['','M2']],turns:[],central:''});assert.equal(axes(invalid).length,0);invalid.dispose();
const triangle=mount({...spec,n:3});for(let i=0;i<4;i++)triangle.add();assert.equal(JSON.parse(triangle.answer.value).axes.length,3);assert.equal(triangle.node('data-symmetry-add').disabled,true);triangle.dispose();
const broken=mount({...spec,n:2});assert.match(broken.host.textContent,/Не удалось/);broken.dispose();
console.log('symmetry widget: equal scale, midpoints, own axes, rotations, raw drafts, reset, expiry and disposal passed');
