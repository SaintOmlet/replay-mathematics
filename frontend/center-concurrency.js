(() => {
  'use strict';
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(spec?.kind!=='center_concurrency'||!['medians','perpendicular_bisectors','altitudes','angle_bisectors','bisector_ratio'].includes(spec?.given?.mode)) {
      container.textContent='Не удалось открыть общий сертификат специальных линий.';return ()=>{};
    }
    const section=document.createElement('section'),title=document.createElement('h3'),help=document.createElement('p'),form=document.createElement('div');
    title.textContent='Твой общий сертификат специальных линий';help.className='mathlab__result';
    help.textContent='Буквы a,b,c,u,v — формальные переменные, не координаты одной картинки. Введи собственные многочлены и числовые дроби без знака равенства; общий переменный знаменатель записывается отдельно, делить на переменное выражение нельзя. Сертификат должен подтвердить все три линии или полное отношение биссектрисы и строгие предпосылки. Одних нулевых тождеств или числовых проб недостаточно. Проверяется этот ограниченный общий вывод, а не произвольный текст.';
    section.append(title,window.ReplayInputHelp?.prepare(help,'Докажи утверждение для формальных переменных условия.')||help,form);container.replaceChildren(section);
    const cleanup=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});let disposed=false;
    return ()=>{if(disposed)return;disposed=true;cleanup();};
  }
  window.ReplayCenterConcurrency=Object.freeze({mount});
})();
