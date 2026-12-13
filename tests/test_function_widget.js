'use strict';
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const {spawnSync}=require('node:child_process');

class UIEvent {
  constructor(type,options={}) {Object.assign(this,{type,bubbles:false},options);}
  preventDefault(){this.defaultPrevented=true;}
}
class Element {
  constructor(tag) {this.tagName=tag.toUpperCase();this.children=[];this.attributes=new Map();this.events=new Map();this._text='';this.value='';this.disabled=false;this.style={};this.clientWidth=480;this.clientHeight=270;}
  append(...children) {children.forEach(child=>{child.parentNode=this;this.children.push(child);});}
  replaceChildren(...children) {this.children.forEach(child=>{child.parentNode=null;});this.children=[];this.append(...children);}
  insertBefore(child,next) {const index=next?this.children.indexOf(next):-1;child.parentNode=this;if(index<0)this.children.push(child);else this.children.splice(index,0,child);}
  removeChild(child) {const index=this.children.indexOf(child);if(index>=0){this.children.splice(index,1);child.parentNode=null;}}
  get nextSibling() {const siblings=this.parentNode?.children||[];return siblings[siblings.indexOf(this)+1]||null;}
  focus() {if(this.doc)this.doc.activeElement=this;}
  getBoundingClientRect(){return{left:0,top:0,width:this.clientWidth,height:this.clientHeight};}
  setPointerCapture(id){this.pointer=id;}
  getAttribute(key){return this.attributes.get(key)??null;}
  setSelectionRange(start,end) {this.selectionStart=start;this.selectionEnd=end;}
  set textContent(value) {this._text=String(value);this.replaceChildren();}
  get textContent() {return this._text+this.children.map(child=>child.textContent).join(' ');}
  setAttribute(key,value) {this.attributes.set(key,String(value));}
  removeAttribute(key) {this.attributes.delete(key);}
  addEventListener(type,callback) {if(!this.events.has(type)) this.events.set(type,new Set());this.events.get(type).add(callback);}
  removeEventListener(type,callback) {this.events.get(type)?.delete(callback);}
  dispatchEvent(event) {event.target??=this;[...(this.events.get(event.type)||[])].forEach(fn=>fn(event));if(event.bubbles) this.parentNode?.dispatchEvent(event);}
}
const descendants=node=>node.children.flatMap(child=>[child,...descendants(child)]);
const attr=(node,key)=>node.attributes.get(key);
function environment(withComposer=false,withViewport=false) {
  const context={window:{},Intl,Event:UIEvent,document:{createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>{assert.equal(ns,'http://www.w3.org/2000/svg');return new Element(tag);}}};
  vm.createContext(context);
  vm.runInContext(readFileSync('frontend/input-help.js','utf8'),context);
  for(const key of ['createElement','createElementNS']){
    const create=context.document[key];context.document[key]=(...args)=>{const element=create(...args);element.doc=context.document;return element;};
  }
  if(withViewport)vm.runInContext(readFileSync('frontend/graph.js','utf8'),context);
  if(withComposer) vm.runInContext(readFileSync('frontend/answer-composer.js','utf8'),context);
  vm.runInContext(readFileSync('frontend/function-exercise.js','utf8'),context);
  return context.window.ReplayFunctionExercise;
}
const api=environment();
const spec={kind:'function',fields:[
  ...[0,1,2,3].map(index=>({key:'y'+index,kind:'number',label:'Значение y '+index})),
  {key:'formula',kind:'expression',label:'Формула от x'},
  {key:'roots',kind:'roots',label:'Все нули'},
  {key:'domain',kind:'interval_set',label:'Область определения'},
  {key:'isFunction',kind:'choice',label:'Является функцией?',options:[{value:'yes',label:'Да'},{value:'no',label:'Нет'}]},
],table:{x:[-2,0,1,3],fields:['y0','y1','y2','y3']},
given:{mode:'points',points:[[-2,-1],[0,0],[1,2]],segments:[{from:[-2,-1],to:[0,0],leftClosed:true,rightClosed:true}],showTable:false}};
function mount(value=spec,draft='',widgetApi=api) {
  const form=new Element('form'),host=new Element('div'),answer=new Element('input');answer.value=draft;
  form.append(host,answer);const drafts=[];form.addEventListener('input',event=>drafts.push({value:answer.value,target:event.target}));
  const dispose=widgetApi.mount(host,value,answer),all=descendants(host);
  const inputs=new Map(all.filter(node=>attr(node,'data-function-field')).map(node=>[attr(node,'data-function-field'),node]));
  return {form,host,answer,drafts,dispose,inputs,fieldset:all.find(node=>node.tagName==='FIELDSET'),reset:all.find(node=>node.tagName==='BUTTON'&&node.textContent==='Сбросить ввод'),
    svgs:all.filter(node=>node.tagName==='SVG'),details:all.find(node=>node.tagName==='DETAILS'&&node.children.some(child=>child.tagName==='SUMMARY'&&child.textContent==='Исходные точки и границы')),
    change(key,value,type='input') {const control=inputs.get(key);control.value=value;control.dispatchEvent(new UIEvent(type,{bubbles:true}));}};
}
const nodes=(svg,tag)=>descendants(svg).filter(node=>node.tagName===tag.toUpperCase());
const compact=mount();
const compactHelp=descendants(compact.host).find(node=>node.tagName==='DETAILS'&&node.children.some(child=>child.tagName==='SUMMARY'&&child.textContent==='Как выполнить'));
assert(compactHelp&&!compactHelp.open,'Procedural instructions start collapsed');
assert.match(compactHelp.textContent,/Конечное множество/,'Full original input syntax remains available');
assert(!descendants(compactHelp).some(node=>['INPUT','SELECT','SVG'].includes(node.tagName)),'Given graph and answer controls must remain outside instructional disclosure');
assert.match(compact.host.children[0].textContent,/Заполни поля ответа; нужные знаки доступны кнопками/);
compact.dispose();
const wordProblem=mount({...spec,kind:'text_model'});
assert(!descendants(wordProblem.host).some(node=>node.className==='input-help'),'Word-problem widget help is outside this simplification scope');wordProblem.dispose();
const navigable=mount(spec,'',environment(true,true));
const viewButton=(action,index=0)=>descendants(navigable.host).filter(node=>attr(node,'data-viewport-action')===action)[index];
const originalRaw=navigable.answer.value,originalDraftCount=navigable.drafts.length;
viewButton('fifty').dispatchEvent(new UIEvent('click'));
assert.match(navigable.host.textContent,/x: -50…50 · y: -50…50/);
assert.equal(navigable.answer.value,originalRaw);assert.equal(navigable.drafts.length,originalDraftCount);
const givenSvg=navigable.svgs[0];givenSvg.clientWidth=960;givenSvg.clientHeight=270;
givenSvg.dispatchEvent(new UIEvent('pointerdown',{pointerId:3,button:0,clientX:480,clientY:135}));
givenSvg.dispatchEvent(new UIEvent('pointermove',{pointerId:3,clientX:520,clientY:135}));
givenSvg.dispatchEvent(new UIEvent('pointerup',{pointerId:3,clientX:520,clientY:135}));
assert.match(navigable.host.textContent,/x: -60…40 · y: -50…50/,'SVG pan accounts for preserveAspectRatio letterboxing');
assert.equal(navigable.answer.value,originalRaw);assert.equal(navigable.drafts.length,originalDraftCount);
viewButton('fit').dispatchEvent(new UIEvent('click'));assert(!navigable.host.textContent.includes('x: -60…40'));
navigable.dispose();const priorText=navigable.host.textContent;viewButton('fifty').dispatchEvent(new UIEvent('click'));assert.equal(navigable.host.textContent,priorText);
const markers=svg=>nodes(svg,'circle');
const segments=svg=>nodes(svg,'line').filter(node=>attr(node,'data-function-segment'));
const blanks=Object.fromEntries(spec.fields.map(field=>[field.key,'']));
const empty=mount();
assert.deepEqual(JSON.parse(empty.answer.value),blanks,'All fields start genuinely blank and use string values');
assert.equal(empty.drafts.length,0,'Mount must not save an answer attempt');
assert.equal(empty.inputs.size,8);assert.equal(empty.svgs.length,2);
assert.equal(markers(empty.svgs[0]).length,3);assert.equal(segments(empty.svgs[0]).length,0,'Discrete given points must never be connected');
assert.equal(markers(empty.svgs[1]).length,0,'Blank y values must not become zero');
assert.equal(empty.details.open,false,'showTable:false collapses rather than removes the accessible table');
assert.ok(empty.host.textContent.includes('Исходные точки и границы'));
assert.ok(nodes(empty.svgs[0],'text').some(node=>node.textContent==='x'));
assert.ok(nodes(empty.svgs[0],'text').some(node=>node.textContent==='y'));
assert.ok(nodes(empty.svgs[0],'text').some(node=>node.textContent==='(−2; −1)'||node.textContent==='(-2; -1)'),'Coordinates are labelled explicitly');
empty.inputs.forEach((control,key)=>{assert.equal(control.required,true);assert.equal(attr(control,'data-graph-parameter'),key);assert.ok(attr(control,'aria-describedby').includes('answer-error'));if(control.tagName==='INPUT')assert.equal(control.maxLength,160);});
assert.equal(empty.inputs.get('isFunction').tagName,'SELECT');
assert.equal(empty.inputs.get('isFunction').children[0].value,'');

