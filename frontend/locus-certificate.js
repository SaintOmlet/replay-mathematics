(() => {
  'use strict';
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(spec?.kind!=='locus_certificate'||!['bisector','circle','chord_bisect','chord_perpendicular','angle_bisector'].includes(spec?.given?.mode)) {
      container.textContent='Не удалось открыть общий сертификат ГМТ.';return ()=>{};
    }
    const wrapper=document.createElement('section');wrapper.className='locus-certificate';
    const title=document.createElement('h3');title.textContent='Твой общий сертификат двух импликаций';
    const help=document.createElement('p');help.className='mathlab__result';
    help.textContent='Все буквы — формальные произвольные координаты при строгих предпосылках условия. Напиши каждый квадрат, нужную разность D, своё уравнение L и ненулевой множитель w для тождества D=w·L. Вводи многочлены без «=0», степени через ^, умножение через *. Деление на переменные и их неположительные степени запрещены. Обе импликации обязательны; несколько числовых примеров не заменяют доказательство. Система проверяет ограниченный полный сертификат, а не произвольный свободный текст.';
    const proof=document.createElement('div');wrapper.append(title,window.ReplayInputHelp?.prepare(help,'Докажи обе импликации для переменных из условия.')||help,proof);container.replaceChildren(wrapper);
    const dispose=window.ReplayFunctionExercise?.mount(proof,spec,answer)||(()=>{});let disposed=false;
    return ()=>{if(disposed)return;disposed=true;dispose();};
  }
  window.ReplayLocusCertificate=Object.freeze({mount});
})();
