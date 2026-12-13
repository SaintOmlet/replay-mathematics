(() => {
  'use strict';
  const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const n=value=>new Intl.NumberFormat('ru-RU').format(Number(value)||0);
  const topicLink=(id,title)=>'<a href="#lesson/'+encodeURIComponent(id)+'">'+esc(title)+'</a>';
  function nextStep(topic) {
    if(topic.mastered)return 'Тема закреплена';
    if(!topic.lessonCompleted)return 'Начни с урока';
    const remaining=Math.max(0,6-(topic.independentAttempted||0));
    if(remaining)return 'Ещё '+remaining+' '+(remaining===1?'новая задача':remaining<5?'новые задачи':'новых задач');
    return 'Продолжай практику';
  }
  function render(p={},topics=[],view='summary') {
    const catalog=new Map(topics.map(t=>[t.id,t]));
    const active=(p.topics||[]).filter(t=>t.answered||t.lessonCompleted);
    const title=view==='history'?'История занятий':view==='details'?'Результаты по классам':view==='topics'?'Твои темы':'Прогресс';
    const back=view==='summary'?'':'<a class="text-link" href="#progress">К прогрессу</a>';
    const head='<header class="page-heading progress-heading">'+back+'<h1 tabindex="-1">'+title+'</h1>'+(view==='summary'?'<a class="text-link" href="#progress/details">Подробнее</a>':'')+'</header>';
    if(view==='history') {
      const history=p.recent||[];
      return head+(history.length?'<ul class="progress-topic-list">'+history.map(row=>{
        const names=(row.topics||[]).map(id=>catalog.get(id)?.title||id).join(', ');
        const date=new Date(typeof row.finishedAt==='number'&&row.finishedAt<1e12?row.finishedAt*1000:row.finishedAt);
        const label=Number.isNaN(date.valueOf())?'':new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short'}).format(date);
        return '<li><div><a href="#session/'+encodeURIComponent(row.id)+'">'+esc(names||'Занятие')+'</a><small>'+esc(label)+'</small></div><span>'+n(row.correct)+' из '+n(row.total)+' верно</span></li>';
      }).join('')+'</ul>':'<p class="empty">Здесь появятся завершённые занятия.</p>');
    }
    if(view==='details') {
      const rows=[7,8,9].map(grade=>{
        const ids=new Set(topics.filter(t=>t.grade===grade&&!t.satOnly).map(t=>t.id));
        const records=(p.topics||[]).filter(t=>ids.has(t.id));
        const sum=key=>records.reduce((total,t)=>total+(Number(t[key])||0),0);
        return '<tr><th scope="row">'+grade+' класс</th><td>'+n(records.filter(t=>t.lessonCompleted).length)+'</td><td>'+n(sum('correct'))+' из '+n(sum('answered'))+'</td></tr>';
      }).join('');
      return head+'<div class="table-scroll"><table class="data-table"><thead><tr><th scope="col">Класс</th><th scope="col">Пройдено уроков</th><th scope="col">Верных ответов</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+
        '<div class="progress-links"><a class="text-link" href="#progress/topics">Все темы</a><a class="text-link" href="#progress/history">История занятий</a><a class="text-link" href="#guide">Как считается прогресс</a></div>'+
        (p.mistakeCount?'<button class="btn secondary" id="review-start">Новые задачи по ошибкам</button>':'');
    }
    const summary=view==='summary'&&(p.answered||p.lessonsCompleted)?'<dl class="progress-numbers"><div><dt>Верных ответов</dt><dd>'+n(p.correct)+' <small>из '+n(p.answered)+'</small></dd></div><div><dt>Пройдено уроков</dt><dd>'+n(p.lessonsCompleted)+'</dd></div></dl>':'';
    const review=view==='summary'&&p.mistakeCount?'<button id="review-exact" class="btn primary">Разобрать ошибки <span class="button-count">'+n(p.mistakeCount)+'</span></button>':'';
    const shown=view==='topics'?active:active.slice(0,6);
    const rows=shown.length?'<section class="progress-topics">'+(view==='topics'?'':'<h2>Твои темы</h2>')+'<ul class="progress-topic-list">'+shown.map(t=>{
      const title=catalog.get(t.id)?.title||t.id;
      return '<li><div>'+topicLink(t.id,title)+'<small>'+esc(nextStep(t))+'</small></div><span class="progress-score">'+n(t.correct)+' из '+n(t.answered)+' верно</span>'+
        (t.lessonCompleted?'<button type="button" class="btn secondary compact" data-next-practice="'+esc(t.id)+'">Решать</button>':'<a class="btn secondary compact" href="#lesson/'+encodeURIComponent(t.id)+'">Урок</a>')+'</li>';
    }).join('')+'</ul>'+(active.length>shown.length?'<a class="text-link progress-more" href="#progress/topics">Все темы</a>':'')+'</section>':
      '<div class="progress-empty"><p>Пока нет результатов.</p><a class="btn primary" href="#topics">Выбрать тему</a></div>';
    return head+summary+review+rows+(view==='summary'?'<div class="progress-links"><a class="text-link" href="#progress/history">История занятий</a><a class="text-link" href="#guide">Справка</a></div>':'');
  }
  window.ReplayProgress=Object.freeze({render,nextStep});
})();
