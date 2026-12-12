(() => {
  'use strict';
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const wrapper=document.createElement('section');wrapper.className='right-triangle-exercise';
    const note=document.createElement('p');note.className='mathlab__result';
    note.textContent=spec.mode==='approx'?'Численный режим: стороны до0.001, функции до0.0001, углы до0.01°. Заполняй весь набор; ничего не вычисляется и не подставляется за тебя.':'Точный режим: стороны и функции сохраняй с корнями, например sqrt(5)/5. Только углы округляй до0.01°. Если условия невозможны, выбери«нет» и запиши∅во всех числовых полях.';
    const form=document.createElement('div');wrapper.append(window.ReplayInputHelp?.prepare(note,spec.mode==='approx'?'Стороны до 0.001, функции до 0.0001, углы до 0.01°.':'Стороны и функции — точно, углы до 0.01°. Невозможное значение — ∅.')||note,form);container.replaceChildren(wrapper);return window.ReplayGeometryQuestion?.mount(form,spec,answer)||(()=>{});
  }
  window.ReplayRightTriangle={mount};
})();
