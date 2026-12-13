'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.remove();child.parentNode=this;this.children.push(child);});}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(child=>child!==this);this.parentNode=null;}}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  set innerHTML(value){throw Error('Only literal text is permitted');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.runInNewContext(readFileSync('frontend/pitot-converse-proof.js','utf8'),context);
const fixtures=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import pitot_converse_stage4 as M;print(json.dumps([M.converse(i,j) for i,j in [(0,0),(3,6),(9,9)]]))"],{encoding:'utf8'}));
function mount(spec=fixtures[0].response,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const updates=[];form.addEventListener('input',event=>updates.push({target:event.target,raw:answer.value}));
  const dispose=context.window.ReplayPitotConverseProof.mount(host,spec,answer),controls=new Map(all(host).filter(node=>attr(node,'data-pitot-converse-field')).map(node=>[attr(node,'data-pitot-converse-field'),node]));
  return {host,answer,form,updates,dispose,controls,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    change(key,value){const input=controls.get(key);assert(input,key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    reset(){const button=all(host).find(node=>attr(node,'data-pitot-converse-reset'));assert(button);button.dispatchEvent(new UIEvent('click'));}};
}
const attempts=[];
for(const task of fixtures){
  const spec=task.response,expected=JSON.parse(task.answer),widget=mount(spec),sourceBefore=JSON.stringify(spec);
  assert.equal(widget.controls.size,48);assert.equal(widget.updates.length,0);assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''),'All algebra, cyclic binders and geometric reasons begin blank');
  assert.equal(all(widget.host).filter(node=>attr(node,'data-pitot-converse-case')).length,4);assert(!all(widget.host).some(node=>node.tagName==='SVG'),'Opening a general proof never draws an assumed target incircle');
  assert(widget.host.textContent.includes('Равные минимумы допускаются'));assert(widget.host.textContent.includes('гипотезы разных случаев не смешиваются'));assert(widget.host.textContent.includes('E в открытой AB'));
  for(const item of spec.cases){const scope=all(widget.host).find(node=>attr(node,'data-pitot-converse-case')===item.id);assert(scope.textContent.includes(item.minimum));assert(scope.textContent.includes(item.order.join(', ')));assert(scope.textContent.includes(item.assumptions.join('; ')));const fieldNames=all(scope).filter(node=>attr(node,'data-pitot-converse-field')).map(node=>attr(node,'data-pitot-converse-field'));assert.deepEqual(fieldNames,['a','b','c','d','pitot'].map(key=>item.id+'_'+key),'Every case has its own authored binders, not borrowed BC assumptions');}
  for(const field of spec.fields){const input=widget.controls.get(field.key);assert.equal(input.value,'');assert.equal(input.required,true);assert.equal(attr(input,'aria-label'),field.label);if(field.kind==='expression')assert.equal(input.maxLength,240);}
  for(const [key,value] of Object.entries(expected))widget.change(key,value);
  assert.deepEqual(JSON.parse(widget.answer.value),expected);assert.equal(JSON.stringify(spec),sourceBefore);assert(widget.updates.some(event=>event.target===widget.answer));attempts.push({response:spec,raw:widget.answer.value});
  const raw='  '+widget.answer.value+'\n',restored=mount(spec,raw);assert.equal(restored.answer.value,raw,'The exact saved raw draft restores without announcing or rewriting an attempt');assert.equal(restored.updates.length,0);
  for(const [key,value] of Object.entries(expected))assert.equal(restored.controls.get(key).value,value);
  widget.change('AH','-99');widget.change('construction','assume_incircle');widget.change('interior','assume_inside');const wrongRaw=widget.answer.value,wrong=mount(spec,wrongRaw);assert.equal(wrong.answer.value,wrongRaw,'Wrong projections and circular geometric reasons remain raw editable work');assert.equal(wrong.controls.get('AH').value,'-99');attempts.push({response:spec,raw:wrongRaw});
  restored.fieldset.disabled=true;restored.change('AH','888');restored.change('construction','assume_incircle');restored.reset();assert.equal(restored.answer.value,raw,'Expiry freezes all expressions and reasons');
  restored.fieldset.disabled=false;restored.answer.disabled=true;restored.change('AH','888');restored.reset();assert.equal(restored.answer.value,raw,'A disabled answer also blocks handlers');restored.answer.disabled=false;
  const outer=new Element('fieldset');outer.disabled=true;restored.form.append(outer);outer.append(restored.host);restored.change('AH','888');restored.reset();assert.equal(restored.answer.value,raw,'Inherited disabled scopes also freeze the draft');outer.disabled=false;
  const oldAH=restored.controls.get('AH'),oldReset=all(restored.host).find(node=>attr(node,'data-pitot-converse-reset')),count=restored.updates.length;restored.dispose();restored.dispose();assert.equal(restored.host.children.length,0);oldAH.value='disposed';oldAH.dispatchEvent(new UIEvent('input'));oldReset.dispatchEvent(new UIEvent('click'));assert.equal(restored.answer.value,raw);assert.equal(restored.updates.length,count);assert(all(oldAH).every(node=>[...node.events.values()].every(listeners=>listeners.size===0)));
  widget.reset();assert(Object.values(JSON.parse(widget.answer.value)).every(value=>value===''));widget.dispose();wrong.dispose();
}
const checked=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json,sys;from backend import pitot_converse_stage4 as M;print(json.dumps([M.verify(x['raw'],x['response']) for x in json.load(sys.stdin)]))"],{input:JSON.stringify(attempts),encoding:'utf8'}));assert.deepEqual(checked,[true,false,true,false,true,false],'Actual backend validates the completed authored universal certificate and rejects circular/wrong variants');
const alternate=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import pitot_converse_stage4 as M;from tests.test_pitot_converse_stage4 import expanded;t=M.converse(4,7);v=json.loads(t['answer']);v['middleWeight']='1+('+v['pitot']+')';v['pitotWeight']='-1-('+v['middle']+')';v.update({f['key']:expanded(v[f['key']]) for f in t['response']['fields'] if f['kind']=='expression'});print(json.dumps({'response':t['response'],'answer':v}))"],{encoding:'utf8'}));
const own=mount(alternate.response);for(const [key,value] of Object.entries(alternate.answer))own.change(key,value);assert.deepEqual(JSON.parse(own.answer.value),alternate.answer,'Expanded own algebra and a distinct valid combination are not auto-replaced by the sample');const ownResult=execFileSync('python',['-X','utf8','-B','-c',"import json,sys;from backend import pitot_converse_stage4 as M;x=json.load(sys.stdin);print(M.verify(x['raw'],x['response']))"],{input:JSON.stringify({response:alternate.response,raw:own.answer.value}),encoding:'utf8'});assert.equal(ownResult.trim(),'True');
own.reset();own.change('u','<img src=x onerror=bad()>');const literal=mount(alternate.response,own.answer.value);assert.equal(literal.controls.get('u').value,'<img src=x onerror=bad()>');assert(!all(literal.host).some(node=>node.tagName==='IMG'));
const labelSpec=structuredClone(fixtures[0].response);labelSpec.fields[0].label='<script>bad()</script>';labelSpec.fields.at(-1).options[0].label='<img src=x>';labelSpec.cases[0].assumptions[0]='<iframe src=x>';
const labels=mount(labelSpec);assert(labels.host.textContent.includes('<script>bad()</script>'));assert(labels.host.textContent.includes('<iframe src=x>'));assert(!all(labels.host).some(node=>['SCRIPT','IMG','IFRAME'].includes(node.tagName)));
const unknownDraft=JSON.parse(fixtures[0].answer);unknownDraft.construction='<img unknown>';const unknown=mount(fixtures[0].response,JSON.stringify(unknownDraft));assert.equal(unknown.controls.get('construction').value,'<img unknown>');assert(unknown.host.textContent.includes('Сохранённое неизвестное основание: <img unknown>'));assert(!all(unknown.host).some(node=>node.tagName==='IMG'));
for(const field of alternate.response.fields.filter(field=>field.kind==='expression'))own.change(field.key,'x'.repeat(240));assert(own.answer.value.length>8192);const status=all(own.host).find(node=>attr(node,'role')==='status');assert.equal(status.hidden,false);assert(status.textContent.includes('8192'));own.reset();assert(status.hidden);
for(const raw of ['not json','[]','{}',JSON.stringify({...JSON.parse(fixtures[0].answer),extra:'0'}),JSON.stringify({...JSON.parse(fixtures[0].answer),u:42})]){const broken=mount(fixtures[0].response,raw);assert(Object.values(JSON.parse(broken.answer.value)).every(value=>value===''));broken.dispose();}
for(const mutation of [spec=>{spec.kind='circle_theorem';},spec=>{spec.given.p=0;},spec=>{spec.cases.pop();},spec=>{spec.cases[0].order=['B','C','D','A'];},spec=>{spec.fields[1].key=spec.fields[0].key;},spec=>{spec.fields[0].variables=['bad()'];},spec=>{spec.fields[0].group='unscoped';},spec=>{spec.fields.at(-1).options=null;},spec=>{spec.limits.raw=10000;}]){const spec=structuredClone(fixtures[0].response);mutation(spec);const bad=mount(spec,'unchanged');assert(bad.host.textContent.includes('Не удалось'));assert.equal(bad.answer.value,'unchanged');assert.equal(bad.controls.size,0);bad.dispose();}
for(const widget of [own,literal,labels,unknown])widget.dispose();
console.log('Pitot converse widget PASS: three actual schemas, all four scoped minima with ties, 48 blank authored fields, real backend validation, alternate exact algebra, wrong/circular drafts, literal text, 8192 limit, reset, expiry and disposal.');
