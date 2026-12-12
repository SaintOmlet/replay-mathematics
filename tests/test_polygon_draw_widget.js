'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this.checked=false;}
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
vm.createContext(context);['function-exercise','polygon-draw'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const spec={kind:'polygon_draw',n:4,anchor:['0','0'],requested:'convex'};
function mount(source=spec,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push({target:event.target,raw:answer.value}));const dispose=context.window.ReplayPolygonDraw.mount(host,source,answer);
  return {host,answer,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},get svg(){return all(host).find(node=>node.tagName==='SVG');},
    find(attribute,value){return all(host).find(node=>attr(node,attribute)===value);},
    coordinate(key,value){const control=this.find('data-polygon-coordinate',key);assert(control,key);control.value=value;control.dispatchEvent(new UIEvent('input',{bubbles:true}));},
    classify(key,value){const control=this.find('data-polygon-classification',key);assert(control,key);control.value=value;control.dispatchEvent(new UIEvent('change',{bubbles:true}));},
    check(role,pair,checked=true){const control=all(host).find(node=>attr(node,'data-polygon-role')===role&&attr(node,'data-polygon-pair')===pair);assert(control,pair);control.checked=checked;control.dispatchEvent(new UIEvent('change',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();const blank={vertices:Array.from({length:4},()=>({x:'',y:''})),isPolygon:'',convexity:'',sides:[],diagonals:[]};
assert.deepEqual(JSON.parse(widget.answer.value),blank);assert.equal(widget.updates.length,0);assert.equal(all(widget.svg).filter(node=>attr(node,'data-polygon-vertex')).length,0);
assert.equal(all(widget.host).filter(node=>attr(node,'data-polygon-pair')).length,12);assert(widget.host.textContent.includes('площадь самопересекающегося контура'));assert(!all(widget.svg).some(node=>node.tagName==='POLYGON'),'No area fill for an unknown/self-crossing contour');
widget.check('diagonals','AC');assert.deepEqual(JSON.parse(widget.answer.value).diagonals,['AC']);assert(!all(widget.svg).some(node=>attr(node,'data-polygon-diagonal')),'Incomplete vertices cannot produce a diagonal');
const points=[['0','0'],['4','0'],['4','3'],['0','3']];points.forEach((point,index)=>point.forEach((value,axis)=>widget.coordinate('ABCD'[index]+'.'+'xy'[axis],value)));
assert.equal(all(widget.svg).filter(node=>attr(node,'data-polygon-contour')).length,4);assert.equal(all(widget.svg).filter(node=>attr(node,'data-polygon-vertex')).length,4);
assert.deepEqual(JSON.parse(widget.answer.value).sides,[],'Drawing the contour must not mark sides automatically');assert.equal(attr(widget.find('data-polygon-diagonal','AC'),'stroke-dasharray'),'6 4');
const edge=all(widget.svg).filter(node=>attr(node,'data-polygon-contour'));const length=line=>Math.hypot(Number(attr(line,'x2'))-Number(attr(line,'x1')),Number(attr(line,'y2'))-Number(attr(line,'y1')));
assert(Math.abs(length(edge[0])/length(edge[1])-4/3)<1e-10,'Same scale on both coordinate axes');
widget.classify('isPolygon','yes');widget.classify('convexity','convex');for(const pair of ['AB','AD','BC','CD'])widget.check('sides',pair);widget.check('diagonals','BD');
const answer={vertices:points.map(point=>({x:point[0],y:point[1]})),isPolygon:'yes',convexity:'convex',sides:['AB','AD','BC','CD'],diagonals:['AC','BD']};assert.deepEqual(JSON.parse(widget.answer.value),answer);assert(widget.updates.some(event=>event.target===widget.answer));
const restored=mount(spec,widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);assert.equal(all(restored.svg).filter(node=>attr(node,'data-polygon-diagonal')).length,2);
widget.check('diagonals','AB');assert(JSON.parse(widget.answer.value).diagonals.includes('AB'),'Wrong pair selection is preserved for the server to check');
widget.coordinate('B.x','100');assert.equal(JSON.parse(widget.answer.value).vertices[1].x,'100');assert.equal(all(widget.svg).filter(node=>attr(node,'data-polygon-vertex')).length,3,'Off-window point is preserved but not clamped into the exercise box');
widget.coordinate('B.x','3,5');assert.equal(JSON.parse(widget.answer.value).vertices[1].x,'3,5');
restored.fieldset.disabled=true;const expired=restored.answer.value;restored.coordinate('B.x','8');restored.check('sides','AB',false);restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.coordinate('B.x','7');assert.equal(restored.answer.value,expired);
widget.reset();assert.deepEqual(JSON.parse(widget.answer.value),blank);assert.equal(all(widget.svg).filter(node=>attr(node,'data-polygon-vertex')).length,0);
const seven=mount({...spec,n:7});assert.equal(all(seven.host).filter(node=>attr(node,'data-polygon-pair')).length,42);assert.equal(JSON.parse(seven.answer.value).vertices.length,7);
for(const raw of ['{bad','x'.repeat(4097),JSON.stringify({...answer,vertices:[]}),JSON.stringify({...answer,extra:'bad'})])assert.deepEqual(JSON.parse(mount(spec,raw).answer.value),blank);
const invalid=mount({...spec,anchor:['<img src=x onerror=alert(1)>','0']});assert.equal(invalid.svg,undefined);assert(!all(invalid.host).some(node=>node.tagName==='IMG'));
[widget,seven,invalid].forEach(item=>item.dispose());
console.log('polygon draw widget: free raw vertices, source anchor only, explicit sides/all diagonals, no area fill, equal scale, drafts, reset, expiry and cleanup passed');
