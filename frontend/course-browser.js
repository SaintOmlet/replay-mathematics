(() => {
  'use strict';
  const subjects={algebra:'Алгебра',geometry:'Геометрия'};
  const topicCount=n=>n+' '+(n%100>=11&&n%100<=14?'тем':n%10===1?'тема':n%10>=2&&n%10<=4?'темы':'тем');
  const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const link=(path,label,cls='')=>'<a class="'+cls+'" href="#topics'+(path?'/'+path:'')+'">'+label+'</a>';
  function units(topics) {
    const result=new Map();
    for(const t of topics) {
      if(t.satOnly||!t.unitId||!subjects[t.subject])continue;
      if(!result.has(t.unitId))result.set(t.unitId,{id:t.unitId,title:t.unitTitle,grade:t.grade,subject:t.subject,order:t.unitOrder,topics:[]});
      result.get(t.unitId).topics.push(t);
    }
    return [...result.values()].sort((a,b)=>a.grade-b.grade||a.order-b.order||a.title.localeCompare(b.title,'ru'));
  }
  function mount(host,{topics=[],progress=[],path='',onPractice=()=>{},onUnitTest=()=>{}}={}) {
    const school=topics.filter(t=>!t.satOnly),groups=units(school),stats=new Map(progress.map(t=>[t.id,t]));
    const parts=path.split('/'),grade=[7,8,9].includes(Number(parts[0]))?Number(parts[0]):0;
    const subject=subjects[parts[1]]?parts[1]:'algebra';
    const chosen=groups.find(u=>u.id===parts[2]&&u.grade===grade&&u.subject===subject);
    const base=grade+'/'+subject;
    const breadcrumbs='<nav class="course-breadcrumbs" aria-label="Путь по учебнику">'+link('','Классы')+(grade?' <span aria-hidden="true">/</span> '+link(String(grade),grade+' класс'):'')+(grade?' <span aria-hidden="true">/</span> '+link(base,subjects[subject]):'')+(chosen?' <span aria-hidden="true">/</span> <span>'+esc(chosen.title)+'</span>':'')+'</nav>';
    const grades='<div class="course-grades'+(!grade?' course-grades--large':'')+'" aria-label="Выбор класса">'+[7,8,9].map(n=>link(String(n),'<strong>'+n+'</strong><span>класс</span>'+(!grade?'<small>Алгебра и геометрия · '+topicCount(school.filter(t=>t.grade===n).length)+'</small>':''),'course-grade'+(n===grade?' is-current':''))).join('')+'</div>';
    const tabs=grade?'<div class="course-subjects" aria-label="Предмет">'+Object.entries(subjects).map(([key,label])=>link(grade+'/'+key,esc(label),'course-subject'+(subject===key?' is-current':''))).join('')+'</div>':'';
    host.innerHTML='<div class="course-browser">'+breadcrumbs+'<header class="page-heading"><h1 tabindex="-1">'+esc(chosen?chosen.title:grade?grade+' класс':'Выбери свой класс')+'</h1><p>'+(chosen?'Уроки и практика по одному разделу.':grade?'Выбери предмет и раздел. В каждом разделе есть подготовка к БЖБ.':'Открой класс, затем нужный раздел — все темы собраны по порядку.')+'</p></header>'+grades+tabs+
      '<label class="course-search">Поиск '+(grade?'в '+grade+' классе':'по всем классам')+'<input type="search" class="field" data-course-search placeholder="Например, уравнения или окружность" autocomplete="off"></label><div data-course-content></div><p class="sr-only" role="status" data-course-status></p></div>';
    const content=host.querySelector('[data-course-content]'),input=host.querySelector('[data-course-search]'),status=host.querySelector('[data-course-status]');
    let disposed=false,limit=24;
    const searchKey='replay-course-search-v1:'+path;
    try {
      const saved=JSON.parse(sessionStorage.getItem(searchKey)||'null');
      if(saved&&typeof saved.query==='string'&&saved.query.length<=300){input.value=saved.query;limit=Number.isInteger(saved.limit)?Math.max(24,Math.min(240,saved.limit)):24;}
    }catch(_){}
    function saveSearch(){try{sessionStorage.setItem(searchKey,JSON.stringify({query:input.value.slice(0,300),limit}));}catch(_){}}
    function rows(items) {
      return '<ul class="course-topics">'+items.map(t=>{
        const s=stats.get(t.id),detail=s?.mastered?'Освоено':s?.lessonCompleted?'Урок пройден':s?.answered?'Решено: '+s.answered:'Начни с урока';
        return '<li><div><a class="course-topic-title" href="#lesson/'+encodeURIComponent(t.id)+'">'+esc(t.title)+'</a><small>'+(!chosen?esc(t.grade+' класс · '+subjects[t.subject])+' · ':'')+esc(detail)+'</small></div><button type="button" class="btn secondary compact" data-course-practice="'+esc(t.id)+'" aria-label="Решать: '+esc(t.title)+'">Решать</button></li>';
      }).join('')+'</ul>';
    }
    function refresh() {
      const query=input.value.trim().toLocaleLowerCase('ru');
      if(query) {
        const found=school.filter(t=>(!grade||t.grade===grade)&&[t.title,t.description,t.unitTitle,subjects[t.subject]].join(' ').toLocaleLowerCase('ru').includes(query));
        content.innerHTML='<h2 class="course-list-title">Найдено тем: '+found.length+'</h2>'+rows(found.slice(0,limit))+(found.length>limit?'<button class="btn secondary" type="button" data-course-more>Показать ещё</button>':'')+(!found.length?'<p class="empty">Попробуй другое название темы.</p>':'');
        status.textContent='Найдено тем: '+found.length;return;
      }
      if(!grade){content.innerHTML='<div class="course-start-note"><h2>Как заниматься</h2><p>Класс → предмет → раздел → короткий урок или задачи.</p><p>БЖБ — тренировка по темам выбранного раздела.</p></div>';status.textContent='Доступны 7, 8 и 9 классы';return;}
      if(chosen) {
        const core=chosen.topics.filter(t=>t.level!=='workshop'),advanced=chosen.topics.filter(t=>t.level==='workshop');
        content.innerHTML='<section class="course-unit-intro"><div><h2>Подготовка к БЖБ</h2><p>Смешанная практика по темам этого раздела.</p></div><button class="btn primary" type="button" data-course-test="'+esc(chosen.id)+'">Тренировка БЖБ</button></section>'+rows(core)+(advanced.length?'<details class="course-workshop"><summary>Доказательства и расширенная практика · '+advanced.length+'</summary><p>Задания с собственными построениями и подробными обоснованиями.</p>'+rows(advanced)+'</details>':'');
        status.textContent='Раздел: '+chosen.title+', тем: '+chosen.topics.length;return;
      }
      const selected=groups.filter(u=>u.grade===grade&&u.subject===subject);
      content.innerHTML='<div class="course-unit-grid">'+selected.map((u,i)=>'<section class="course-unit-card"><span class="course-unit-number">Раздел '+(i+1)+'</span><h2>'+link(base+'/'+u.id,esc(u.title))+'</h2><p>'+u.topics.filter(t=>t.level!=='workshop').length+' основных тем'+(u.topics.some(t=>t.level==='workshop')?' · есть расширенная практика':'')+'</p><div class="actions">'+link(base+'/'+u.id,'Открыть раздел','btn secondary')+'<button type="button" class="btn plain compact" data-course-test="'+esc(u.id)+'">БЖБ</button></div></section>').join('')+'</div>';
      status.textContent=grade+' класс, '+subjects[subject]+', разделов: '+selected.length;
    }
    const search=()=>{limit=24;saveSearch();refresh();};
    const click=event=>{
      const practice=event.target.closest('[data-course-practice]'),test=event.target.closest('[data-course-test]');
      if(practice)onPractice(practice.getAttribute('data-course-practice'),practice);
      if(test)onUnitTest(test.getAttribute('data-course-test'),test);
      if(event.target.closest('[data-course-more]')){limit+=24;saveSearch();refresh();}
    };
    input.addEventListener('input',search);host.addEventListener('click',click);refresh();
    return ()=>{if(disposed)return;disposed=true;input.removeEventListener('input',search);host.removeEventListener('click',click);};
  }
  window.ReplayCourseBrowser=Object.freeze({mount,units});
})();
