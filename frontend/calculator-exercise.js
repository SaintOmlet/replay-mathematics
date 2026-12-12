(() => {
  'use strict';
  let sequence=0;
  function mount(container,spec,answer) {
    const section=document.createElement('section'),tool=document.createElement('fieldset'),legend=document.createElement('legend');
    legend.textContent='Вычислитель';tool.append(legend);
    const help=document.createElement('p');help.className='mathlab__result';help.textContent='Введи числа, скобки, + − * / ^ и sqrt. Например (2+3)/8. Вычисление не заполняет ответ за тебя. Дисплей показывает 10 значащих цифр; E означает степень10.';tool.append(window.ReplayInputHelp?.prepare(help,'Вычисли выражение; ответ запиши отдельно.')||help);
    const label=document.createElement('label'),input=document.createElement('input'),id='calculator-tool-'+(++sequence);
    label.htmlFor=id;label.textContent='Выражение для вычислителя';input.id=id;input.type='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;input.setAttribute('aria-label',label.textContent);
    const button=document.createElement('button');button.type='button';button.textContent='Вычислить';button.className='btn secondary';
    const output=document.createElement('p');output.className='mathlab__result';output.setAttribute('role','status');output.setAttribute('aria-live','polite');output.textContent='Вычислений пока нет.';
    tool.append(label,input,button,output);section.append(tool);
    const form=document.createElement('div');section.append(form);container.replaceChildren(section);
    const disposeForm=window.ReplayFunctionExercise.mount(form,{...spec,kind:'calculator'},answer);
    let disposed=false,pending=null,serial=0;
    function changed(){serial++;pending?.abort();pending=null;output.textContent='Выражение изменено. Нажми «Вычислить».';if(!disposed)button.disabled=false;}
    async function compute() {
      if(disposed||tool.disabled||button.disabled||input.disabled)return;
      const raw=input.value.trim();
      if(!raw){output.textContent='Сначала введи выражение.';return;}
      const current=++serial;pending?.abort();pending=new AbortController();button.disabled=true;output.textContent='Вычисляю…';
      try {
        const result=await fetch('/api/tools/calculate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({expression:raw}),signal:pending.signal});
        const value=await result.json();
        if(disposed||tool.disabled||input.disabled||current!==serial)return;
        if(!result.ok)throw new Error(typeof value.error==='string'?value.error:'Не удалось вычислить.');
        if(typeof value.display!=='string'||value.display.length>60||typeof value.exponent!=='number')throw new Error('Не удалось прочитать результат.');
        output.textContent='Дисплей: '+value.display+'. Это '+value.mantissa+' · 10^('+value.exponent+'). Перенеси показания в ответ и выполни окончательное округление.';
      } catch(error) {
        if(!disposed&&!tool.disabled&&!input.disabled&&current===serial&&error.name!=='AbortError')output.textContent=error.message||'Вычислитель временно недоступен. Повтори запрос.';
      } finally {if(!disposed&&!tool.disabled&&!input.disabled&&current===serial)button.disabled=false;}
    }
    input.addEventListener('input',changed);button.addEventListener('click',compute);
    return ()=>{disposed=true;serial++;pending?.abort();input.removeEventListener('input',changed);button.removeEventListener('click',compute);disposeForm();};
  }
  window.ReplayCalculatorExercise={mount};
})();
