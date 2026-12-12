(() => {
  'use strict';
  let serial=0;
  function mount(container,spec,answer) {
    if(!container||!answer) return ()=>{};
    const fields=spec?.fields;
    if(!Array.isArray(fields)||!fields.length||fields.length>12||new Set(fields.map(f=>f?.key)).size!==fields.length||
       fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['number','expression','equation','choice'].includes(f.kind)||
         f.kind==='choice'&&(!Array.isArray(f.options)||!f.options.length||f.options.some(o=>!o||typeof o.value!=='string'||typeof o.label!=='string')))) {
      container.textContent='Не удалось открыть поля доказательства.';
      return ()=>{};
    }
    let disposed=false;
    const id='induction-certificate-'+(++serial);
    const fieldset=document.createElement('fieldset');fieldset.className='induction-certificate';
    const legend=document.createElement('legend');legend.textContent='Твои шаги доказательства';fieldset.append(legend);
    const help=document.createElement('p');help.className='muted compact-copy';help.id=id+'-help';
    help.textContent=spec.given?.mode==='divisibility'?
      'Используй u,v,k и числовые коэффициенты из условия. Гипотеза — полное равенство со знаком =; остальные выражения без =. Свидетель k целый. Число или дробь вводи точно; общий переход не заменяется проверкой примеров.':
      'В обычных полях x обозначает индекс n. В последнем полиномиальном поле x обозначает t=n−n₀≥0. Нижнюю границу раскрой и приведи; для разности после сдвига все коэффициенты должны быть неотрицательными. Числовые примеры не доказывают переход.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,spec.given?.mode==='divisibility'?'Запиши общий переход; свидетель k — целое число.':'В обычных полях x=n, в последнем x=n−n₀. Заполни шаги доказательства.')||help);
    let draft=null;
    if(answer.value) {
      try {
        const value=JSON.parse(answer.value);
        if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&
           fields.every(f=>Object.prototype.hasOwnProperty.call(value,f.key)&&typeof value[f.key]==='string'&&value[f.key].length<=160))draft=value;
      } catch { /* Broken saved input never becomes an assumed proof. */ }
    }
    const controls=new Map(),handlers=[];
    for(const [index,field] of fields.entries()) {
      const row=document.createElement('div');row.className='function-field';
      const label=document.createElement('label');label.textContent=field.label;label.htmlFor=id+'-'+index;
      const input=document.createElement(field.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;
      input.setAttribute('data-proof-field',field.key);input.setAttribute('data-graph-parameter',field.key);
      input.setAttribute('aria-label',field.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(field.kind==='choice') {
        const empty=document.createElement('option');empty.value='';empty.textContent='Выбери обоснование';input.append(empty);
        field.options.forEach(o=>{const option=document.createElement('option');option.value=o.value;option.textContent=o.label;input.append(option);});
      } else {
        input.type='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;
        input.placeholder=field.kind==='equation'?'Полное равенство через u,v,k':field.kind==='number'?'Точное число или дробь':'Полное выражение по условию';
      }
      const value=draft?.[field.key]||'';
      input.value=field.kind==='choice'&&!field.options.some(o=>o.value===value)?'':value;
      const handler=()=>{if(!disposed&&!fieldset.disabled)update(true);};input.addEventListener('input',handler);input.addEventListener('change',handler);
      handlers.push([input,handler]);controls.set(field.key,input);row.append(label,input);fieldset.append(row);
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить доказательство';fieldset.append(reset);
    container.replaceChildren(fieldset);
    function update(emit) {
      answer.value=JSON.stringify(Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value])));
      status.hidden=answer.value.length<=4096;status.textContent=status.hidden?'':'Сократи запись доказательства до 4096 знаков.';
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function clear(){if(!disposed&&!fieldset.disabled){for(const input of controls.values())input.value='';update(true);}}
    reset.addEventListener('click',clear);update(false);
    return ()=>{
      if(disposed)return;disposed=true;
      for(const [input,handler] of handlers){input.removeEventListener('input',handler);input.removeEventListener('change',handler);}
      reset.removeEventListener('click',clear);fieldset.remove();
    };
  }
  window.ReplayInductionCertificate=Object.freeze({mount});
})();
