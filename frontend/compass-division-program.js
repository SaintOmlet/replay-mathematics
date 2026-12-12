(() => {
  'use strict';
  let serial=0;
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const fields=spec?.fields;
    if(spec?.kind!=='compass_division_program'||!Array.isArray(fields)||!fields.length||fields.length>64||new Set(fields.map(f=>f?.key)).size!==fields.length||fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['expression','operation'].includes(f.kind)||f.kind==='expression'&&(!Array.isArray(f.variables)||f.variables.some(v=>typeof v!=='string')))) {
      container.textContent='Не удалось открыть общую программу построения.';return ()=>{};
    }
    const node=(tag,text)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el;};
    const id='compass-division-'+(++serial),fieldset=node('fieldset'),help=node('p'),controls=new Map(),handlers=[];
    fieldset.className='function-exercise';fieldset.append(node('legend','Своё построение для любого целого n ≥ 2'));
    help.id=id+'-help';help.className='mathlab__result';
    help.textContent='n — произвольное целое число частей, k — индекс цикла. Здесь сдаётся конечная программа построения, которая задаёт все промежуточные точки, а не список для одного n. Введи свои операции с предыдущими объектами, общие координаты и точные свидетели каждого перехода. Переменные формальные: проверка не ограничивается числовыми примерами. Поля числителей задаются при знаменателе n; его не нужно добавлять повторно. Операции line, circle, intersection не заменяются командой parallel. Обозначения объектов бери из условия.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,'n — число частей, k — индекс. Запиши общую программу построения.')||help);
    let saved=null,disposed=false;
    try {const value=JSON.parse(answer.value);if(value&&typeof value==='object'&&!Array.isArray(value)&&answer.value.length<=8192&&Object.values(value).every(v=>typeof v==='string'&&v.length<=240))saved=value;}catch{}
    const active=()=>!disposed&&!answer.disabled&&!fieldset.disabled&&!fieldset.closest?.('fieldset[disabled]');
    const listen=(el,type,fn)=>{el.addEventListener(type,fn);handlers.push([el,type,fn]);};
    const sections={auxLineOp:'1. Цикл равных шагов на вспомогательном луче',bridgeCircle1Op:'2. Параллель через реальные окружности и пересечения',partCircleOp:'3. Цикл всех точек деления',auxX:'4. Общие координаты и проверяемые инварианты'};
    for(const [index,f] of fields.entries()) {
      if(sections[f.key])fieldset.append(node('h3',sections[f.key]));
      const row=node('div'),label=node('label',f.label),input=node('input');row.className='function-field';input.id=id+'-'+index;label.htmlFor=input.id;
      input.type='text';input.inputMode='text';input.maxLength=240;input.autocomplete='off';input.spellcheck=false;input.required=true;input.className='field';
      input.setAttribute('aria-label',f.label);input.setAttribute('aria-describedby',help.id+' answer-error');input.setAttribute('data-division-program-field',f.key);
      input.placeholder=f.kind==='operation'?'Своя операция и ссылки на объекты':'Свой многочлен через '+f.variables.join(', ');
      input.value=saved?.[f.key]||'';const change=()=>{if(active())update(true);};listen(input,'input',change);listen(input,'change',change);
      controls.set(f.key,input);row.append(label,input);fieldset.append(row);
    }
    const status=node('p');status.className='field-error';status.setAttribute('role','status');status.hidden=true;fieldset.append(status);
    const reset=node('button','Очистить программу построения');reset.type='button';reset.className='btn plain compact';fieldset.append(reset);container.replaceChildren(fieldset);
    function update(emit) {answer.value=JSON.stringify(Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value])));status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи программу до 8192 знаков.';if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(reset,'click',()=>{if(!active())return;controls.forEach(input=>{input.value='';});update(true);});update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([el,type,fn])=>el.removeEventListener(type,fn));};
  }
  window.ReplayCompassDivisionProgram=Object.freeze({mount});
})();
