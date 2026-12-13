(() => {
  'use strict';
  const keys=['a','b','c','A','B','C','S','R','r'];
  const modes={SSS:['a','b','c'],SAS:['b','c','A'],ASA:['a','A','B'],SSA:['a','b','A']};
  let sequence=0;
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const given=spec?.given,sourceKeys=modes[given?.mode];
    if(spec?.kind!=='triangle_solver'||!sourceKeys||Object.keys(given).length!==sourceKeys.length+1||sourceKeys.some(key=>typeof given[key]!=='string'||!given[key]||given[key].length>80)) {
      container.textContent='Не удалось открыть исходные данные треугольника.';return ()=>{};
    }
    const id='triangle-solver-'+(++sequence),fieldset=document.createElement('fieldset');fieldset.className='function-exercise';
    const legend=document.createElement('legend');legend.textContent='Все решения треугольника';fieldset.append(legend);
    const givenText=document.createElement('p');givenText.className='mathlab__result';
    givenText.textContent='Исходные данные: '+sourceKeys.map(key=>key+' = '+given[key]+(key===key.toUpperCase()?'°':' м')).join(', ')+'. a=BC напротив A, b=CA напротив B, c=AB напротив C.';
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent='Самостоятельно выбери теорему и число невырожденных решений. В каждой ветви заполни ВСЕ девять элементов, включая известные. При двух решениях меньший угол B идёт первым. Длины, радиусы и площадь — до 0.001, углы — до 0.01°. Промежуточные результаты не округляй. При нуле решений ветвей нет; форма их не вычисляет.';
    fieldset.append(givenText,window.ReplayInputHelp?.prepare(help,'Числа до 0.001, углы до 0.01°. При двух решениях первым идёт меньшее B.')||help);container.replaceChildren(fieldset);
    let disposed=false,saved=null;const handlers=[];
    if(typeof answer.value==='string'&&answer.value.length<=4096) {
      try {
        const value=JSON.parse(answer.value);
        if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).sort().join(',')==='count,method,solutions'&&['','0','1','2'].includes(value.count)&&['','sine','cosine'].includes(value.method)&&Array.isArray(value.solutions)&&value.solutions.length<=2&&value.solutions.length===(Number(value.count)||0)&&value.solutions.every(row=>row&&typeof row==='object'&&!Array.isArray(row)&&Object.keys(row).length===keys.length&&keys.every(key=>typeof row[key]==='string'&&row[key].length<=160)))saved=value;
      } catch { /* A malformed draft does not prefill any control. */ }
    }
    function listen(element,type,handler){element.addEventListener(type,handler);handlers.push([element,type,handler]);}
    function control(key,label,options) {
      const wrapper=document.createElement('label');wrapper.className='form-grid__field';
      const title=document.createElement('span');title.textContent=label;
      const input=document.createElement(options?'select':'input');input.className='field';input.required=true;input.id=id+'-'+key;
      input.setAttribute('data-triangle-field',key);input.setAttribute('aria-label',label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(options) {
        const blank=document.createElement('option');blank.value='';blank.textContent='Выбери ответ';input.append(blank);
        options.forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});
      } else {input.type='text';input.inputMode='text';input.autocomplete='off';input.maxLength=160;input.placeholder='Твоё округлённое число';}
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);
      wrapper.append(title,input);return {wrapper,input};
    }
    const count=control('count','Число невырожденных решений',[['0','0 — ни одного'],['1','1'],['2','2']]);
    const method=control('method','Основная теорема по исходным данным',[['sine','Теорема синусов'],['cosine','Теорема косинусов']]);
    count.input.value=saved?.count||'';method.input.value=saved?.method||'';fieldset.append(count.wrapper,method.wrapper);
    const panels=[],inputs=[];
    for(let index=0;index<2;index++) {
      const panel=document.createElement('fieldset');panel.className='function-exercise';
      const title=document.createElement('legend');title.textContent='Ветвь '+(index+1)+(index===0?' — меньший B при двух решениях':' — больший B');panel.append(title);
      const row={};keys.forEach(key=>{
        const label=(['A','B','C'].includes(key)?'Угол '+key+' в градусах до 0.01°':key==='S'?'Площадь S в м² до 0.001':(key==='R'?'Описанный радиус R':key==='r'?'Вписанный радиус r':'Сторона '+key)+' в м до 0.001');
        const item=control(index+'.'+key,label);item.input.value=saved?.solutions[index]?.[key]||'';row[key]=item.input;panel.append(item.wrapper);
      });
      panels.push(panel);inputs.push(row);fieldset.append(panel);
    }
    const reset=document.createElement('button');reset.type='button';reset.className='button button--ghost';reset.textContent='Очистить все ветви';fieldset.append(reset);
    function update(emit) {
      const number=Number(count.input.value)||0;
      panels.forEach((panel,index)=>{panel.hidden=index>=number;panel.disabled=index>=number;});
      answer.value=JSON.stringify({count:count.input.value,method:method.input.value,solutions:inputs.slice(0,number).map(row=>Object.fromEntries(keys.map(key=>[key,row[key].value])))});
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;count.input.value='';method.input.value='';inputs.forEach(row=>keys.forEach(key=>{row[key].value='';}));update(true);});
    update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([element,type,handler])=>element.removeEventListener(type,handler));};
  }
  window.ReplayTriangleSolver=Object.freeze({mount});
})();
