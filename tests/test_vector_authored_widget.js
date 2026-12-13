'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),{readFileSync}=require('node:fs'),{execFileSync}=require('node:child_process');
class UIEvent{constructor(type,options={}){Object.assign(this,{type,bubbles:false},options);}}
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;}
  append(...children){children.forEach(child=>{child.remove();child.parentNode=this;this.children.push(child);});}
  remove(){if(this.parentNode){this.parentNode.children=this.parentNode.children.filter(child=>child!==this);this.parentNode=null;}}
  replaceChildren(...children){this.children.forEach(child=>child.parentNode=null);this.children=[];this.append(...children);}
  set textContent(value){this._text=String(value);this.replaceChildren();}get textContent(){return this._text+this.children.map(child=>child.textContent).join(' ');}
  set innerHTML(value){throw Error('Labels must use plain text');}
  setAttribute(key,value){this.attributes.set(key,String(value));}
  addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn);}
  removeEventListener(type,fn){this.events.get(type)?.delete(fn);}
  dispatchEvent(event){event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles)this.parentNode?.dispatchEvent(event);}
}
const all=node=>node.children.flatMap(child=>[child,...all(child)]),attr=(node,key)=>node.attributes.get(key);
const context={window:{},Event:UIEvent,document:{createElement:tag=>new Element(tag)}};
vm.runInNewContext(readFileSync('frontend/vector-authored-proof.js','utf8'),context);
const fixtures=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json;from backend import vector_authored_stage4 as M;print(json.dumps([{'response':M.descriptor(mode,p,q),'proof':M.sample(mode,p,q)} for mode in M.MODES for p,q in [(1,1),(10,9)]]))"],{encoding:'utf8'}));
const blank=()=>({origin:'',aux:[],steps:[],final:[],witness:''});
function mount(spec=fixtures[0].response,draft=''){
  const host=new Element('div'),answer=new Element('input'),form=new Element('form');answer.value=draft;form.append(host,answer);const updates=[];form.addEventListener('input',event=>updates.push({target:event.target,raw:answer.value}));
  const dispose=context.window.ReplayVectorAuthoredProof.mount(host,spec,answer);
  return {host,answer,form,updates,dispose,get fieldset(){return all(host).find(node=>node.tagName==='FIELDSET');},
    control(key){const found=all(host).find(node=>attr(node,'data-vector-authored-control')===key);assert(found,key);return found;},
    change(key,value){const input=this.control(key);input.value=value;input.dispatchEvent(new UIEvent(input.tagName==='SELECT'?'change':'input',{bubbles:true}));},
    click(key,index='true'){const button=all(host).find(node=>attr(node,'data-vector-authored-'+key)===String(index));assert(button,key+' '+index);button.dispatchEvent(new UIEvent('click'));},
    addAux(item){this.click('add-aux');const i=JSON.parse(this.answer.value).aux.length-1;this.change('aux-'+i+'-name',item.name);this.change('aux-'+i+'-weights',item.weights);},
    addStep(step){this.click('add-step');const i=JSON.parse(this.answer.value).steps.length-1;for(const [key,value] of Object.entries(step))this.change('step-'+i+'-'+key,Array.isArray(value)?value.join('; '):value);}};
}
const answers=[];
for(const fixture of fixtures){
  const {response:spec,proof}=fixture,before=JSON.stringify(spec),widget=mount(spec);
  assert.deepEqual(JSON.parse(widget.answer.value),blank());assert.equal(widget.updates.length,0,'Mount does not announce a student edit');
  assert.equal(all(widget.host).filter(node=>attr(node,'data-vector-authored-step')!==undefined).length,0);
  assert.equal(all(widget.host).filter(node=>attr(node,'data-vector-authored-aux')!==undefined).length,0);
  assert.equal(widget.control('origin').value,'');assert.equal(widget.control('final').value,'');
  if(spec.witness)assert.equal(widget.control('witness').value,'');
  else assert(!all(widget.host).some(node=>attr(node,'data-vector-authored-control')==='witness'));
  for(const point of spec.points)assert(widget.host.textContent.includes(point));
  for(const given of spec.givens)assert(widget.host.textContent.includes(given.id+': '+given.left+' = '+given.right));
  for(const target of spec.targets)assert(widget.host.textContent.includes(target.left+' = '+target.right));
  for(const auxiliary of proof.aux)widget.addAux(auxiliary);
  widget.change('origin',proof.origin);if(spec.witness)widget.change('witness',proof.witness);
  for(const step of proof.steps)widget.addStep(step);widget.change('final',proof.final.join('; '));
  assert.deepEqual(JSON.parse(widget.answer.value),proof,spec.given.mode+' complete authored graph matches actual backend schema');
  assert.equal(JSON.stringify(spec),before,'Source descriptor remains untouched');assert(widget.updates.some(event=>event.target===widget.answer));
  answers.push({response:spec,raw:widget.answer.value});
  const exact='  '+widget.answer.value+'\n',restored=mount(spec,exact);assert.equal(restored.answer.value,exact,'Restoring retains the raw draft without an artificial edit');assert.equal(restored.control('origin').value,proof.origin);
  const frozen=restored.answer.value,oldControl=restored.control('origin'),oldReset=all(restored.host).find(node=>attr(node,'data-vector-authored-reset'));
  restored.fieldset.disabled=true;restored.change('origin','No');restored.change('final','fake');restored.click('add-step');restored.click('add-aux');restored.click('remove-step',0);restored.click('reset');assert.equal(restored.answer.value,frozen,'Expired proof ignores all synthetic mutations');
  restored.fieldset.disabled=false;restored.answer.disabled=true;restored.change('origin','No');restored.click('reset');assert.equal(restored.answer.value,frozen,'Disabled answer is immutable');restored.answer.disabled=false;
  const outer=new Element('fieldset');outer.disabled=true;restored.form.append(outer);outer.append(restored.host);restored.change('origin','No');assert.equal(restored.answer.value,frozen,'An inherited disabled fieldset blocks handlers');outer.disabled=false;
  const updateCount=restored.updates.length;restored.dispose();restored.dispose();assert.equal(restored.host.children.length,0);oldControl.value='Fake';oldControl.dispatchEvent(new UIEvent('input'));oldReset.dispatchEvent(new UIEvent('click'));assert.equal(restored.answer.value,frozen);assert.equal(restored.updates.length,updateCount,'Disposed listeners cannot change or announce an answer');
  widget.click('reset');assert.deepEqual(JSON.parse(widget.answer.value),blank());widget.dispose();
}
const checked=JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json,sys;from backend import vector_authored_stage4 as M;print(json.dumps([M.verify(item['raw'],item['response']) for item in json.load(sys.stdin)]))"],{input:JSON.stringify(answers),encoding:'utf8'}));assert.deepEqual(checked,fixtures.map(()=>true),'The actual server verifier accepts every proof entered through the UI');

