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
vm.createContext(context);['function-exercise','triangle-construction','triangle-centers'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const numbers=['xO','yO','R','xI','yI','r'];
const spec={kind:'triangle_centers',mode:'both',source:{A:['0','0'],B:['4','0'],C:['0','3']},fields:[
  {key:'possible',kind:'choice',label:'Существует?',options:[{value:'yes',label:'Да'},{value:'no',label:'Нет'}]},
  ...numbers.map(key=>({key,kind:'number',label:key})),
  ...['O','I'].map(name=>({key:'location'+name,kind:'choice',label:'Положение '+name,options:['inside','on_side','outside','none'].map(value=>({value,label:value}))})),
]};
function mount(source=spec,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push({target:event.target,raw:answer.value}));const dispose=context.window.ReplayTriangleCenters.mount(host,source,answer);
  return {host,answer,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},get svg(){return all(host).find(node=>node.tagName==='SVG');},
    get circles(){return all(host).filter(node=>attr(node,'data-authored-circle'));},get centers(){return all(host).filter(node=>attr(node,'data-authored-center'));},
    change(key,value){const control=all(host).find(node=>attr(node,'data-function-field')===key);assert(control,key);control.value=value;control.dispatchEvent(new UIEvent(control.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert.equal(widget.updates.length,0);assert.equal(widget.circles.length,0);assert.equal(widget.centers.length,0);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
assert(widget.host.textContent.includes('Форма ничего не строит за тебя'));assert.equal(attr(widget.svg,'viewBox'),'0 0 600 420');
widget.change('xO','2');assert.equal(widget.centers.length,0);widget.change('yO','3/2');assert.equal(widget.centers.length,1);assert.equal(widget.circles.length,0);
widget.change('R','0');assert.equal(widget.circles.length,0);widget.change('R','5/2');assert.equal(widget.circles.length,1);assert.equal(attr(widget.circles[0],'data-authored-circle'),'O');
const answer={possible:'yes',xO:'2',yO:'3/2',R:'5/2',xI:'1',yI:'1',r:'1',locationO:'on_side',locationI:'inside'};
Object.entries(answer).forEach(([key,value])=>widget.change(key,value));assert.deepEqual(JSON.parse(widget.answer.value),answer);assert.equal(widget.circles.length,2);assert.equal(widget.centers.length,2);
assert(Math.abs(Number(attr(widget.circles[0],'r'))/Number(attr(widget.circles[1],'r'))-2.5)<1e-10,'Both circles use the same metric scale');
const points=all(widget.svg).find(node=>node.tagName==='POLYGON').attributes.get('points').split(' ').map(point=>point.split(',').map(Number));
assert(Math.abs(Math.hypot(points[1][0]-points[0][0],points[1][1]-points[0][1])/Math.hypot(points[2][0]-points[0][0],points[2][1]-points[0][1])-4/3)<1e-10);
assert(widget.updates.some(event=>event.target===widget.answer));
widget.change('xI','5');assert(widget.svg.attributes.get('aria-label').includes('I(5; 1)'));assert.equal(JSON.parse(widget.answer.value).xI,'5','Wrong coordinates are displayed, not repaired');
widget.change('r','-1');assert.equal(widget.circles.length,1);assert.equal(JSON.parse(widget.answer.value).r,'-1');assert(widget.host.textContent.includes('не задан положительный радиус'));
widget.change('xI','sqrt(3)/2');widget.change('r','sqrt(3)/3');assert.equal(widget.circles.length,2);assert.equal(JSON.parse(widget.answer.value).r,'sqrt(3)/3');
const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);assert.equal(restored.circles.length,2);
restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('r','99');restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.change('r','88');assert.equal(restored.answer.value,expired);
widget.reset();assert.equal(widget.centers.length,0);assert.equal(widget.circles.length,0);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));
const degenerate=mount({...spec,source:{A:['0','0'],B:['4','0'],C:['2','0']}});assert.equal(degenerate.circles.length,0);assert(Object.values(JSON.parse(degenerate.answer.value)).every(value=>value===''),'A degenerate source is not answered automatically');
const invalid=mount({...spec,source:{A:['<img src=x onerror=alert(1)>','0'],B:['4','0'],C:['0','3']}});assert.equal(invalid.svg,undefined);assert(!all(invalid.host).some(node=>node.tagName==='IMG'));
[widget,degenerate,invalid].forEach(item=>item.dispose());
console.log('triangle centers widget: exact own centers/radii, both circles, equal scale, source-only triangle, no repaired input, drafts, reset, expiry and cleanup passed');
