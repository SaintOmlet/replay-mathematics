'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class UIEvent {
  constructor(type,options={}){Object.assign(this,{type,bubbles:false,pointerId:1,button:0,deltaY:0},options);}
  preventDefault(){this.defaultPrevented=true;}
}
class Element{
  constructor(tag,doc){this.tagName=tag.toUpperCase();this.doc=doc;this.children=[];this.events=new Map();this.attributes=new Map();this.dataset={};this.style={};this.disabled=false;this.value='';this.clientWidth=600;this.clientHeight=360;this.width=600;this.height=360;this.isConnected=true;this._text='';}
  append(...nodes){nodes.forEach(n=>{n.parentNode=this;this.children.push(n);});}
  insertBefore(node,next){const at=this.children.indexOf(next);if(at<0)this.append(node);else{node.parentNode=this;this.children.splice(at,0,node);}}
  get nextSibling(){if(!this.parentNode)return null;return this.parentNode.children[this.parentNode.children.indexOf(this)+1]||null;}
  replaceChildren(...nodes){this.children.forEach(n=>n.parentNode=null);this.children=[];this.append(...nodes);}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return this._text+this.children.map(n=>n.textContent).join(' ');}
  get validity(){const n=Number(this.value);return{valid:this.value!==''&&Number.isFinite(n)&&n>=Number(this.min)&&n<=Number(this.max)&&Math.abs((n-Number(this.min))/Number(this.step)-Math.round((n-Number(this.min))/Number(this.step)))<1e-9};}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,[]);this.events.get(type).push(fn);}
  removeEventListener(type,fn){this.events.set(type,(this.events.get(type)||[]).filter(f=>f!==fn));}
  dispatchEvent(event){if(!event.target)event.target=this;(this.events.get(event.type)||[]).slice().forEach(fn=>fn(event));if(event.bubbles&&this.parentNode)this.parentNode.dispatchEvent(event);}
  getContext(){return new Proxy({},{get:()=>()=>{}});}
  getBoundingClientRect(){return{left:0,top:0,width:this.clientWidth,height:this.clientHeight};}
  setPointerCapture(id){this.pointer=id;}
  focus(){this.doc.activeElement=this;}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]);
function environment(){
  const document={activeElement:null};document.createElement=tag=>new Element(tag,document);
  let frame=0;const frames=new Map(),plots=[],observers=[];
  const context={window:{devicePixelRatio:1},document,Intl,Event:UIEvent,
    requestAnimationFrame(fn){frames.set(++frame,fn);return frame;},cancelAnimationFrame(id){frames.delete(id);},
    ResizeObserver:class{constructor(fn){this.fn=fn;observers.push(this);}observe(){}disconnect(){this.disconnected=true;}}};
  vm.createContext(context);
  for(const file of ['graph.js','graph-exercise.js','curve-exercise.js'])vm.runInContext(fs.readFileSync('frontend/'+file,'utf8'),context);
  const actual=context.window.MathLab.createPlot;
  context.window.MathLab.createPlot=(...args)=>{
    const plot=actual(...args),curve=plot.curve;plot.domains=[];
    plot.curve=(fn,domain,style)=>{plot.domains.push({fn,domain:[...domain]});curve(fn,domain,style);};
    plots.push(plot);return plot;
  };
  return{...context,plots,frames,observers,flush(){while(frames.size){const jobs=[...frames.values()];frames.clear();jobs.forEach(fn=>fn());}}};
}
const parameter=(key,initial,min=-10,max=10)=>({key,label:key,initial,min,max,step:.5});
const parabola={kind:'graph',model:'parabola',view:{xmin:-5,xmax:5,ymin:-5,ymax:5},
  parameters:[parameter('a',1),parameter('h',0),parameter('k',0)]};