empty.change('y0','-3/2');empty.change('y1','0');empty.change('y2','1/-2');empty.change('y3','1/0');
assert.deepEqual(JSON.parse(empty.answer.value),{...blanks,y0:'-3/2',y1:'0',y2:'1/-2',y3:'1/0'});
assert.equal(markers(empty.svgs[1]).length,3,'Fractions, negative values and zero are plotted; division by zero is not');
assert.equal(segments(empty.svgs[1]).length,0,'A table preview must not invent a domain by connecting points');
assert.ok(attr(empty.svgs[1],'aria-label').includes('(0; 0)'),'Constant zero is a real submitted table value');
assert.ok(attr(empty.svgs[1],'aria-label').includes('-1,5')||attr(empty.svgs[1],'aria-label').includes('−1,5'));
assert.ok(empty.drafts.some(event=>event.target===empty.answer),'Hidden answer events bubble to the normal form draft listener');
empty.change('formula','2*x-1');empty.change('roots','-2;0;2');empty.change('domain','(-inf;2] U {3}');empty.change('isFunction','yes','change');
const complete=JSON.parse(empty.answer.value);
assert.equal(complete.domain,'(-inf;2] U {3}');assert.equal(complete.roots,'-2;0;2');assert.equal(complete.isFunction,'yes');
const restored=mount(spec,empty.answer.value);assert.deepEqual(JSON.parse(restored.answer.value),complete);assert.equal(markers(restored.svgs[1]).length,3);
const beforeGiven=attr(empty.svgs[0],'aria-label');empty.change('formula','globalThis.hacked=1');assert.equal(attr(empty.svgs[0],'aria-label'),beforeGiven,'Entering an expression never changes the given graph or evaluates code');
assert.equal(globalThis.hacked,undefined);
for(const raw of ['', 'not JSON','[]','null','{"y0":"2"}',JSON.stringify({...blanks,y0:2}),JSON.stringify({...blanks,extra:'answer'})]) {
  const bad=mount(spec,raw);assert.deepEqual(JSON.parse(bad.answer.value),blanks,'Corrupt or structurally invalid drafts cannot create default answers');bad.dispose();
}
const invalidChoice=mount(spec,JSON.stringify({...blanks,isFunction:'unknown'}));assert.equal(invalidChoice.inputs.get('isFunction').value,'');invalidChoice.dispose();
empty.reset.dispatchEvent(new UIEvent('click'));assert.deepEqual(JSON.parse(empty.answer.value),blanks);assert.equal(markers(empty.svgs[1]).length,0);assert.equal(attr(empty.svgs[0],'aria-label'),beforeGiven);
empty.change('y0','2');const beforeDisabled=empty.answer.value;empty.fieldset.disabled=true;empty.change('y0','5');empty.change('isFunction','no','change');empty.reset.dispatchEvent(new UIEvent('click'));assert.equal(empty.answer.value,beforeDisabled,'Expired controls cannot mutate the saved answer');
empty.fieldset.disabled=false;empty.dispose();empty.change('y0','9');empty.reset.dispatchEvent(new UIEvent('click'));assert.equal(empty.answer.value,beforeDisabled,'Disposed controls no longer write a draft');empty.dispose();

