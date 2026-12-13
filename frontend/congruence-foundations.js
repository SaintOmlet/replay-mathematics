(() => {
  'use strict';
  let serial=0;
  const counts={sas:12,asa:13,sss:19,hl:17,ha:15,la_adjacent:11,la_opposite:15,ssa_counterexample:10};
  const titles={sas:'SAS из единственности точки на луче',asa:'ASA из единственности пересечения лучей',sss:'SSS через доказанный серединный перпендикуляр',hl:'HL через два невозможных тупых угла',ha:'HA через восстановление угла и ASA',la_adjacent:'LA: угол при конце катета',la_opposite:'LA: угол напротив катета',ssa_counterexample:'Почему SSA недостаточен: общий контрпример'};
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const fields=spec?.fields,g=spec?.given,mode=g?.mode;
    if(spec?.kind!=='congruence_foundations'||!Object.prototype.hasOwnProperty.call(counts,mode)||!Number.isInteger(g.p)||g.p<1||g.p>10||!Number.isInteger(g.q)||g.q<1||g.q>10||!Array.isArray(fields)||fields.length!==counts[mode]||new Set(fields.map(f=>f?.key)).size!==fields.length||fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['expression','choice','fact','correspondence'].includes(f.kind)||f.kind==='expression'&&(!Array.isArray(f.variables)||!f.variables.length||f.variables.length>6||f.variables.some(v=>typeof v!=='string'))||f.kind==='choice'&&(!Array.isArray(f.options)||f.options.length<2||f.options.length>8||f.options.some(o=>!o||typeof o.value!=='string'||typeof o.label!=='string')))){
      container.textContent='Не удалось открыть общее доказательство признака.';return ()=>{};
    }
    let disposed=false;const id='congruence-foundations-'+(++serial),fieldset=document.createElement('fieldset');fieldset.className='congruence-foundations';
    const legend=document.createElement('legend');legend.textContent=titles[mode];fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent=mode==='ssa_counterexample'?'Все u,v,w строго положительны. Построй общий отражательный контрпример; числовой рисунок и готовый SSS не заменяют аргумент. Заполни собственные выражения отражения, разные длины и невырожденность.':
      'Доказывается сам общий признак для любых невырожденных треугольников. Доказываемый признак и готовый congruent запрещены как посылки. Запиши собственное соответствие, все три образа одного движения, необходимые лучи и точные выражения. Используй фактические имена вершин из условия и подписей. Свидетели и основания не заполняются автоматически. Выбранная общая открытая полуплоскость обязательна.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,mode==='ssa_counterexample'?'u,v,w > 0. Заполни общий контрпример.':'Докажи признак; сам доказываемый признак нельзя брать как посылку.')||help);
    if(mode==='sss'||mode==='hl'){const note=document.createElement('p');note.className='mathlab__result';note.textContent=mode==='sss'?'SSS: сначала выведи лемму через ранее доказанный SAS и половину угла. Готовая единственность пересечения окружностей и Пифагор запрещены.':'HL: оба прямых угла обязательны. Ближняя и дальняя вершины охватывают оба порядка на луче. Из равных гипотенуз используй SAS-лемму, затем сумму углов; Пифагор запрещён.';fieldset.append(note);}
    let saved=null;
    if(typeof answer.value==='string'&&answer.value.length<=8192){
      try{const value=JSON.parse(answer.value);if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&fields.every(f=>Object.prototype.hasOwnProperty.call(value,f.key)&&typeof value[f.key]==='string'&&value[f.key].length<=160))saved=value;}catch{/* A broken draft is not a proof. */}
    }
    const controls=new Map(),handlers=[];
    function listen(node,type,fn){node.addEventListener(type,fn);handlers.push([node,type,fn]);}
    for(const [index,f] of fields.entries()){
      const row=document.createElement('div');row.className='function-field';const label=document.createElement('label');label.textContent=f.label;label.htmlFor=id+'-'+index;
      const input=document.createElement(f.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;input.setAttribute('data-congruence-foundations-field',f.key);input.setAttribute('aria-label',f.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(f.kind==='choice'){
        [['','Выбери основание'],...f.options.map(o=>[o.value,o.label])].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});
      }else{input.type='text';input.inputMode='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;input.placeholder=f.kind==='expression'?'Собственный многочлен':f.kind==='correspondence'?'A:D,B:E,C:F с именами условия':'T(D)=A или ray(...) = ray(...)';}
      const value=saved?.[f.key]||'';input.value=f.kind==='choice'&&!f.options.some(o=>o.value===value)?'':value;
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);controls.set(f.key,input);row.append(label,input);
      if(f.kind==='expression'){const names=document.createElement('small');names.textContent='Формальные буквы: '+f.variables.join(', ')+'. Умножение через*, степень через^; переменные знаменатели запрещены.';row.append(names);}fieldset.append(row);
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Очистить доказательство';fieldset.append(reset);container.replaceChildren(fieldset);
    function update(emit){const values=Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value]));answer.value=JSON.stringify(values);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи сертификат до8192 знаков.';if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;controls.forEach(input=>{input.value='';});update(true);});update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([node,type,fn])=>node.removeEventListener(type,fn));};
  }
  window.ReplayCongruenceFoundations=Object.freeze({mount});
})();
