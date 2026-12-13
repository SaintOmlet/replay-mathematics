(() => {
  'use strict';
  let serial=0;
  const modes=new Set(['rational_area','rational_arc','real_area','real_arc','minor_segment','reflex_segment','boundaries']);
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const fields=spec?.fields,mode=spec?.given?.mode;
    if(spec?.kind!=='circle_derivation'||!modes.has(mode)||!Array.isArray(fields)||!fields.length||fields.length>12||
       new Set(fields.map(f=>f?.key)).size!==fields.length||fields.some(f=>!f||typeof f.key!=='string'||!f.key||typeof f.label!=='string'||
       !['expression','choice'].includes(f.kind)||f.kind==='choice'&&(!Array.isArray(f.options)||!f.options.length||f.options.length>32||
       f.options.some(o=>!o||typeof o.value!=='string'||!o.value||typeof o.label!=='string')||new Set(f.options.map(o=>o.value)).size!==f.options.length))) {
      container.textContent='Не удалось открыть общий вывод формулы круга.';return ()=>{};
    }
    let disposed=false;
    const id='circle-derivation-'+(++serial),fieldset=document.createElement('fieldset');fieldset.className='circle-derivation';
    const legend=document.createElement('legend');legend.textContent='Твой вывод общей формулы';fieldset.append(legend);
    const help=document.createElement('p');help.className='mathlab__result';help.id=id+'-help';
    const context=mode.startsWith('real')?
      'Нужны обе рациональные границы и обе оценки ошибки для КАЖДОГО положительного целого n. В conclusion вводи разность, которую сжатие вынуждает равняться нулю. Конечное число проб не является доказательством.':
      mode.startsWith('rational')?'Запиши исходные геометрические равенства и свои множители: их полиномиальная комбинация должна точно дать conclusion без промежуточного x. Не используй доказываемую формулу как посылку.':
      mode==='boundaries'?'Пустая область, две равные половины и полный круг дают все граничные длины/площади. В полях дуг и областей вводи коэффициенты при π; triangle — сама площадь.':
      'p обозначает π, s=sinθ выбранной дуги. y — неотрицательная площадь треугольника, z — площадь сегмента. Сам запиши геометрические равенства и множители, исключающие y; у рефлексного угла s<0.';
    help.textContent=context+' Все буквы формальны при предпосылках условия. Вводи только левую часть без знака равенства; умножение через *, степень через ^. Разрешены точные числовые дроби, запрещены переменные в знаменателях и их неположительные степени. Равенства проверяются для всех переменных, а не по числовой сетке.';fieldset.append(window.ReplayInputHelp?.prepare(help,mode.startsWith('real')?'Дай обе границы и оценки ошибки для каждого положительного n.':mode.startsWith('rational')?'Запиши исходные равенства и общий вывод.':mode==='boundaries'?'В полях дуг и областей нужны коэффициенты при π; triangle — площадь.':'p=π, s=sinθ; y — площадь треугольника, z — площадь сегмента.')||help);
    let saved=null;
    if(answer.value) {
      try {
        const value=JSON.parse(answer.value);
        if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&
           fields.every(f=>Object.prototype.hasOwnProperty.call(value,f.key)&&typeof value[f.key]==='string'&&value[f.key].length<=160))saved=value;
      } catch { /* Invalid drafts never become assumed proof steps. */ }
    }
    const controls=new Map(),handlers=[];
    for(const [index,field] of fields.entries()) {
      const row=document.createElement('div');row.className='function-field';
      const label=document.createElement('label');label.textContent=field.label;label.htmlFor=id+'-'+index;
      const input=document.createElement(field.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;
      input.setAttribute('data-circle-derivation-field',field.key);input.setAttribute('data-graph-parameter',field.key);
      input.setAttribute('aria-label',field.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(field.kind==='choice') {
        const empty=document.createElement('option');empty.value='';empty.textContent='Выбери обоснование';input.append(empty);
        field.options.forEach(o=>{const option=document.createElement('option');option.value=o.value;option.textContent=o.label;input.append(option);});
      } else {
        input.type='text';input.inputMode='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;
        input.placeholder='Твой многочлен через '+(Array.isArray(field.variables)?field.variables.join(', '):'буквы условия');
      }
      const value=saved?.[field.key]||'';input.value=field.kind==='choice'&&!field.options.some(o=>o.value===value)?'':value;
      const handler=()=>{if(!disposed&&!fieldset.disabled)update(true);};input.addEventListener('input',handler);input.addEventListener('change',handler);
      controls.set(field.key,input);handlers.push([input,handler]);row.append(label,input);fieldset.append(row);
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить доказательство';fieldset.append(reset);
    container.replaceChildren(fieldset);
    function update(emit) {
      answer.value=JSON.stringify(Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value])));
      status.hidden=answer.value.length<=4096;status.textContent=status.hidden?'':'Сократи запись доказательства до4096 знаков.';
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function clear(){if(!disposed&&!fieldset.disabled){for(const input of controls.values())input.value='';update(true);}}
    reset.addEventListener('click',clear);update(false);
    return ()=>{
      if(disposed)return;disposed=true;
      handlers.forEach(([input,handler])=>{input.removeEventListener('input',handler);input.removeEventListener('change',handler);});
      reset.removeEventListener('click',clear);
    };
  }
  window.ReplayCircleDerivation=Object.freeze({mount});
})();
