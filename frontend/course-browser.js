(() => {
  'use strict';
  const subjects={algebra:'Алгебра',geometry:'Геометрия'};
  const topicCount=n=>n+' '+(n%100>=11&&n%100<=14?'тем':n%10===1?'тема':n%10>=2&&n%10<=4?'темы':'тем');
  const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const link=(path,label,cls='',current=false)=>'<a class="'+cls+'" href="#topics'+(path?'/'+path:'')+'"'+(current?' aria-current="page"':'')+'>'+label+'</a>';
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
    const breadcrumbs=grade?'<nav class="course-breadcrumbs" aria-label="Путь по учебнику">'+link('','Все классы')+(chosen?' <span aria-hidden="true">/</span> '+link(base,grade+' класс · '+subjects[subject]):'')+'</nav>':'';
    const grades='<nav class="course-grades" aria-label="Класс">'+[7,8,9].map(n=>link(String(n),n+' класс','course-grade'+(n===grade?' is-current':''),n===grade)).join('')+'</nav>';
    const tabs=grade?'<nav class="course-subjects" aria-label="Предмет">'+Object.entries(subjects).map(([key,label])=>link(grade+'/'+key,esc(label),'course-subject'+(subject===key?' is-current':''),subject===key)).join('')+'</nav>':'';
    host.innerHTML='<div class="course-browser">'+breadcrumbs+'<header class="page-heading"><h1 tabindex="-1">'+esc(chosen?chosen.title:grade?grade+' класс':'Математика')+'</h1></header>'+grades+tabs+
      '<label class="course-search"><span class="sr-only">Поиск тем'+(grade?' в '+grade+' классе':'')+'</span><input type="search" class="field" data-course-search placeholder="Найти тему" autocomplete="off"></label><div data-course-content></div><p class="sr-only" role="status" data-course-status></p></div>';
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
        const s=stats.get(t.id),detail=s?.mastered?'Освоено':s?.lessonCompleted?'Урок пройден':s?.answered?'Ответов: '+s.answered:'';
        const caption=[!chosen?t.grade+' класс · '+subjects[t.subject]:'',detail].filter(Boolean).join(' · ');
        return '<li><div><a class="course-topic-title" href="#lesson/'+encodeURIComponent(t.id)+'">'+esc(t.title)+'</a>'+(caption?'<small>'+esc(caption)+'</small>':'')+'</div><button type="button" class="btn secondary compact" data-course-practice="'+esc(t.id)+'" aria-label="Решать: '+esc(t.title)+'">Решать</button></li>';
      }).join('')+'</ul>';
    }
    function refresh() {
      const query=input.value.trim().toLocaleLowerCase('ru');
      if(query) {
        const found=school.filter(t=>(!grade||t.grade===grade)&&[t.title,t.description,t.unitTitle,subjects[t.subject]].join(' ').toLocaleLowerCase('ru').includes(query));
        content.innerHTML='<h2 class="course-list-title">Найдено тем: '+found.length+'</h2>'+rows(found.slice(0,limit))+(found.length>limit?'<button class="btn secondary" type="button" data-course-more>Показать ещё</button>':'')+(!found.length?'<p class="empty">Попробуй другое название темы.</p>':'');
        status.textContent='Найдено тем: '+found.length;return;
      }
      if(!grade){content.innerHTML='';status.textContent='Доступны 7, 8 и 9 классы';return;}
      if(chosen) {
        const core=chosen.topics.filter(t=>t.level!=='workshop'),advanced=chosen.topics.filter(t=>t.level==='workshop');
        content.innerHTML='<div class="course-unit-actions"><button class="btn secondary" type="button" data-course-test="'+esc(chosen.id)+'">Тест по разделу</button></div>'+rows(core)+(advanced.length?'<details class="course-workshop"><summary>Дополнительно · '+advanced.length+'</summary>'+rows(advanced)+'</details>':'');
        status.textContent='Раздел: '+chosen.title+', тем: '+chosen.topics.length;return;
      }
      const selected=groups.filter(u=>u.grade===grade&&u.subject===subject);
      content.innerHTML='<ol class="course-unit-list">'+selected.map((u,i)=>'<li class="course-unit-row">'+link(base+'/'+u.id,'<span class="course-unit-number" aria-hidden="true">'+(i+1)+'</span><span class="course-unit-name">'+esc(u.title)+'</span><span class="course-unit-count">'+topicCount(u.topics.length)+'</span><span class="course-unit-arrow" aria-hidden="true">›</span>','course-unit-link')+'<button type="button" class="btn secondary compact" data-course-test="'+esc(u.id)+'" aria-label="Тест по разделу: '+esc(u.title)+'">Тест</button></li>').join('')+'</ol>';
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
