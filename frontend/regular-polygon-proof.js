(() => {
  'use strict';
  let serial=0;
  const sections={definition:'1. Определение и внешний поворот',translationX:'2. Построй изометрию и её неподвижную точку',nextEdgeX:'3. Перенеси вывод на весь контур',midpointX:'4. Радиусы, апофема, все стороны и площадь',angleDenominator:'5. Общие углы и половина треугольника',reflectionX:'6. Симметрии всего многоугольника'};
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const fields=spec?.fields,given=spec?.given;
    if(spec?.kind!=='regular_polygon_proof'||given?.domain!=='integer_n_ge3'||!Number.isInteger(given.p)||given.p<1||given.p>10||!Number.isInteger(given.q)||given.q<1||given.q>10||!Array.isArray(fields)||fields.length!==44||new Set(fields.map(f=>f?.key)).size!==fields.length||fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['expression','choice'].includes(f.kind)||f.kind==='expression'&&(!Array.isArray(f.variables)||f.variables.length<1||f.variables.length>6||f.variables.some(v=>typeof v!=='string'))||f.kind==='choice'&&(!Array.isArray(f.options)||f.options.length<2||f.options.length>8||f.options.some(o=>!o||typeof o.value!=='string'||typeof o.label!=='string')))){
      container.textContent='Не удалось открыть общее доказательство многоугольника.';return ()=>{};
    }
    let disposed=false;const id='regular-polygon-proof-'+(++serial),fieldset=document.createElement('fieldset');fieldset.className='regular-polygon-proof';
    const legend=document.createElement('legend');legend.textContent='Твой вывод: сначала построй центр';fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent='n — произвольное целое≥3, не номер показанного примера. Сначала выведи поворот из равных сторон и углов; центр и окружности ещё не даны. Построй изометрию, её неподвижную точку и докажи внутреннее положение. Затем переходи к радиусам, углам, всем n касаниям и симметриям. Вводи собственные многочлены; умножение через*, степень через^. Числители и знаменатели формул заполняются отдельно; переменные знаменатели и неположительные степени внутри выражения запрещены. Проверка выполняется после отправки.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,'n — произвольное целое ≥3. Центр и окружности нужно доказать.')||help);
    let saved=null;
    if(typeof answer.value==='string'&&answer.value.length<=8192){
      try{const value=JSON.parse(answer.value);if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&fields.every(f=>Object.prototype.hasOwnProperty.call(value,f.key)&&typeof value[f.key]==='string'&&value[f.key].length<=160))saved=value;}catch{/* Broken drafts are not proof steps. */}
    }
    const controls=new Map(),handlers=[];
    function listen(node,type,fn){node.addEventListener(type,fn);handlers.push([node,type,fn]);}
    for(const [index,f] of fields.entries()){
      if(sections[f.key]){const heading=document.createElement('h3');heading.textContent=sections[f.key];fieldset.append(heading);}
      const row=document.createElement('div');row.className='function-field';const label=document.createElement('label');label.textContent=f.label;label.htmlFor=id+'-'+index;
      const input=document.createElement(f.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;input.setAttribute('data-regular-polygon-proof-field',f.key);input.setAttribute('aria-label',f.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(f.kind==='choice'){
        [['','Выбери основание'],...f.options.map(o=>[o.value,o.label])].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});
      }else{input.type='text';input.inputMode='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;input.placeholder='Собственный многочлен';}
      const value=saved?.[f.key]||'';input.value=f.kind==='choice'&&!f.options.some(o=>o.value===value)?'':value;
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);controls.set(f.key,input);row.append(label,input);
      if(f.kind==='expression'){const names=document.createElement('small');names.textContent='Формальные буквы: '+f.variables.join(', ');row.append(names);}fieldset.append(row);
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Очистить доказательство';fieldset.append(reset);container.replaceChildren(fieldset);
    function update(emit){const values=Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value]));answer.value=JSON.stringify(values);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи сертификат до8192 знаков.';if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;controls.forEach(input=>{input.value='';});update(true);});update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([node,type,fn])=>node.removeEventListener(type,fn));};
  }
  window.ReplayRegularPolygonProof=Object.freeze({mount});
})();
