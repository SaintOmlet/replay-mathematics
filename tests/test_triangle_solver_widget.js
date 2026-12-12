'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this.hidden=false;}
  append(...children){children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.createContext(context);vm.runInContext(readFileSync('frontend/triangle-solver.js','utf8'),context);
const spec={kind:'triangle_solver',given:{mode:'SSA',a:'5',b:'8',A:'30'},precision:{lengths:3,area:3,angles:2}};
function mount(draft='',source=spec){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);
  const updates=[];form.addEventListener('input',event=>updates.push({raw:answer.value,target:event.target}));
  const dispose=context.window.ReplayTriangleSolver.mount(host,source,answer);
  return {host,answer,dispose,updates,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    get panels(){return all(host).filter(node=>node.tagName==='FIELDSET').slice(1);},
    change(key,value){const input=all(host).find(node=>node.attributes.get('data-triangle-field')===key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){all(host).find(node=>node.tagName==='BUTTON').dispatchEvent(new UIEvent('click'));}};
}
const widget=mount();assert.deepEqual(JSON.parse(widget.answer.value),{count:'',method:'',solutions:[]});assert.equal(widget.updates.length,0);
assert(widget.host.textContent.includes('a = 5'));assert(widget.host.textContent.includes('b = 8'));assert(widget.host.textContent.includes('A = 30°'));
assert(widget.host.textContent.includes('меньший угол B'));assert(widget.host.textContent.includes('до 0.001'));assert(widget.host.textContent.includes('до 0.01°'));
assert(widget.panels.every(panel=>panel.hidden&&panel.disabled));
widget.change('count','2');widget.change('method','sine');assert(widget.panels.every(panel=>!panel.hidden&&!panel.disabled));
const keys=['a','b','c','A','B','C','S','R','r'];
let raw=JSON.parse(widget.answer.value);assert(raw.solutions.every(row=>keys.every(key=>row[key]==='')),'Known values must also be entered manually');
const branches=[{a:'5',b:'8',c:'9,928',A:'30',B:'53.13',C:'96.87',S:'19.856',R:'5',r:'1.732'},{a:'5',b:'8',c:'3.928',A:'30',B:'126.87',C:'23.13',S:'7.856',R:'5',r:'0.928'}];
branches.forEach((row,index)=>Object.entries(row).forEach(([key,value])=>widget.change(index+'.'+key,value)));
assert.deepEqual(JSON.parse(widget.answer.value),{count:'2',method:'sine',solutions:branches});assert(widget.updates.some(event=>event.target===widget.answer));
const restored=mount(widget.answer.value);assert.equal(restored.answer.value,widget.answer.value);
widget.change('count','0');assert.deepEqual(JSON.parse(widget.answer.value),{count:'0',method:'sine',solutions:[]});assert(widget.panels.every(panel=>panel.hidden&&panel.disabled));
widget.change('count','1');assert.equal(JSON.parse(widget.answer.value).solutions.length,1);assert.deepEqual(JSON.parse(widget.answer.value).solutions[0],branches[0]);assert(widget.panels[1].hidden);
widget.change('count','2');assert.deepEqual(JSON.parse(widget.answer.value).solutions,branches,'Changing count does not compute, reorder or overwrite student branches');
restored.fieldset.disabled=true;const expired=restored.answer.value;restored.change('0.r','99');restored.reset();assert.equal(restored.answer.value,expired);
restored.fieldset.disabled=false;restored.dispose();restored.change('0.r','88');assert.equal(restored.answer.value,expired,'Disposed controls cannot alter the persisted answer');
widget.reset();assert.deepEqual(JSON.parse(widget.answer.value),{count:'',method:'',solutions:[]});widget.change('count','2');assert(JSON.parse(widget.answer.value).solutions.every(row=>Object.values(row).every(value=>value==='')));
for(const invalid of ['{bad','x'.repeat(4097),JSON.stringify({count:'2',method:'sine',solutions:[{}]}),JSON.stringify({count:'0',method:'sine',solutions:[],extra:'injected'})])assert.deepEqual(JSON.parse(mount(invalid).answer.value),{count:'',method:'',solutions:[]});
const xss=mount('',{...spec,given:{...spec.given,a:'<img src=x onerror=alert(1)>'}});assert(xss.host.textContent.includes('<img'));assert(!all(xss.host).some(node=>node.tagName==='IMG'));
const invalid=mount('',{...spec,given:{mode:'UNKNOWN'}});assert(invalid.host.textContent.includes('Не удалось'));assert.equal(invalid.answer.value,'');
[widget,xss,invalid].forEach(item=>item.dispose());
console.log('triangle solver widget: manual all-branch entry, no source autofill, count selection, rounding, incomplete drafts, reset, expiry and cleanup passed');