const median=fixtures.find(item=>item.response.witness),own=mount(median.response),A=median.response.points[0],B=median.response.points[1],C=median.response.points[2];
own.addAux({name:'User7',weights:A+':1/3,'+B+':1/3,'+C+':1/3'});own.change('origin','User7');own.change('witness','User7');
own.addStep({id:'route_own',rule:'identity',left:'vec('+A+','+C+')',right:'vec('+A+','+B+')+vec('+B+','+C+')',refs:[],weights:[]});
for(const [index,step] of median.proof.steps.entries())own.addStep({...step,id:'own_'+index,left:step.left.replace(',P)',',User7)'),right:step.right});
own.change('final','own_0; own_1; own_2');const ownRaw=own.answer.value;
assert.equal(JSON.parse(execFileSync('python',['-X','utf8','-B','-c',"import json,sys;from backend import vector_authored_stage4 as M;x=json.load(sys.stdin);print(json.dumps(M.verify(x['raw'],x['response'])))"],{input:JSON.stringify({raw:ownRaw,response:median.response}),encoding:'utf8'})),true,'Own names, own origin at an auxiliary point, identity and non-sample step IDs work end to end');
own.change('step-0-left','pos(Unknown)');own.change('step-0-rule','combine');own.change('step-0-refs','future; route_own');own.change('step-0-weights','0; -7/3');own.change('final','missing');
const wrong=own.answer.value,wrongRestore=mount(median.response,wrong);assert.equal(wrongRestore.answer.value,wrong,'Wrong algebra, unknown names, cycles and finals remain editable drafts');assert.equal(wrongRestore.control('step-0-weights').value,'0; -7/3');
own.change('step-0-refs','g1;g2;a1;one;two;three;four;five;six');own.change('step-0-weights','9'.repeat(40));own.change('final','overlong_name_here');const invalidList=mount(median.response,own.answer.value);assert.equal(invalidList.answer.value,own.answer.value,'Authored lists that exceed server arity, identifier or rational limits still restore as wrong drafts');invalidList.dispose();own.change('final','missing');
own.click('remove-aux',0);assert.equal(JSON.parse(own.answer.value).origin,'User7');assert.equal(JSON.parse(own.answer.value).witness,'User7');assert.deepEqual(JSON.parse(own.answer.value).steps[1].refs,['a1','g1'],'Removing an auxiliary never silently repairs dependencies');
own.click('remove-step',0);assert.equal(JSON.parse(own.answer.value).steps[0].id,'own_0');assert.deepEqual(JSON.parse(own.answer.value).final,['missing'],'Deleting a row never renames authored steps or repairs final refs');
const stale=own.control('step-0-left');own.click('add-step');const current=own.answer.value;stale.value='stale';stale.dispatchEvent(new UIEvent('input'));assert.equal(own.answer.value,current,'Re-rendered controls have no stale handlers');
own.click('reset');own.click('add-step');assert.deepEqual(JSON.parse(own.answer.value).steps,[{id:'',rule:'',left:'',right:'',refs:[],weights:[]}],'Adding a row never fills in an ID, rule or correct equality');
const partial=own.answer.value,partialRestore=mount(median.response,partial);assert.equal(partialRestore.answer.value,partial,'A genuinely unfinished own row restores');
for(let index=0;index<27;index++)own.click('add-step');for(let index=0;index<9;index++)own.click('add-aux');assert.equal(JSON.parse(own.answer.value).steps.length,24);assert.equal(JSON.parse(own.answer.value).aux.length,6);assert(all(own.host).find(node=>attr(node,'data-vector-authored-add-step')).disabled);assert(all(own.host).find(node=>attr(node,'data-vector-authored-add-aux')).disabled);
own.change('step-0-left','<img src=x onerror=bad()>');const literal=mount(median.response,own.answer.value);assert.equal(literal.control('step-0-left').value,'<img src=x onerror=bad()>');assert(!all(literal.host).some(node=>node.tagName==='IMG'));
const sourceLiteral=mount({...fixtures[0].response,givens:fixtures[0].response.givens.map(given=>({...given,text:'<script>bad()</script>'}))});assert(sourceLiteral.host.textContent.includes('<script>bad()</script>'));assert(!all(sourceLiteral.host).some(node=>node.tagName==='SCRIPT'));
assert.equal(own.control('origin').maxLength,8);assert.equal(own.control('step-0-id').maxLength,12);assert.equal(own.control('step-0-left').maxLength,240);assert.equal(own.control('aux-0-weights').maxLength,240);
for(let index=0;index<24;index++){own.change('step-'+index+'-left','x'.repeat(240));own.change('step-'+index+'-right','y'.repeat(240));}
assert(own.answer.value.length>8192);const status=all(own.host).find(node=>attr(node,'role')==='status');assert.equal(status.hidden,false);assert(status.textContent.includes('8192'),'Oversized proofs get an explicit raw limit error');own.click('reset');assert(status.hidden);
for(const raw of ['not JSON',JSON.stringify({...blank(),aux:[{name:'X',weights:'A:1',injected:true}]}),JSON.stringify({...blank(),steps:[{id:'foo',rule:'axiom',left:'0',right:'0',refs:[],weights:[]}]}),JSON.stringify({...blank(),extra:'bad'})]){const damaged=mount(median.response,raw);assert.deepEqual(JSON.parse(damaged.answer.value),blank());damaged.dispose();}
for(const spec of [{...fixtures[0].response,kind:'other'},{...fixtures[0].response,points:['<img>']},{...fixtures[0].response,limits:{...fixtures[0].response.limits,raw:16384}},{...fixtures[0].response,targets:null},{...fixtures[0].response,witness:true}]){const invalid=mount(spec,'unchanged');assert(invalid.host.textContent.includes('Не удалось'));assert.equal(invalid.answer.value,'unchanged');assert.equal(invalid.fieldset,undefined);invalid.dispose();}
for(const widget of [own,wrongRestore,partialRestore,literal,sourceLiteral])widget.dispose();
console.log('Vector authored widget PASS: six real backend fixtures, own affine origin/names/identity/DAG, blank inputs, raw and incomplete drafts, literal text, row limits, 8192 status, expiry, reset and disposal.');