function mount(env,spec=parabola,kind='graph'){
  const form=env.document.createElement('form'),host=env.document.createElement('div'),answer=env.document.createElement('input');form.append(host,answer);
  const events=[];form.addEventListener('input',()=>events.push(answer.value));
  const dispose=(kind==='graph'?env.window.ReplayGraphExercise:env.window.ReplayCurveExercise).mount(host,spec,answer);env.flush();
  return{host,answer,events,dispose,canvas:all(host).find(n=>n.tagName==='CANVAS'),controls:all(host).find(n=>n.tagName==='FIELDSET'),
    button:id=>all(host).find(n=>n.attributes.get('data-viewport-action')===id)};
}
const click=node=>node.dispatchEvent(new UIEvent('click'));
const pointer=(node,type,x,y,id=1)=>node.dispatchEvent(new UIEvent(type,{clientX:x,clientY:y,pointerId:id}));
const equal=(actual,expected)=>Object.entries(expected).forEach(([k,v])=>assert(Math.abs(actual[k]-v)<1e-8,k+': '+actual[k]+' != '+v));
const env=environment(),widget=mount(env),initial=widget.answer.value,initialEvents=widget.events.length;
click(widget.button('fifty'));env.flush();
let plot=env.plots.at(-1);equal(plot.getBounds(),{xmin:-50,xmax:50,ymin:-50,ymax:50});
assert.deepEqual(plot.domains.at(-1).domain,[-50,50],'Curve samples follow the entire visible x range');
const [,y10]=plot.screen(0,10);assert(y10>0&&y10<widget.canvas.clientHeight,'The formerly clipped y=10 point is now visible');
click(widget.button('right'));env.flush();equal(env.plots.at(-1).getBounds(),{xmin:-25,xmax:75,ymin:-50,ymax:50});
widget.canvas.focus();
widget.canvas.dispatchEvent(new UIEvent('keydown',{key:'ArrowUp'}));env.flush();
equal(env.plots.at(-1).getBounds(),{xmin:-25,xmax:75,ymin:-35,ymax:65});
click(widget.button('out'));env.flush();let b=env.plots.at(-1).getBounds();assert(Math.abs(b.xmax-b.xmin-150)<1e-8);
click(widget.button('in'));click(widget.button('fit'));env.flush();
equal(env.plots.at(-1).getBounds(),parabola.view);
assert.equal(widget.answer.value,initial);assert.equal(widget.events.length,initialEvents,'Viewport controls never publish a new answer/draft');

// Empty-space drag moves the world window, while a labelled handle remains an answer edit.
pointer(widget.canvas,'pointerdown',80,50,10);pointer(widget.canvas,'pointermove',120,75,10);env.flush();
b=env.plots.at(-1).getBounds();assert(b.xmin<-5&&b.ymin>-5);assert.equal(widget.answer.value,initial);
pointer(widget.canvas,'pointerdown',200,100,11);const beforePinch=b.xmax-b.xmin;
pointer(widget.canvas,'pointermove',280,130,11);env.flush();
b=env.plots.at(-1).getBounds();assert(b.xmax-b.xmin<beforePinch,'Two blank-space pointers pinch zoom');
pointer(widget.canvas,'pointerup',120,75,10);pointer(widget.canvas,'pointerup',280,130,11);
assert.equal(widget.answer.value,initial);assert.equal(widget.events.length,initialEvents);
plot=env.plots.at(-1);const start=plot.screen(0,0),target=plot.screen(2,3);
pointer(widget.canvas,'pointerdown',...start,20);pointer(widget.canvas,'pointermove',...target,20);env.flush();
assert.deepEqual(JSON.parse(widget.answer.value),{a:1,h:2,k:3},'Dragging the vertex still edits the construction');
const moved=widget.answer.value;
pointer(widget.canvas,'pointermove',50,50,21);assert.equal(widget.answer.value,moved,'Another finger cannot move an active answer handle');
pointer(widget.canvas,'pointerup',...target,20);