const segmented={kind:'function',fields:[{key:'range',kind:'interval_set',label:'Множество значений'}],given:{mode:'segments',points:[[0,2]],showTable:true,segments:[
  {from:[-3,1],to:[0,1],leftClosed:false,rightClosed:true},
  {from:[0,1],to:[2,-1],leftClosed:false,rightClosed:false},
]}};
const graph=mount(segmented);assert.equal(graph.details.open,true);
assert.equal(segments(graph.svgs[0]).length,2);assert.equal(markers(graph.svgs[0]).length,4,'Shared endpoints are merged, isolated points retained');
assert.equal(markers(graph.svgs[0]).filter(node=>attr(node,'data-function-point')==='open').length,2);
assert.equal(markers(graph.svgs[0]).filter(node=>attr(node,'data-function-point')==='closed').length,2,'An endpoint included by any segment remains filled');
assert.ok(graph.host.textContent.includes('Исключено'));assert.ok(attr(graph.svgs[0],'aria-label').includes('исключённым'));
graph.change('range','{-1} U [0;2)');assert.equal(JSON.parse(graph.answer.value).range,'{-1} U [0;2)');graph.dispose();
for(const [raw,value] of [['0',0],['−3/2',-1.5],['1/-2',-.5],[' -0,25 ',-.25],['1/0',null],['NaN',null],['1e3',null],['',null],['x+1',null]]) assert.equal(api.previewNumber(raw),value);
const malformed=mount({fields:[null]});assert.match(malformed.host.textContent,/Не удалось/);malformed.dispose();
restored.dispose();
const twoLines=mount({kind:'function',fields:['m1','b1','m2','b2','x0','y0'].map(key=>({key,kind:'number',label:key})),
  linePreview:{lines:[{m:'m1',b:'b1'},{m:'m2',b:'b2'}],marker:{x:'x0',y:'y0'}}});
