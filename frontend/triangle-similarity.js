(() => {
  'use strict';
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const wrapper=document.createElement('section');wrapper.className='triangle-similarity';
    const help=document.createElement('p');help.className='mathlab__result';help.textContent='Запиши все доказуемые соответствия и собственный сертификат: признак плюс номера именно его данных предпосылок. Затем введи все стороны и масштаб; точные корни записывай как sqrt(3). Невыводимое неизвестное обозначай ∅. Название признака без подходящих фактов не подтверждает подобие.';wrapper.append(window.ReplayInputHelp?.prepare(help,'Укажи соответствия, признак, стороны и масштаб.')||help);
    const editor=document.createElement('div');wrapper.append(editor);container.replaceChildren(wrapper);
    return window.ReplayGeometryQuestion?.mount(editor,spec,answer)||(()=>{});
  }
  window.ReplayTriangleSimilarity={mount};
})();