// A normal page scroll is not hijacked until the canvas is selected.
env.document.activeElement=null;const ordinary=new UIEvent('wheel',{clientX:300,clientY:180,deltaY:100});widget.canvas.dispatchEvent(ordinary);
assert(!ordinary.defaultPrevented);assert.equal(env.frames.size,0);
widget.canvas.focus();const wheel=new UIEvent('wheel',{clientX:300,clientY:180,deltaY:100});widget.canvas.dispatchEvent(wheel);
assert(wheel.defaultPrevented);env.flush();assert.equal(widget.answer.value,moved);
const horizontal=new UIEvent('wheel',{clientX:300,clientY:180,deltaY:0,deltaX:100});widget.canvas.dispatchEvent(horizontal);
assert(!horizontal.defaultPrevented);assert.equal(env.frames.size,0);
widget.controls.disabled=true;const frozen=env.plots.length;
click(widget.button('fifty'));widget.canvas.dispatchEvent(new UIEvent('keydown',{key:'ArrowUp'}));pointer(widget.canvas,'pointerdown',80,50);pointer(widget.canvas,'pointermove',120,75);env.flush();
assert.equal(env.plots.length,frozen);assert.equal(widget.answer.value,moved,'Expired graph controls remain frozen');
widget.controls.disabled=false;
for(let index=0;index<80;index++)click(widget.button('out'));env.flush();
b=env.plots.at(-1).getBounds();assert(b.xmax-b.xmin<=1000000&&Object.values(b).every(Number.isFinite));
for(let index=0;index<160;index++)click(widget.button('in'));env.flush();
b=env.plots.at(-1).getBounds();assert(b.xmax-b.xmin>=.009999999);
widget.dispose();const count=env.plots.length;click(widget.button('fifty'));pointer(widget.canvas,'pointerdown',80,50);pointer(widget.canvas,'pointermove',120,75);env.flush();
assert.equal(env.plots.length,count);assert.equal(widget.answer.value,moved,'Disposed viewport is inert');

for(const [model,parameters] of [['power2',[parameter('a',1)]],['reciprocal',[parameter('k',2)]]]){
  const curve=mount(env,{kind:'curve',model,parameters,view:parabola.view},'curve'),raw=curve.answer.value,events=curve.events.length;
  click(curve.button('fifty'));env.flush();plot=env.plots.at(-1);
  equal(plot.getBounds(),{xmin:-50,xmax:50,ymin:-50,ymax:50});
  if(model==='reciprocal'){assert.equal(plot.domains.length,2);assert(plot.domains[0].domain[1]<0&&plot.domains[1].domain[0]>0,'Pan/zoom never draws across a pole');}
  else assert.deepEqual(plot.domains[0].domain,[-50,50]);
  click(curve.button('up'));click(curve.button('out'));env.flush();
  assert.equal(curve.answer.value,raw);assert.equal(curve.events.length,events);
  curve.dispose();
}
const circle=mount(env,{kind:'graph',model:'circle',view:parabola.view,parameters:[parameter('h',0),parameter('k',0),parameter('r2',1,.5,20)]});
click(circle.button('fifty'));env.flush();plot=env.plots.at(-1);b=plot.getBounds();
assert(b.xmin<=-50&&b.xmax>=50&&b.ymin<=-50&&b.ymax>=50);
const [cx,cy]=plot.screen(0,0),[right]=plot.screen(3,0),[,top]=plot.screen(0,3);
assert(Math.abs(right-cx-(cy-top))<1e-8,'Circle units stay equal after navigation');circle.dispose();
const shifted=mount(env,{...parabola,parameters:[parameter('a',1),parameter('h',0),parameter('k',10)]});
assert(env.plots.at(-1).getBounds().ymax>=12,'Automatic fit includes a vertex at y=10 even when the original task view stops at 5');
env.document.activeElement=null;const beforeUnfocused=env.plots.length;shifted.canvas.dispatchEvent(new UIEvent('keydown',{key:'ArrowUp'}));env.flush();
assert.equal(env.plots.length,beforeUnfocused,'Keyboard navigation requires focus on this graph');shifted.dispose();
console.log('Native viewport PASS: ±50, translated/zoomed curve domain, pan/pinch/keyboard/wheel, handle priority, exact answer invariance, poles, circle scale and cleanup');