assert.equal(segments(twoLines.svgs[0]).length,0);
twoLines.change('m1','1');twoLines.change('b1','1');twoLines.change('m2','-1');twoLines.change('b2','3');
assert.equal(segments(twoLines.svgs[0]).length,2,'Both independently entered lines are shown');
assert.equal(markers(twoLines.svgs[0]).length,0,'No intersection is computed or supplied automatically');
twoLines.change('x0','1');twoLines.change('y0','2');
assert.equal(markers(twoLines.svgs[0]).length,1,'Only the submitted point is marked');
assert.ok(attr(twoLines.svgs[0],'aria-label').includes('(1; 2)'));
twoLines.change('y0','99');assert.ok(attr(twoLines.svgs[0],'aria-label').includes('(1; 99)'),'Wrong input must not be silently replaced by the true intersection');
twoLines.dispose();
const generalSpec={kind:'function',fields:[...['a1','b1','c1','a2','b2','c2'].map(key=>({key,kind:'number',label:key})),
  {key:'position',kind:'choice',label:'Число решений',options:[{value:'one',label:'Одно'},{value:'none',label:'Ноль'},{value:'many',label:'Бесконечно много'}]},
  ...['x0','y0'].map(key=>({key,kind:'roots',label:key}))],
  linePreview:{lines:[{a:'a1',b:'b1',c:'c1'},{a:'a2',b:'b2',c:'c2'}],marker:{x:'x0',y:'y0'}}};
