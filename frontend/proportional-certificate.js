(() => {
  'use strict';
  const modes=new Set(['equal_rays','equal_crossing','equal_parallel','ratio_inner','ratio_beyond','ratio_opposite','triangle_midline','trapezoid_midline']);
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(spec?.kind!=='proportional_certificate'||!modes.has(spec?.given?.mode)) {
      container.textContent='Не удалось открыть общее доказательство Фалеса и средних линий.';return ()=>{};
    }
    const wrapper=document.createElement('section'),heading=document.createElement('h3'),help=document.createElement('p'),form=document.createElement('div');
    heading.textContent='Твоё общее доказательство через координаты';help.className='mathlab__result';
    help.textContent='Все буквы — произвольные формальные координаты при строгих предпосылках условия. det((x;y),(z;w)) здесь означает скалярное выражение x*w−y*z. Напиши все выражения сам, без равенств; умножение через *, степени через ^. Сначала обоснуй ненулевой множитель и выведи отношения параметров, затем проверь модули длин и знаменатели. Деление на переменные и их неположительные степени запрещены. Теорема подобия не является посылкой; конечные числовые пробы не заменяют общего тождества. Проверяется ограниченный полный сертификат, не произвольный свободный текст.';
    wrapper.append(heading,window.ReplayInputHelp?.prepare(help,'Запиши общий вывод. det((x;y),(z;w)) = x*w−y*z.')||help,form);container.replaceChildren(wrapper);
    const dispose=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});let disposed=false;
    return ()=>{if(disposed)return;disposed=true;dispose();};
  }
  window.ReplayProportionalCertificate=Object.freeze({mount});
})();
