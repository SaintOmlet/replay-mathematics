(() => {
  'use strict';
  let serial=0;
  const node=(tag,text)=>{const value=document.createElement(tag);if(text!==undefined)value.textContent=text;return value;};
  const object=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
  const string=(value,max)=>typeof value==='string'&&value.length<=max;
  const groups=new Set(['bc','cd','da','ab','construction','algebra','geometry']);
  function valid(spec){
    const cases=[['bc','BC','ABCD'],['cd','CD','BCDA'],['da','DA','CDAB'],['ab','AB','DABC']];
    return object(spec)&&spec.kind==='pitot_converse_proof'&&object(spec.given)&&spec.given.mode==='strict_convex'&&
      ['p','q'].every(key=>Number.isInteger(spec.given[key])&&spec.given[key]>=1&&spec.given[key]<=10)&&
      object(spec.limits)&&spec.limits.raw===8192&&spec.limits.expression===240&&
      Array.isArray(spec.cases)&&spec.cases.length===4&&spec.cases.every((value,index)=>object(value)&&value.id===cases[index][0]&&value.minimum===cases[index][1]&&Array.isArray(value.order)&&value.order.join('')===cases[index][2]&&Array.isArray(value.assumptions)&&value.assumptions.length===3&&value.assumptions.every(item=>string(item,32)))&&
      Array.isArray(spec.fields)&&spec.fields.length>=20&&spec.fields.length<=64&&new Set(spec.fields.map(field=>field?.key)).size===spec.fields.length&&
      spec.fields.every(field=>object(field)&&typeof field.key==='string'&&/^[a-zA-Z][a-zA-Z0-9_]{0,31}$/.test(field.key)&&string(field.label,1000)&&groups.has(field.group)&&
        (field.kind==='expression'&&Array.isArray(field.variables)&&field.variables.length>=1&&field.variables.length<=6&&new Set(field.variables).size===field.variables.length&&field.variables.every(value=>typeof value==='string'&&/^[a-z]$/.test(value))||
         field.kind==='choice'&&Array.isArray(field.options)&&field.options.length>=2&&field.options.length<=8&&new Set(field.options.map(option=>option?.value)).size===field.options.length&&field.options.every(option=>object(option)&&string(option.value,64)&&option.value!==''&&string(option.label,1500))))&&
      cases.every(([key])=>'abcd'.split('').every(local=>spec.fields.some(field=>field.group===key&&field.key===key+'_'+local&&field.kind==='expression'))&&spec.fields.some(field=>field.group===key&&field.key===key+'_pitot'&&field.kind==='expression'));
  }
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    if(!valid(spec)){container.textContent='Не удалось открыть общий сертификат обратной теоремы Пито.';return ()=>{};}
    let disposed=false,saved=null;
    if(string(answer.value,8192)&&answer.value){try{const value=JSON.parse(answer.value);if(object(value)&&Object.keys(value).length===spec.fields.length&&spec.fields.every(field=>Object.hasOwn(value,field.key)&&string(value[field.key],240)))saved=value;}catch{/* A malformed draft never becomes a worked proof. */}}
    const id='pitot-converse-'+(++serial),fieldset=node('fieldset');fieldset.className='geometry-proof function-exercise';fieldset.append(node('legend','Твоё общее доказательство обратной теоремы Пито'));
    fieldset.append(node('p','Дано: произвольный строго выпуклый ABCD, a=AB,b=BC,c=CD,d=DA>0, a+c=b+d. Цель: один внутренний круг касается всех четырёх действительных сторон. Не предполагай его существование. Все буквы формальны; числовая проба не доказывает общий случай.'));
    fieldset.append(node('p','Четыре области ниже отдельны. В их полях буквы означают исходные стороны; запиши локальные a,b,c,d через исходные и множитель исходного остатка Пито. Общий блок затем применяется отдельно в каждом случае с его циклическим переименованием. Равные минимумы допускаются; гипотезы разных случаев не смешиваются.'));
    const scopes=new Map();
    for(const item of spec.cases){const section=node('fieldset');section.className='proof-step';section.setAttribute('data-pitot-converse-case',item.id);section.append(node('legend','Случай: '+item.minimum+' минимальна'),node('p','Локальные вершины A,B,C,D = '+item.order.join(', ')+'. Только в этой области: '+item.assumptions.join('; ')+'.'));fieldset.append(section);scopes.set(item.id,section);}
    for(const [key,title,help] of [
      ['construction','Построение по внутренним биссектрисам','Локальная b≤a,c,d. Внутренние биссектрисы B,C имеют половинные углы β,γ∈(0,90°); k=cotβ>0,l=cotγ>0. O — их пересечение, E,F,G — основания перпендикуляров на BA,BC,CD. Запиши числитель радиуса и два числителя касательных частей с одним положительным знаменателем. Это ещё не окружность четырёхугольника.'],
      ['algebra','Твои общие выражения и переходы','Для этого источника X='+spec.given.p+'*x,Y='+spec.given.q+'*y при x,y>0; BE=BF=X,CF=CG=Y,X+Y=b. u=AE,v=DG. H сначала произвольное основание перпендикуляра на полной AD; AH — знаковая проекция. Вводи многочлены без знака равенства, * и ^; переменные знаменатели задавай отдельным полем.'],
      ['geometry','Обоснования областей, контактов и внутреннего положения','Даже верная алгебра требует геометрических оснований. Отдельно обоснуй первые три контакта, положение четвёртого контакта и внутренний полуплан AD через E в открытой AB. Касание продолжений и внешний круг не принимаются.']]){
      const section=node('section');section.append(node('h3',title),node('p',help));fieldset.append(section);scopes.set(key,section);
    }
    const controls=new Map(),handlers=[];
    function active(){if(disposed||answer.disabled)return false;for(let value=fieldset;value;value=value.parentNode)if(value.tagName==='FIELDSET'&&value.disabled)return false;return true;}
    function listen(element,event,fn){element.addEventListener(event,fn);handlers.push([element,event,fn]);}
    for(const [index,field] of spec.fields.entries()){
      const row=node('div'),label=node('label',field.label),input=node(field.kind==='choice'?'select':'input');row.className='function-field';input.className='field';input.id=id+'-'+index;label.htmlFor=input.id;input.required=true;input.setAttribute('aria-label',field.label);input.setAttribute('data-pitot-converse-field',field.key);input.setAttribute('data-graph-parameter','pitot-'+field.key);
      if(field.kind==='choice'){
        [['','Выбери основание'],...field.options.map(option=>[option.value,option.label])].forEach(([value,text])=>{const option=node('option',text);option.value=value;input.append(option);});
        const previous=saved?.[field.key];if(previous&&!field.options.some(option=>option.value===previous)){const unknown=node('option','Сохранённое неизвестное основание: '+previous);unknown.value=previous;input.append(unknown);}
      }else{input.type='text';input.maxLength=240;input.autocomplete='off';input.spellcheck=false;}
      input.value=saved?.[field.key]||'';controls.set(field.key,input);row.append(label,input);
      if(field.kind==='expression')row.append(node('small','Буквы только этого поля: '+field.variables.join(', ')));
      scopes.get(field.group).append(row);
      listen(input,field.kind==='choice'?'change':'input',()=>{if(active())save(true);});
    }
    const status=node('p'),reset=node('button','Сбросить собственное доказательство');status.className='field-error';status.setAttribute('role','status');reset.type='button';reset.className='btn plain compact';reset.setAttribute('data-pitot-converse-reset','true');fieldset.append(status,reset);container.replaceChildren(fieldset);
    function showStatus(){status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи доказательство: общий предел 8192 знака.';}
    function save(emit){answer.value=JSON.stringify(Object.fromEntries(spec.fields.map(field=>[field.key,controls.get(field.key).value])));showStatus();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(reset,'click',()=>{if(!active())return;controls.forEach(input=>{input.value='';});save(true);});if(saved)showStatus();else save(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([element,event,fn])=>element.removeEventListener(event,fn));fieldset.remove();};
  }
  window.ReplayPitotConverseProof=Object.freeze({mount});
})();
