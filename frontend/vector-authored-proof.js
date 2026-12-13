(() => {
  'use strict';
  let serial=0;
  const node=(tag,text)=>{const value=document.createElement(tag);if(text!==undefined)value.textContent=text;return value;};
  const object=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
  const keys=(value,expected)=>object(value)&&Object.keys(value).sort().join(',')===expected;
  const text=(value,max)=>typeof value==='string'&&value.length<=max;
  const list=(value,max,length)=>Array.isArray(value)&&value.length<=max&&value.every(item=>text(item,length));
  const split=raw=>raw.split(/[;,\s]+/).filter(Boolean);
  const empty=()=>({origin:'',aux:[],steps:[],final:[],witness:''});
  // Restore bounded wrong lists too: server arity checks must not erase authored work.
  const draft=value=>keys(value,'aux,final,origin,steps,witness')&&text(value.origin,8)&&text(value.witness,8)&&
    Array.isArray(value.aux)&&value.aux.length<=6&&value.aux.every(item=>keys(item,'name,weights')&&text(item.name,8)&&text(item.weights,240))&&
    Array.isArray(value.steps)&&value.steps.length<=24&&value.steps.every(step=>keys(step,'id,left,refs,right,rule,weights')&&text(step.id,12)&&
      ['', 'identity','combine'].includes(step.rule)&&text(step.left,240)&&text(step.right,240)&&list(step.refs,111,110)&&list(step.weights,272,271))&&list(value.final,111,110);
  function validSpec(spec){
    return object(spec)&&spec.kind==='vector_authored_proof'&&object(spec.given)&&['parallel_section','diagonal_midpoints','medians'].includes(spec.given.mode)&&
      ['p','q'].every(key=>Number.isInteger(spec.given[key])&&spec.given[key]>=1&&spec.given[key]<=10)&&
      Array.isArray(spec.points)&&spec.points.length>=3&&spec.points.length<=10&&spec.points.every(value=>typeof value==='string'&&/^[A-Z][A-Za-z0-9]{0,7}$/.test(value))&&new Set(spec.points).size===spec.points.length&&
      Array.isArray(spec.givens)&&spec.givens.length>=1&&spec.givens.length<=8&&spec.givens.every((value,index)=>object(value)&&value.id==='g'+(index+1)&&text(value.left,240)&&text(value.right,240)&&text(value.text,1000))&&
      Array.isArray(spec.targets)&&spec.targets.length>=1&&spec.targets.length<=8&&spec.targets.every(value=>object(value)&&text(value.left,240)&&text(value.right,240))&&
      Array.isArray(spec.guards)&&spec.guards.length>=1&&spec.guards.length<=4&&spec.guards.every(value=>object(value)&&value.kind==='noncollinear'&&Array.isArray(value.points)&&value.points.length===3&&value.points.every(point=>spec.points.includes(point))&&new Set(value.points).size===3)&&
      typeof spec.witness==='boolean'&&spec.witness===(spec.given.mode==='medians')&&text(spec.interpretation,2000)&&
      keys(spec.limits,'aux,coefficientBits,expression,raw,refs,steps')&&Object.entries({raw:8192,aux:6,steps:24,expression:240,refs:8,coefficientBits:64}).every(([key,value])=>spec.limits[key]===value);
  }
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    if(!validSpec(spec)){container.textContent='Не удалось открыть исходные данные авторского векторного доказательства.';return ()=>{};}
    let state=empty(),restored=false,disposed=false,handlers=[],dynamic=[],controlNumber=0;
    if(text(answer.value,8192)&&answer.value){try{const value=JSON.parse(answer.value);if(draft(value)){state=value;restored=true;}}catch{/* A damaged draft never becomes a sample solution. */}}
    const id='vector-authored-'+(++serial),fieldset=node('fieldset');fieldset.className='geometry-proof function-exercise';fieldset.append(node('legend','Твоё авторское векторное доказательство'));
    const instructions=node('p','Выбери своё начало. Можно самостоятельно назвать до 6 аффинных точек и записать до 24 шагов. pos(P) — радиус-вектор от выбранного начала; vec(P,Q) — вектор из P в Q. Разрешены +, -, *, /, скобки и точные рациональные числа. Численные примеры не доказывают общий случай.');
    fieldset.append(window.ReplayInputHelp?.prepare(instructions,'Выбери начало и добавь точки и шаги доказательства.')||instructions);
    const source=node('section');source.append(node('h3','Исходные данные'),node('p','Исходные точки: '+spec.points.join(', ')));
    spec.guards.forEach(guard=>source.append(node('p','Неколлинеарны: '+guard.points.join(', '))));
    spec.givens.forEach(given=>source.append(node('p',given.id+': '+given.left+' = '+given.right+' — '+given.text)));
    source.append(node('h3','Все цели'));spec.targets.forEach(target=>source.append(node('p',target.left+' = '+target.right)));
    source.append(node('p',spec.interpretation));fieldset.append(source);
    const help=node('details');help.append(node('summary','Правила и формат ввода'),node('p','Имя точки: заглавная латинская буква и до 7 букв или цифр. Веса точки вводи как Имя:дробь, через запятую; их сумма должна быть 1. Можно использовать исходные и ранее введённые точки. Определения доступны как a1, a2, … .'),node('p','Имя шага: строчная латинская буква, затем до 11 строчных букв, цифр или _. Имена g1… и a1… зарезервированы. identity — тождество при всех независимых координатах, без ссылок и коэффициентов. combine — точная линейная комбинация остатков равенств по своим ссылкам и коэффициентам в том же порядке. Ссылки и коэффициенты разделяй точкой с запятой. До 8 разных ссылок: g1…, a1… или предыдущие шаги. Циклы и ссылки вперёд запрещены. Посылки не подставляются автоматически.'),node('p','Каждый остаток — левая часть минус правая. Финальные ссылки должны покрыть все цели. Равенства проверит сервер. Неверные и незавершённые строки сохраняются как твой черновик. Общий предел 8192 знака.'));fieldset.append(help);
    const editing=node('div'),status=node('p'),reset=node('button','Сбросить собственное доказательство');status.className='field-error';status.setAttribute('role','status');reset.type='button';reset.className='btn plain compact';reset.setAttribute('data-vector-authored-reset','true');fieldset.append(editing,status,reset);container.replaceChildren(fieldset);
    function active(){if(disposed||answer.disabled)return false;for(let element=fieldset;element;element=element.parentNode)if(element.tagName==='FIELDSET'&&element.disabled)return false;return true;}
    function listen(element,event,fn,changing=false){element.addEventListener(event,fn);(changing?dynamic:handlers).push([element,event,fn]);}
    function showStatus(){status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи доказательство: общий предел 8192 знака.';}
    function save(emit){answer.value=JSON.stringify(state);showStatus();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    function control(parent,label,key,value,maxLength,onchange,options){
      const wrapper=node('div'),caption=node('label',label),input=node(options?'select':'input');wrapper.className='function-field';input.className='field';input.id=id+'-'+(++controlNumber);caption.htmlFor=input.id;
      input.setAttribute('aria-label',label);input.setAttribute('data-vector-authored-control',key);input.setAttribute('data-graph-parameter','vector-authored-'+key);
      if(options){[['','Выбери правило'],...options].forEach(([name,label])=>{const option=node('option',label);option.value=name;input.append(option);});}
      else{input.type='text';input.maxLength=maxLength;input.autocomplete='off';input.spellcheck=false;}
      input.value=value;wrapper.append(caption,input);parent.append(wrapper);
      listen(input,options?'change':'input',()=>{if(!active())return;onchange(input.value);save(true);},true);return input;
    }
    function button(parent,label,attribute,index,fn,disabled=false){const value=node('button',label);value.type='button';value.className='btn plain compact';value.disabled=disabled;value.setAttribute(attribute,index);listen(value,'click',()=>{if(!active()||value.disabled)return;fn();render();save(true);},true);parent.append(value);}
    function render(){
      dynamic.forEach(([element,event,fn])=>element.removeEventListener(event,fn));dynamic=[];editing.replaceChildren();
      control(editing,'Своё начало отсчёта: имя исходной или своей точки','origin',state.origin,8,value=>{state.origin=value;});
      if(spec.witness)control(editing,'Своя точка-свидетель вместо WITNESS','witness',state.witness,8,value=>{state.witness=value;});
      editing.append(node('h3','Свои аффинные вспомогательные точки'));
      state.aux.forEach((item,index)=>{
        const section=node('fieldset');section.className='proof-step';section.setAttribute('data-vector-authored-aux',String(index));section.append(node('legend','Определение a'+(index+1)));
        control(section,'Своё новое имя точки a'+(index+1),'aux-'+index+'-name',item.name,8,value=>{item.name=value;});
        control(section,'Аффинные веса a'+(index+1)+' (имя:дробь, через запятую)','aux-'+index+'-weights',item.weights,240,value=>{item.weights=value;});
        button(section,'Удалить определение a'+(index+1),'data-vector-authored-remove-aux',String(index),()=>state.aux.splice(index,1));editing.append(section);
      });
      button(editing,'Добавить свою точку','data-vector-authored-add-aux','true',()=>{if(state.aux.length<6)state.aux.push({name:'',weights:''});},state.aux.length>=6);
      editing.append(node('h3','Свой конечный DAG равенств'));
      state.steps.forEach((step,index)=>{
        const section=node('fieldset');section.className='proof-step';section.setAttribute('data-vector-authored-step',String(index));section.append(node('legend','Собственный шаг '+(index+1)));
        control(section,'Своё имя шага '+(index+1),'step-'+index+'-id',step.id,12,value=>{step.id=value;});
        control(section,'Правило шага '+(index+1),'step-'+index+'-rule',step.rule,0,value=>{step.rule=value;},[['identity','identity — тождество'],['combine','combine — линейная комбинация']]);
        control(section,'Своя левая часть шага '+(index+1),'step-'+index+'-left',step.left,240,value=>{step.left=value;});
        control(section,'Своя правая часть шага '+(index+1),'step-'+index+'-right',step.right,240,value=>{step.right=value;});
        control(section,'Свои предыдущие ссылки шага '+(index+1)+' (через ;)','step-'+index+'-refs',step.refs.join('; '),110,value=>{step.refs=split(value);});
        control(section,'Свои рациональные коэффициенты шага '+(index+1)+' (через ;)','step-'+index+'-weights',step.weights.join('; '),271,value=>{step.weights=split(value);});
        button(section,'Удалить шаг '+(index+1),'data-vector-authored-remove-step',String(index),()=>state.steps.splice(index,1));editing.append(section);
      });
      button(editing,'Добавить свой шаг','data-vector-authored-add-step','true',()=>{if(state.steps.length<24)state.steps.push({id:'',rule:'',left:'',right:'',refs:[],weights:[]});},state.steps.length>=24);
      editing.append(node('p','После удаления a1, a2, … перенумеруются. Имена шагов, ссылки, веса и финал не исправляются автоматически: проверь зависимости самостоятельно.'));
      control(editing,'Свои финальные ссылки на все доказанные цели (через ;)','final',state.final.join('; '),110,value=>{state.final=split(value);});
    }
    listen(reset,'click',()=>{if(!active())return;state=empty();render();save(true);});render();if(restored)showStatus();else save(false);
    return ()=>{if(disposed)return;disposed=true;[...handlers,...dynamic].forEach(([element,event,fn])=>element.removeEventListener(event,fn));fieldset.remove();};
  }
  window.ReplayVectorAuthoredProof=Object.freeze({mount});
})();
