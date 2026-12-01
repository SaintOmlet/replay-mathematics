'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {readFileSync}=require('node:fs');
class UIEvent {constructor(type,options={}) {Object.assign(this,{type,bubbles:false},options);}}
class Element {
  constructor(tag) {this.tagName=tag.toUpperCase();this.children=[];this.events=new Map();this.dataset={};this.attributes=new Map();this.value='';this.disabled=false;this.clientWidth=600;this.clientHeight=360;this.width=600;this.height=360;this._text='';}
  append(...nodes) {nodes.forEach(node=>{node.parentNode=this;this.children.push(node);});}
  replaceChildren(...nodes) {this.children.forEach(node=>node.parentNode=null);this.children=[];this.append(...nodes);}
  set textContent(value) {this._text=String(value);this.children=[];}
  get textContent() {return this._text+this.children.map(n=>n.textContent).join(' ');}
  setAttribute(key,value) {this.attributes.set(key,String(value));}
  addEventListener(key,fn) {if(!this.events.has(key))this.events.set(key,[]);this.events.get(key).push(fn);}
  removeEventListener(key,fn) {this.events.set(key,(this.events.get(key)||[]).filter(f=>f!==fn));}
  dispatchEvent(event) {if(!event.target)event.target=this;(this.events.get(event.type)||[]).forEach(fn=>fn(event));if(event.bubbles&&this.parentNode)this.parentNode.dispatchEvent(event);}
  getContext() {return {clearRect(){}};}
}
const descendants=node=>node.children.flatMap(child=>[child,...descendants(child)]);
function environment() {
  let id=0;const frames=new Map(),plots=[],observers=[];
  const context={window:{MathLab:{createPlot(){const plot={curves:[],points:[],axes(...args){this.axis=args;return [args[3].xmin,args[3].xmax];},curve(fn,range,style){this.curves.push({fn,range,style});},point(...args){this.points.push(args);}};plots.push(plot);return plot;}}},
    document:{createElement:tag=>new Element(tag)},Intl,Event:UIEvent,
    requestAnimationFrame(fn){frames.set(++id,fn);return id;},cancelAnimationFrame(key){frames.delete(key);},
    ResizeObserver:class {constructor(fn){this.fn=fn;observers.push(this);}observe(){}disconnect(){this.disconnected=true;}}};
  vm.createContext(context);vm.runInContext(readFileSync('frontend/curve-exercise.js','utf8'),context);
  return {api:context.window.ReplayCurveExercise,plots,frames,observers,flush(){const jobs=[...frames.values()];frames.clear();jobs.forEach(fn=>fn());}};
}
function spec(model) {
  const p=(key,initial,min=-4,max=4)=>({key,label:key,min,max,step:.5,initial});
  return {kind:'curve',model,parameters:model==='reciprocal'?[p('k',4)]:model==='root'?[p('a',1),p('h',0,-6,6),p('k',-6,-6,6)]:model==='quadratic'?[p('a',4),p('b',0,-40,40),p('c',-100,-100,100)]:[p('a',4)],view:{xmin:-10,xmax:10,ymin:-12,ymax:12}};
}
function mount(env,model,draft='') {
  const form=new Element('form'),editor=new Element('div'),answer=new Element('input'),events=[];answer.value=draft;form.append(editor,answer);
  form.addEventListener('input',()=>events.push(answer.value));const dispose=env.api.mount(editor,spec(model),answer);env.flush();const all=descendants(editor);
  return {editor,answer,dispose,events,controls:all.find(n=>n.tagName==='FIELDSET'),reset:all.find(n=>n.tagName==='BUTTON'),table:all.find(n=>n.tagName==='TABLE'),
    expression:all.find(n=>n.tagName==='OUTPUT'),number:key=>all.find(n=>n.dataset.graphParameter===key),slider:key=>all.find(n=>n.type==='range'&&n.attributes.get('aria-label').startsWith(key+' '))};
}
function change(node,value) {node.value=value;node.dispatchEvent(new UIEvent('input',{bubbles:true}));}
const env=environment();
// Numerical identities, including negative multipliers, zero values and excluded domains.
assert.equal(env.api.evaluate('power2',{a:-.5},-3),-4.5);
assert.equal(env.api.evaluate('power3',{a:1.5},-2),-12);
assert.equal(env.api.evaluate('reciprocal',{k:-1.5},-2),.75);
assert.equal(env.api.evaluate('reciprocal',{k:1},0),undefined);
assert.equal(env.api.evaluate('root',{a:-2,h:1.5,k:3},1.5),3);
assert.equal(env.api.evaluate('root',{a:-2,h:1.5,k:3},5.5),-1);
assert.equal(env.api.evaluate('root',{a:1,h:1,k:0},.5),undefined);
assert.equal(env.api.evaluate('quadratic',{a:-.5,b:2,c:-1},2),1);
const power=mount(env,'power2','{"a":-1.5}');
assert.deepEqual(JSON.parse(power.answer.value),{a:-1.5});assert.match(power.expression.textContent,/-1,5x²/);
assert.match(power.table.textContent,/0/);assert(power.number('a').required);
change(power.number('a'),'2.5');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:2.5});assert(power.events.includes('{"a":2.5}'));
change(power.number('a'),'');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:null});assert.match(power.expression.textContent,/2,5x²/);
change(power.number('a'),'0');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:0});assert.match(power.expression.textContent,/2,5x²/);
change(power.number('a'),'1.25');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:1.25});assert.match(power.expression.textContent,/2,5x²/);
change(power.number('a'),'8');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:8});assert.match(power.expression.textContent,/2,5x²/);
change(power.slider('a'),'-2');env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:-2});assert.equal(power.number('a').value,'-2');
power.reset.dispatchEvent(new UIEvent('click'));env.flush();assert.deepEqual(JSON.parse(power.answer.value),{a:4});
const reciprocal=mount(env,'reciprocal','{"k":-0.5}');
const branches=env.plots.at(-1).curves;assert.equal(branches.length,2);assert(branches[0].range[1]<0);assert(branches[1].range[0]>0);
for(const curve of branches)for(let index=0;index<=100;index++){const x=curve.range[0]+index*(curve.range[1]-curve.range[0])/100;assert(Number.isFinite(curve.fn(x)));assert(Math.abs(x*curve.fn(x)+.5)<1e-9);}
assert.match(reciprocal.table.textContent,/Не определено/);
const root=mount(env,'root','{"a":-1.5,"h":2.5,"k":1}');
const rootPlot=env.plots.at(-1);assert.equal(rootPlot.curves.length,1);assert.equal(rootPlot.curves[0].range[0],2.5);assert.equal(rootPlot.curves[0].fn(2.5),1);assert.equal(rootPlot.points[0][0],2.5);
assert.match(root.table.textContent,/2,5/);assert.match(root.expression.textContent,/x ≥ 2,5/);
const quadratic=mount(env,'quadratic','{"a":0.5,"b":-20,"c":3}');const plot=env.plots.at(-1);assert(plot.axis[3].xmax>=25);assert(plot.axis[3].ymin<=-200);
assert.equal(plot.curves[0].fn(20),-197);
for(const draft of ['broken','{}','{"a":"2"}','{"a":null}','{"a":2,"leak":1}']) {
  const invalid=mount(env,'power3',draft);assert.deepEqual(JSON.parse(invalid.answer.value),{a:null});assert.equal(invalid.number('a').value,'');
}
const invalidNumber=mount(env,'power2','{"a":0}');assert.equal(invalidNumber.number('a').value,'0');assert.deepEqual(JSON.parse(invalidNumber.answer.value),{a:0});
const restored=mount(env,'root',root.answer.value);assert.deepEqual(JSON.parse(restored.answer.value),{a:-1.5,h:2.5,k:1});
const before=restored.answer.value;restored.controls.disabled=true;change(restored.number('a'),'3');change(restored.slider('a'),'2');restored.reset.dispatchEvent(new UIEvent('click'));env.flush();assert.equal(restored.answer.value,before);
restored.controls.disabled=false;restored.dispose();change(restored.number('a'),'4');restored.reset.dispatchEvent(new UIEvent('click'));assert.equal(restored.answer.value,before);assert(env.observers.at(-1).disconnected);
const disposal=mount(env,'power3');change(disposal.number('a'),'2');assert(env.frames.size>0);disposal.dispose();assert.equal(env.frames.size,0);
console.log('curve widget: coefficients, domains, split poles, drafts, reset, expiry and cleanup passed');