const general=mount(generalSpec);
assert.equal(segments(general.svgs[0]).length,0,'No coefficients are copied from the task or inferred');
for(const [key,value] of Object.entries({a1:'1',b1:'0',c1:'-3/2',a2:'-1',b2:'1',c2:'2'}))general.change(key,value);
let lines=segments(general.svgs[0]);assert.equal(lines.length,2);
assert.equal(attr(lines[0],'x1'),attr(lines[0],'x2'),'A nonzero A with zero B draws a vertical line');
assert.equal(attr(lines[0],'y1'),'225');assert.equal(attr(lines[0],'y2'),'25','Vertical line fills the current viewport');
assert.notEqual(attr(lines[1],'x1'),attr(lines[1],'x2'));assert.equal(attr(lines[1],'stroke-dasharray'),'6 4');
assert.equal(markers(general.svgs[0]).length,0,'The true vertical intersection is never computed for the learner');
assert.match(general.host.textContent,/x=[−-]1,5/);assert.match(attr(general.svgs[0],'aria-label'),/x=[−-]1,5/);
general.change('x0','-3/2');general.change('y0','99');
assert.equal(markers(general.svgs[0]).length,1);assert.ok(attr(general.svgs[0],'aria-label').includes('99'));
lines=segments(general.svgs[0]);assert.equal(attr(lines[0],'y1'),'225');assert.equal(attr(lines[0],'y2'),'25','A distant learner marker cannot shorten a vertical line');
// Two distinct verticals, then coincident verticals, must both stay observable.
general.change('a2','2');general.change('b2','0');general.change('c2','4');general.change('x0','∅');general.change('y0','∅');
lines=segments(general.svgs[0]);assert.equal(lines.length,2);assert.notEqual(attr(lines[0],'x1'),attr(lines[1],'x1'));assert.equal(markers(general.svgs[0]).length,0);
general.change('c2','-3');lines=segments(general.svgs[0]);assert.equal(lines.length,2);assert.equal(attr(lines[0],'x1'),attr(lines[1],'x1'));assert.equal(attr(lines[1],'stroke-dasharray'),'6 4','A scaled coincident line remains shown separately as a dashed stroke');
general.change('a2','0');assert.equal(segments(general.svgs[0]).length,1,'A=B=0 does not render a bogus line');
assert.ok(!attr(general.svgs[0],'aria-label').includes('NaN'));
general.change('a1','');assert.equal(segments(general.svgs[0]).length,0,'Blank is not a zero coefficient');
general.change('a1','1');general.change('a2','1');general.change('c2','2');
const generalDraft=general.answer.value;const generalRestore=mount(generalSpec,generalDraft);
assert.equal(generalRestore.answer.value,generalDraft);assert.equal(segments(generalRestore.svgs[0]).length,2);
general.fieldset.disabled=true;general.change('a1','9');assert.equal(general.answer.value,generalDraft,'Expiry guards apply equally to general-line controls');
general.fieldset.disabled=false;general.reset.dispatchEvent(new UIEvent('click'));assert.equal(segments(general.svgs[0]).length,0);assert.equal(markers(general.svgs[0]).length,0);
general.dispose();generalRestore.dispose();
const figureSpec={kind:'function',sameScale:true,fields:['xA','yA','xB','yB','xC','yC','xD','yD'].map(key=>({key,kind:'number',label:key})),
  given:{mode:'segments',segments:[{from:[0,0],to:[2,0],leftClosed:true,rightClosed:true},{from:[2,0],to:[2,2],leftClosed:true,rightClosed:true}],showTable:false},
  figurePreview:{vertices:['A','B','C','D'].map(name=>({x:'x'+name,y:'y'+name,label:name+'′'})),closed:true}};
const figure=mount(figureSpec);assert.equal(figure.svgs.length,2);assert.equal(markers(figure.svgs[1]).length,0);
const length=line=>Math.hypot(Number(attr(line,'x2'))-Number(attr(line,'x1')),Number(attr(line,'y2'))-Number(attr(line,'y1')));
const sourceEdges=segments(figure.svgs[0]);assert.ok(Math.abs(length(sourceEdges[0])-length(sourceEdges[1]))<1e-9,'Source geometry uses equal x/y units');
for(const [key,value] of Object.entries({xA:'0',yA:'0',xB:'2',yB:'0',xC:'2',yC:'2',xD:'0',yD:'2'}))figure.change(key,value);
let imageEdges=segments(figure.svgs[1]);assert.equal(imageEdges.length,4,'All four submitted vertices form a closed polygon');
assert.ok(Math.abs(length(imageEdges[0])-length(imageEdges[1]))<1e-9,'Image geometry also uses equal x/y units');
assert.equal(markers(figure.svgs[1]).length,4);assert.ok(nodes(figure.svgs[1],'text').some(node=>node.textContent.startsWith('A′ ')));
assert.ok(figure.host.textContent.includes('Твои координаты вершин'));assert.ok(figure.host.textContent.includes('Твой x'));
figure.change('xB','');assert.equal(markers(figure.svgs[1]).length,3);assert.equal(segments(figure.svgs[1]).length,2,'Missing vertex breaks adjacent edges; no invented replacement or skipped bridge');
figure.change('xB','-3/2');const imageDraft=figure.answer.value;const figureRestored=mount(figureSpec,imageDraft);assert.equal(segments(figureRestored.svgs[1]).length,4);
figure.fieldset.disabled=true;figure.change('yB','99');assert.equal(figure.answer.value,imageDraft);figure.fieldset.disabled=false;
figure.reset.dispatchEvent(new UIEvent('click'));assert.equal(markers(figure.svgs[1]).length,0);assert.equal(segments(figure.svgs[1]).length,0);assert.equal(segments(figure.svgs[0]).length,2);
figure.dispose();figureRestored.dispose();

