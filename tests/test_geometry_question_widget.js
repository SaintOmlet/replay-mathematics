'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element {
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
vm.createContext(context);['function-exercise','geometry-question'].forEach(name=>vm.runInContext(readFileSync('frontend/'+name+'.js','utf8'),context));
const api=context.window.ReplayGeometryQuestion;
function mount(spec,draft='') {
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({raw:answer.value,target:event.target}));const dispose=api.mount(host,spec,answer);
  return {host,answer,dispose,drafts,get svgs(){return all(host).filter(node=>node.tagName==='SVG');},get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=all(host).find(node=>attr(node,'data-function-field')===key);input.value=value;input.dispatchEvent(new UIEvent('input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const fields=[{key:'answer',kind:'number',label:'Твой ответ'}];
const triangle=mount({kind:'function',fields,geometryDiagram:{type:'triangle',points:{A:[3,0],B:[0,4],C:[0,0]},segments:[{from:'A',to:'B',label:'5'},{from:'A',to:'C',label:'3'},{from:'B',to:'C',label:'4'}],angles:[{vertex:'C',from:'A',to:'B',label:'90°',right:true},{vertex:'A',from:'C',to:'B',label:'α'}],notes:['Схема не в масштабе.']}});
const source=triangle.svgs[0];assert.equal(all(source).filter(node=>attr(node,'data-geometry-segment')!==undefined).length,3);assert.equal(all(source).filter(node=>attr(node,'data-geometry-angle')!==undefined).length,2);assert.equal(all(source).filter(node=>attr(node,'data-geometry-point')).length,3);
assert(triangle.host.textContent.includes('Вершина C; лучи CA и CB'));assert(triangle.host.textContent.includes('Объекты чертежа'));assert(triangle.host.textContent.includes('Схема не в масштабе'));
assert.equal(JSON.parse(triangle.answer.value).answer,'');const sourceBefore=source.textContent;triangle.change('answer','-3/2');assert.equal(source.textContent,sourceBefore,'A submitted answer cannot alter the given labelled diagram');assert(triangle.drafts.some(event=>event.target===triangle.answer));
const pts=Object.fromEntries(all(source).filter(node=>attr(node,'data-geometry-point')).map(node=>[attr(node,'data-geometry-point'),[Number(attr(node,'cx')),Number(attr(node,'cy'))]]));
assert(Math.abs(Math.hypot(pts.A[0]-pts.C[0],pts.A[1]-pts.C[1])/3-Math.hypot(pts.B[0]-pts.C[0],pts.B[1]-pts.C[1])/4)<1e-9,'Source geometry has equal units on both axes');
const circles=mount({kind:'function',fields,geometryDiagram:{type:'circle',points:{O:[1,-1],A:[1,-3],B:[-1,-1]},segments:[{from:'O',to:'A',label:'r'}],circles:[{center:'O',radius:2,label:'ω₁'},{center:'O',radius:2,label:'ω₂',dashed:true}],arcs:[{center:'O',radius:2,start:0,end:90,label:'γ',transform:{reflect:true,quarterTurns:1}}]}});
const circleSvg=circles.svgs[0],drawn=all(circleSvg).filter(node=>attr(node,'data-geometry-circle')!==undefined);assert.equal(drawn.length,2);assert.equal(attr(drawn[0],'r'),attr(drawn[1],'r'));assert.equal(attr(drawn[1],'stroke-dasharray'),'6 4');
const arc=all(circleSvg).find(node=>attr(node,'data-geometry-arc')!==undefined);assert(arc);const arcPoints=attr(arc,'points').split(' ').map(pair=>pair.split(',').map(Number));
const named=Object.fromEntries(all(circleSvg).filter(node=>attr(node,'data-geometry-point')).map(node=>[attr(node,'data-geometry-point'),[Number(attr(node,'cx')),Number(attr(node,'cy'))]]));
assert(Math.hypot(arcPoints[0][0]-named.A[0],arcPoints[0][1]-named.A[1])<1e-8);assert(Math.hypot(arcPoints.at(-1)[0]-named.B[0],arcPoints.at(-1)[1]-named.B[1])<1e-8,'An arc follows the same reflection and quarter-turn as its labelled endpoints');
const coincident=mount({kind:'function',fields,geometryDiagram:{type:'circle',points:{O1:[0,0],O2:[0,0]},circles:[{center:'O1',radius:3,label:'ω₁'},{center:'O2',radius:3,label:'ω₂',dashed:true}]}});
const centerLabels=all(coincident.svgs[0]).filter(node=>node.tagName==='TEXT'&&['O1','O2'].includes(node.textContent));assert.equal(centerLabels.length,2);assert.notEqual(attr(centerLabels[0],'y'),attr(centerLabels[1],'y'),'Coincident centre labels remain separately readable');
const transSpec={kind:'function',fields,geometryDiagram:{type:'transversal',points:{P:[0,2],Q:[1,-2],A:[-4,2],B:[4,2],C:[-4,-2],E:[4,-2],U:[-1,6],D:[2,-6]},segments:[{from:'A',to:'B',label:'a'},{from:'C',to:'E',label:'b'},{from:'U',to:'D',label:'t'}],angles:[]}};
for(const [index,vertex,left,right] of [[0,'P','A','B'],[1,'Q','C','E']])[[right,'U'],['U',left],[left,'D'],['D',right]].forEach(([from,to],slot)=>transSpec.geometryDiagram.angles.push({vertex,from,to,label:String(index*4+slot+1)}));
const trans=mount(transSpec);assert.equal(all(trans.svgs[0]).filter(node=>attr(node,'data-geometry-angle-label')!==undefined).length,8);assert(trans.host.textContent.includes('Вершина Q; лучи QC и QD'));
const counterSpec={kind:'geometry_counterexample',rule:'parallel_pair',sameScale:true,fields:['A','B','C','D'].flatMap(name=>['x','y'].map(axis=>({key:axis+name,kind:'number',label:axis+name}))),figurePreview:{vertices:['A','B','C','D'].map(name=>({x:'x'+name,y:'y'+name,label:name})),closed:true}};
const counter=mount(counterSpec);assert.equal(counter.svgs.length,1);assert.equal(all(counter.svgs[0]).filter(node=>node.tagName==='CIRCLE').length,0,'Counterexample vertices are never supplied by the correct target');
for(const [key,value] of Object.entries({xA:'0',yA:'0',xB:'8',yB:'0',xC:'6',yC:'3',xD:'2',yD:'3'}))counter.change(key,value);
assert.equal(all(counter.svgs[0]).filter(node=>attr(node,'data-function-segment')).length,4);const draft=counter.answer.value;const restored=mount(counterSpec,draft);assert.equal(restored.answer.value,draft);counter.change('yC','99');assert.equal(JSON.parse(counter.answer.value).yC,'99','Incorrect vertices remain the learner\'s input');
restored.fieldset.disabled=true;restored.change('xA','123');restored.reset();assert.equal(restored.answer.value,draft);restored.fieldset.disabled=false;restored.dispose();restored.change('xA','321');assert.equal(restored.answer.value,draft);
counter.reset();assert.equal(all(counter.svgs[0]).filter(node=>node.tagName==='CIRCLE').length,0);assert(Object.values(JSON.parse(counter.answer.value)).every(value=>value===''));
const partial=mount({kind:'function',fields,geometryDiagram:{points:{A:[0,0],bad:['secret',0]},segments:[{from:'A',to:'bad'}],circles:[{center:'unknown',radius:2}]}});assert.equal(all(partial.svgs[0]).filter(node=>attr(node,'data-geometry-point')).length,1);assert(!partial.host.textContent.includes('secret'));
[triangle,circles,coincident,trans,counter,partial].forEach(widget=>widget.dispose());
console.log('geometry question: labelled rays/circles/arcs, equal scale, readonly conditions, authored counterexample drafts, reset and expiry passed');
