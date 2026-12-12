(() => {
  'use strict';
  let sequence=0;

  function symbols(parent,input,kind,changed,enabled) {
    const row=document.createElement('div');row.className='answer-composer__toolbar';
    row.setAttribute('role','group');row.setAttribute('aria-label','Знаки: '+input.getAttribute?.('aria-label'));
    const listeners=[];
    const entries=kind==='restrictions'?[['sin','sin()'],['cos','cos()'],['x','x'],['y','y'],['π','pi'],['≠0','!=0'],[';',';'],['Нет ограничений','all']]:
      [['sin','sin()'],['cos','cos()'],['tan','tan()'],['cot','cot()'],['x','x'],['y','y'],['π','pi'],['√','sqrt()'],['²','^2'],['(', '('],[')',')'],['+','+'],['−','-'],['×','*'],['/','/'],...(kind==='equation'?[['=','=']]:[])];
    for(const [label,text] of entries) {
      const button=document.createElement('button');button.type='button';button.className='answer-composer__button';button.textContent=label;
      button.setAttribute('data-trig-symbol',text);
      const handler=()=>{
        if(!enabled())return;
        if(text==='all'){input.value='all';changed();return;}
        const start=input.selectionStart??input.value.length,end=input.selectionEnd??start;
        const selection=input.value.slice(start,end);
        const insertion=text.endsWith('()')?text.slice(0,-1)+selection+')':text;
        if(input.value.length-(end-start)+insertion.length>input.maxLength)return;
        input.value=input.value.slice(0,start)+insertion+input.value.slice(end);
        const caret=start+insertion.length-(text.endsWith('()')?1:0);
        input.focus?.();input.setSelectionRange?.(caret,caret);changed();
      };
      button.addEventListener('click',handler);listeners.push([button,handler]);row.append(button);
    }
    parent.append(row);
    return ()=>listeners.forEach(([button,handler])=>button.removeEventListener('click',handler));
  }

  function mountDerivation(container,spec,answer) {
    const fields=spec.fields,allowed=new Set(['expression','equation','choice','restrictions']);
    if(!Array.isArray(fields)||!fields.length||fields.length>12||new Set(fields.map(f=>f?.key)).size!==fields.length||
      fields.some(f=>!f||typeof f.key!=='string'||!f.key||typeof f.label!=='string'||!allowed.has(f.kind)||
        f.kind==='choice'&&(!Array.isArray(f.options)||!f.options.length||f.options.length>32||f.options.some(o=>typeof o?.value!=='string'||typeof o?.label!=='string')))){
      container.textContent='Не удалось открыть шаги вывода.';return ()=>{};
    }
    const id='trig-proof-'+(++sequence),controls=new Map(),listeners=[],cleanups=[];
    let disposed=false;
    const fieldset=document.createElement('fieldset');fieldset.className='trig-identity';
    const legend=document.createElement('legend');legend.textContent='Твой вывод по шагам';fieldset.append(legend);
    const help=document.createElement('p');help.className='muted compact-copy';help.textContent='Самостоятельно запиши промежуточные выражения и равенства, выбери основание каждого перехода. Кнопки вставляют знаки и функции. Для равенства нужны обе части; в конце сохрани всю исходную ОДЗ. Одна конечная формула не заменяет вывод.';
    fieldset.append(window.ReplayInputHelp?.prepare?window.ReplayInputHelp.prepare(help,'Запиши выражения и выбери основания каждого шага.'):help);
    function enabled(){return !disposed&&!fieldset.disabled;}
    function update(emit=true) {
      if(!enabled())return;
      answer.value=JSON.stringify(Object.fromEntries([...controls].map(([key,input])=>[key,input.value])));
      status.hidden=answer.value.length<=4096;status.textContent=status.hidden?'':'Сократи запись: общий предел 4096 знаков.';
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    const changed=()=>update();
    fields.forEach((field,index)=>{
      const group=document.createElement('div');group.className='function-field';
      const label=document.createElement('label');label.htmlFor=id+'-'+index;label.textContent=field.label;
      const input=document.createElement(field.kind==='choice'?'select':'input');
      input.id=label.htmlFor;input.className='field';input.required=true;input.value='';
      input.setAttribute('data-trig-proof-field',field.key);input.setAttribute('data-graph-parameter',field.key);input.setAttribute('aria-label',field.label);
      if(field.kind==='choice') {
        const blank=document.createElement('option');blank.value='';blank.textContent='Выбери основание';input.append(blank);
        field.options.forEach(option=>{const node=document.createElement('option');node.value=option.value;node.textContent=option.label;input.append(node);});
      } else {input.type='text';input.maxLength=384;input.autocomplete='off';input.spellcheck=false;}
      group.append(label,input);
      if(field.kind!=='choice')cleanups.push(symbols(group,input,field.kind,changed,enabled));
      for(const type of ['input','change']){input.addEventListener(type,changed);listeners.push([input,type,changed]);}
      controls.set(field.key,input);fieldset.append(group);
    });
    try {
      const draft=JSON.parse(answer.value);
      if(draft&&typeof draft==='object'&&!Array.isArray(draft)&&Object.keys(draft).length===fields.length&&
        fields.every(f=>typeof draft[f.key]==='string'&&draft[f.key].length<=384&&(f.kind!=='choice'||!draft[f.key]||f.options.some(o=>o.value===draft[f.key]))))
        controls.forEach((input,key)=>{input.value=draft[key];});
    }catch{}
    const status=document.createElement('p');status.className='field-error';status.setAttribute('role','status');status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить ввод';
    const clear=()=>{if(enabled()){controls.forEach(input=>{input.value='';});update();}};
    reset.addEventListener('click',clear);fieldset.append(reset);container.replaceChildren(fieldset);update(false);
    return ()=>{if(disposed)return;disposed=true;listeners.forEach(([node,type,fn])=>node.removeEventListener(type,fn));cleanups.forEach(fn=>fn());reset.removeEventListener('click',clear);fieldset.remove();};
  }

  function mount(container,spec,answer) {
    if(!container||!answer) return ()=>{};
    if(spec?.kind==='trig_derivation')return mountDerivation(container,spec,answer);
    if(!spec||typeof spec.source!=='string'||spec.source.length>512||
       spec.assumptions!==undefined&&(typeof spec.assumptions!=='string'||spec.assumptions.length>256)) {
      container.textContent='Не удалось открыть тригонометрическое задание.';
      return ()=>{};
    }
    let disposed=false;
    const prefix='trig-identity-'+(++sequence);
    const fieldset=document.createElement('fieldset');fieldset.className='trig-identity';
    const legend=document.createElement('legend');legend.textContent='Выражение и исходная область';fieldset.append(legend);
    const help=document.createElement('p');help.id=prefix+'-help';help.className='muted compact-copy';
    help.textContent='Вводи sin(x), cos(x), tan(x), cot(x), pi, sqrt(2), x и y. Квадрат: sin(x)^2. Во втором поле перечисли исходные условия sin(x)!=0;cos(y)!=0; если исключений нет, введи all. После сокращения условия сохраняются. Вместе допускается до 512 знаков.';
    fieldset.append(window.ReplayInputHelp?.prepare?window.ReplayInputHelp.prepare(help,'Введи преобразованное выражение и сохрани исходную ОДЗ.'):help);
    if(spec.assumptions&&spec.assumptions!=='all') {
      const assumptions=document.createElement('p');assumptions.className='mathlab__result';
      assumptions.textContent='Дополнительные условия задания: '+spec.assumptions+'. Сохрани их вместе с исходными полюсами.';
      fieldset.append(assumptions);
    }
    const controls={};
    const symbolCleanups=[];
    for(const [key,label,max] of [['expression','Преобразованное выражение',384],['restrictions','Исходные ограничения (или all)',256]]) {
      const group=document.createElement('div');group.className='function-field';
      const tag=document.createElement('label');tag.htmlFor=prefix+'-'+key;tag.textContent=label;
      const input=document.createElement('input');input.type='text';input.className='field';input.id=tag.htmlFor;
      input.maxLength=max;input.required=true;input.autocomplete='off';input.spellcheck=false;
      input.setAttribute('data-trig-field',key);input.setAttribute('data-graph-parameter',key);
      input.setAttribute('aria-describedby',help.id+' answer-error');input.setAttribute('aria-label',label);
      input.placeholder=key==='expression'?'Например 2*sin(x)*cos(x)':'Например sin(x)!=0;cos(y)!=0 или all';
      controls[key]=input;group.append(tag,input);fieldset.append(group);
      symbolCleanups.push(symbols(group,input,key==='restrictions'?'restrictions':'expression',changed,()=>!disposed&&!fieldset.disabled));
    }
    if(answer.value) {
      try {
        const draft=JSON.parse(answer.value);
        if(draft&&typeof draft==='object'&&!Array.isArray(draft)&&Object.keys(draft).length===2&&
            Object.keys(controls).every(key=>Object.prototype.hasOwnProperty.call(draft,key)&&typeof draft[key]==='string'&&draft[key].length<=controls[key].maxLength)) {
          for(const key of Object.keys(controls)) controls[key].value=draft[key];
        }
      } catch { /* Broken draft is never converted to a guessed answer. */ }
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const actions=document.createElement('div');actions.className='graph-actions';
    const all=document.createElement('button');all.type='button';all.className='btn plain compact';all.textContent='Нет исключений (all)';
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить ввод';
    actions.append(all,reset);fieldset.append(actions);container.replaceChildren(fieldset);
    function update(emit) {
      answer.value=JSON.stringify({expression:controls.expression.value,restrictions:controls.restrictions.value});
      status.hidden=answer.value.length<=512;
      status.textContent=status.hidden?'':'Сократи запись: суммарно допускается до 512 знаков.';
      if(emit) answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function changed() {if(!disposed&&!fieldset.disabled) update(true);}
    function noExclusions() {if(!disposed&&!fieldset.disabled) {controls.restrictions.value='all';update(true);}}
    function clear() {if(!disposed&&!fieldset.disabled) {for(const input of Object.values(controls)) input.value='';update(true);}}
    for(const input of Object.values(controls)) input.addEventListener('input',changed);
    all.addEventListener('click',noExclusions);reset.addEventListener('click',clear);update(false);
    return ()=>{
      if(disposed) return;disposed=true;
      for(const input of Object.values(controls)) input.removeEventListener('input',changed);
      symbolCleanups.forEach(cleanup=>cleanup());
      all.removeEventListener('click',noExclusions);reset.removeEventListener('click',clear);fieldset.remove();
    };
  }
  window.ReplayTrigIdentity=Object.freeze({mount});
})();