// With the composer loaded, set fields use real structured controls while the
// original proxies keep the exact composite grading and draft contracts.
const composedApi=environment(true);
const composedSpec={kind:'function',fields:[{key:'roots',kind:'roots',label:'Нули'},
  {key:'domain',kind:'interval_set',label:'Область определения'},
  {key:'formula',kind:'expression',label:'Формула'}]};
const composed=mount(composedSpec,'',composedApi);
const owner=(widget,key)=>descendants(widget.host).find(node=>attr(node,'data-composer-owner')===key);
const composerField=(widget,key,name)=>descendants(owner(widget,key)).find(node=>attr(node,'data-composer-field')===name);
function composerInput(widget,key,name,value) {const node=composerField(widget,key,name);assert.ok(node);node.value=value;node.dispatchEvent(new UIEvent('input',{bubbles:true}));}
function composerClick(widget,key,name) {const node=descendants(owner(widget,key)).find(node=>attr(node,'data-composer-action')===name);assert.ok(node,name);if(!node.disabled)node.dispatchEvent(new UIEvent('click'));}
assert.equal(composed.inputs.get('roots').type,'hidden');assert.equal(composed.inputs.get('domain').type,'hidden');
assert.equal(attr(composed.inputs.get('roots'),'data-graph-parameter'),undefined,'Errors must focus visible composer inputs rather than hidden proxies');
assert.deepEqual(JSON.parse(composed.answer.value),{roots:'',domain:'',formula:''});assert.equal(composed.drafts.length,0);
composerInput(composed,'roots','0','-1');composerClick(composed,'roots','add');composerInput(composed,'roots','1','1');
composerClick(composed,'domain','0-left-infinity');composerClick(composed,'domain','0-right-infinity');
const formulaToolbar=composed.inputs.get('formula').nextSibling;
const symbol=name=>descendants(formulaToolbar).find(node=>attr(node,'data-toolbar-symbol')===name);
assert.ok(symbol('x'));assert.equal(symbol('y'),undefined);assert.equal(symbol('sqrt'),undefined);assert.equal(symbol('equals'),undefined);
symbol('x').dispatchEvent(new UIEvent('click'));symbol('square').dispatchEvent(new UIEvent('click'));assert.equal(JSON.parse(composed.answer.value).formula,'x^2');
composed.change('formula','x^2-1');const composedRaw=composed.answer.value;
assert.deepEqual(JSON.parse(composedRaw),{roots:'-1;1',domain:'(-inf;+inf)',formula:'x^2-1'});
assert.ok(composed.drafts.some(event=>event.target===composed.answer&&event.value===composedRaw),'Nested changes reach the outer hidden-answer draft listener');
const composedRestore=mount(composedSpec,composedRaw,composedApi);assert.equal(composedRestore.answer.value,composedRaw);assert.equal(composedRestore.drafts.length,0);
assert.equal(composerField(composedRestore,'roots','0').value,'-1');assert.equal(composerField(composedRestore,'roots','1').value,'1');
assert.ok(owner(composedRestore,'domain').textContent.includes('−∞'));
composed.fieldset.disabled=true;composerInput(composed,'roots','0','-9');composerClick(composed,'domain','empty');symbol('x').dispatchEvent(new UIEvent('click'));assert.equal(composed.answer.value,composedRaw);
composed.fieldset.disabled=false;composed.reset.dispatchEvent(new UIEvent('click'));
assert.deepEqual(JSON.parse(composed.answer.value),{roots:'',domain:'',formula:''});assert.equal(composerField(composed,'roots','0').value,'');assert.equal(composerField(composed,'domain','0-left').value,'');
const staleNested=composerField(composed,'roots','0');const prior=composed.answer.value;composed.dispose();staleNested.value='5';staleNested.dispatchEvent(new UIEvent('input'));assert.equal(composed.answer.value,prior);
const plane=mount({kind:'plane_region',fields:[{key:'boundary1',kind:'expression',label:'Граница'},
  {key:'projection',kind:'interval_set',label:'Проекция'}]},'',composedApi);
