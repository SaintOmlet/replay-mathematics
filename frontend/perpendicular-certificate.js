(() => {
  'use strict';
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(spec?.kind!=='perpendicular_certificate'||!['existence','uniqueness','obliques'].includes(spec.mode)) {
      container.textContent='Не удалось открыть общий сертификат перпендикуляра.';return ()=>{};
    }
    const wrapper=document.createElement('section'),heading=document.createElement('h3'),help=document.createElement('p'),form=document.createElement('div');
    heading.textContent='Общее доказательство в твоих выражениях';help.className='mathlab__result';
    help.textContent='Буквы — произвольные формальные координаты при строгих предпосылках условия. Запиши каждое выражение сам: числовые пробы не заменяют тождеств. Вводи многочлены без знака равенства, умножение через *, степени через ^. Переменные в знаменателях и неположительные степени переменных запрещены. Для существования проекции знаменатель D вводится отдельно, вместе с числителями координат; для единственности нужны оба авторских множителя в полном тождестве.';
    wrapper.append(heading,window.ReplayInputHelp?.prepare(help,'Заполни общий вывод для произвольных координат условия.')||help,form);container.replaceChildren(wrapper);const dispose=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});let disposed=false;
    return ()=>{if(disposed)return;disposed=true;dispose();};
  }
  window.ReplayPerpendicularCertificate=Object.freeze({mount});
})();