const planeSymbols=descendants(plane.inputs.get('boundary1').nextSibling).map(node=>attr(node,'data-toolbar-symbol'));
assert.ok(planeSymbols.includes('x')&&planeSymbols.includes('y'));assert.ok(!planeSymbols.includes('sqrt'));
assert.ok(descendants(owner(plane,'projection')).some(node=>attr(node,'data-toolbar-symbol')==='sqrt'),'Exact plane projection endpoints retain radical entry');
composerInput(plane,'projection','0-left','-sqrt(2)');composerInput(plane,'projection','0-right','sqrt(2)');composerClick(plane,'projection','0-left-closed');composerClick(plane,'projection','0-right-closed');
assert.equal(JSON.parse(plane.answer.value).projection,'[-sqrt(2);sqrt(2)]');plane.dispose();
const proofVariables=mount({kind:'locus_certificate',fields:[{key:'identity',kind:'expression',label:'Общее тождество',variables:['a','b','c']}]},'',composedApi);
const proofSymbols=descendants(proofVariables.inputs.get('identity').nextSibling).map(node=>attr(node,'data-toolbar-symbol'));
assert.ok(proofSymbols.includes('a')&&proofSymbols.includes('b')&&proofSymbols.includes('c'));assert.ok(!proofSymbols.includes('x'));assert.equal(proofVariables.inputs.get('identity').value,'','Proof is still authored by the student');proofVariables.dispose();
const fixtureTarget=JSON.stringify({roots:'1;-1',domain:'R',formula:'(x-1)*(x+1)'});
const grade=spawnSync('python',['-X','utf8','-c','import json,sys\nfrom backend.grading import structured_matches\nspec,raw,target=json.load(sys.stdin)\nprint(json.dumps(structured_matches(raw,spec,target)))'],{input:JSON.stringify([composedSpec,composedRaw,fixtureTarget]),encoding:'utf8'});
assert.equal(grade.status,0,grade.stderr);assert.equal(JSON.parse(grade.stdout),true,'Nested UI output passes the existing real composite grader');
composedRestore.dispose();
const lineFixture=spawnSync('python',['-c','import json;from backend.curriculum import generate;q=generate("g8-course-coordinates",656);print(json.dumps(q["response"]))'],{encoding:'utf8'});
assert.equal(lineFixture.status,0,lineFixture.stderr);
const implicitSpec=JSON.parse(lineFixture.stdout),implicit=mount(implicitSpec,'',composedApi);
assert.deepEqual([...implicit.inputs.keys()],['a','b','c']);
assert.deepEqual(JSON.parse(implicit.answer.value),{a:'',b:'',c:''},'Line coefficients are independently authored');
implicit.change('a','16');implicit.change('b','9');implicit.change('c','-6');
const implicitGrade=spawnSync('python',['-c','import json,sys;from backend.grading import structured_matches;r,a=json.load(sys.stdin);print(json.dumps(structured_matches(a,r,None)))'],{input:JSON.stringify([implicitSpec,implicit.answer.value]),encoding:'utf8'});
assert.equal(implicitGrade.status,0,implicitGrade.stderr);assert.equal(JSON.parse(implicitGrade.stdout),true,'Three numeric fields pass the actual implicit-line grader');
const implicitRestored=mount(implicitSpec,implicit.answer.value,composedApi);assert.equal(implicitRestored.inputs.get('b').value,'9');
implicit.dispose();implicitRestored.dispose();
console.log('Function widget checks passed: exact raw fields, fractions/zero, choices, semantic tables, discrete and segmented graphs, endpoint inclusion, preview, drafts, reset, expiry and cleanup.');
