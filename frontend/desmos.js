(() => {
  'use strict';

  const UNAVAILABLE = 'Desmos сейчас недоступен. Исследование можно продолжить по формулам и таблице ниже или открыть калькулятор в новой вкладке.';
  const LIMIT = 128 * 1024;
  const DEFAULT = {
    id:'lines', title:'Прямые и линейные функции',
    instructions:'Введи y=2x+1. Замени 2 на −2 и сравни направление прямых. Затем измени свободный член: что произойдёт с пересечением оси y?',
    expressions:[{id:'line',latex:'y=2x+1'}], bounds:{left:-6,right:6,bottom:-6,top:6}, degreeMode:false,
    alternative:{summary:'При увеличении x на 1 значение y увеличивается на 2; при x=0 получаем y=1.',columns:['x','y'],rows:[[-1,-1],[0,1],[1,3]]},
  };

  function stateText(state) {
    if (!state || typeof state !== 'object' || Array.isArray(state)) return null;
    try {
      const text=JSON.stringify(state);
      return new TextEncoder().encode(text).length <= LIMIT ? text : null;
    } catch { return null; }
  }

  function mount(element, spec=DEFAULT, onActive=()=>{}) {
    if (!element) return () => {};
    let disposed = false;
    let busy = false;
    let controller = null;
    let frame = null;
    let frameTimer = null;
    let config = null;
    let initialized = false;
    let mounted = false;
    let advanced = false;
    let revision = 0;
    const lesson=spec || DEFAULT;
    const signature=JSON.stringify([lesson.expressions,lesson.bounds,lesson.degreeMode]);
    const storageKey='replay-desmos-v1:'+lesson.id;
    let latestDraft=null;
    try {
      const raw=localStorage.getItem(storageKey);
      if(raw && raw.length <= LIMIT*2) {
        const record=JSON.parse(raw);
        if(record.version===1 && record.signature===signature && stateText(record.state)) latestDraft=record.state;
      }
    } catch { /* Browsing remains available without persistent storage. */ }
    const section = document.createElement('section');
    section.className = 'mathlab desmos-lab';
    const heading = document.createElement('h2');
    heading.textContent = 'Исследовать: '+lesson.title;
    const instructions = document.createElement('p');
    instructions.textContent = lesson.instructions;
    const actions = document.createElement('div');
    actions.className = 'desmos-actions';
    const open = document.createElement('button');
    open.type = 'button';
    open.className = 'btn secondary compact';
    open.textContent = 'Открыть Desmos';
    const reset = document.createElement('button');
    reset.type = 'button';
    reset.className = 'btn plain compact';
    reset.textContent = 'Сбросить график';
    reset.hidden = true;
    const wide = document.createElement('button');
    wide.type='button'; wide.className='btn secondary compact'; wide.textContent='Вид −50…50'; wide.hidden=true;
    const homeView = document.createElement('button');
    homeView.type='button'; homeView.className='btn plain compact'; homeView.textContent='Исходный вид'; homeView.hidden=true;
    const panButtons=['left','right','up','down'].map((mode,index)=>{
      const button=document.createElement('button');button.type='button';button.className='btn plain compact';button.textContent=['←','→','↑','↓'][index];
      button.setAttribute('aria-label',['Сдвинуть Desmos влево','Сдвинуть Desmos вправо','Сдвинуть Desmos вверх','Сдвинуть Desmos вниз'][index]);
      button.hidden=true;const handler=()=>changeView(mode);button.addEventListener('click',handler);return {button,handler};
    });
    const close = document.createElement('button');
    close.type='button'; close.className='btn plain compact'; close.textContent='Закрыть Desmos'; close.hidden=true;
    const external = document.createElement('a');
    external.className = 'text-link';
    external.href = 'https://www.desmos.com/calculator?lang=ru';
    external.target = '_blank';
    external.rel = 'noopener noreferrer';
    external.textContent = 'Калькулятор в новой вкладке';
    actions.append(open, wide, ...panButtons.map(item=>item.button),homeView, reset, close, external);
    const status = document.createElement('p');
    status.className = 'muted compact-copy';
    status.setAttribute('role', 'status');
    status.textContent = 'Калькулятор загружается только после нажатия кнопки. Для него нужен интернет.';
    const canvas = document.createElement('div');
    canvas.className = 'desmos-calculator';
    canvas.setAttribute('aria-label', 'Графический калькулятор Desmos');
    canvas.hidden = true;
    const draftStatus=document.createElement('p');
    draftStatus.className='muted compact-copy';
    draftStatus.textContent=latestDraft?'Сохранён черновик этого урока.':'Черновик исследования сохраняется в этом браузере отдельно для каждого урока.';
    const alternative=document.createElement('details');
    alternative.className='mathlab__alternative';
    const summary=document.createElement('summary'); summary.textContent='Формулы, значения и описание без графика';
    const description=document.createElement('p'); description.textContent=lesson.alternative.summary;
    const expressions=document.createElement('ul');
    for(const expression of lesson.expressions) {
      const item=document.createElement('li'); const code=document.createElement('code'); code.textContent=expression.latex;
      item.append(code); expressions.append(item);
    }
    const table=document.createElement('table');
    const thead=document.createElement('thead'); const header=document.createElement('tr');
    for(const column of lesson.alternative.columns) {
      const cell=document.createElement('th'); cell.setAttribute('scope','col'); cell.textContent=String(column); header.append(cell);
    }
    thead.append(header); const tbody=document.createElement('tbody');
    for(const row of lesson.alternative.rows) {
      const tr=document.createElement('tr');
      for(const value of row) { const cell=document.createElement('td'); cell.textContent=String(value); tr.append(cell); }
      tbody.append(tr);
    }
    table.append(thead,tbody); alternative.append(summary,description,expressions,table);
    section.append(heading, instructions, actions, status, draftStatus, canvas, alternative);
    element.replaceChildren(section);

    function destroy() {
      clearTimeout(frameTimer);
      frameTimer = null;
      frame?.remove();
      frame = null;
      config = null;
      initialized = false;
      mounted = false;
      advanced = false;
      wide.hidden = true;
      homeView.hidden = true;
      panButtons.forEach(item=>{item.button.hidden=true;});
      close.hidden = true;
      onActive(false);
      canvas.replaceChildren();
    }

    function failed() {
      destroy();
      busy = false;
      canvas.hidden = true;
      reset.hidden = true;
      open.hidden = false;
      open.disabled = false;
      status.textContent = UNAVAILABLE;
    }

    function receive(event) {
      // The sandbox has an opaque origin. Checking its exact WindowProxy is essential.
      if (disposed || !frame || event.source !== frame.contentWindow || event.origin !== 'null') return;
      const data = event.data;
      if (!data || typeof data !== 'object') return;
      if (data.type === 'replay-desmos-ready' && !initialized) {
        initialized = true;
        frame.contentWindow.postMessage({type:'replay-desmos-init', ...config, spec:lesson, draft:latestDraft, revision}, '*');
      } else if (data.type === 'replay-desmos-mounted' && initialized && (data.revision??0)===revision) {
        clearTimeout(frameTimer);
        frameTimer = null;
        mounted = true;
        advanced = data.advanced===true;
        wide.hidden = !advanced;
        homeView.hidden = !advanced;
        panButtons.forEach(item=>{item.button.hidden=!advanced;});
        busy = false;
        open.disabled = false;
        open.hidden = true;
        reset.hidden = false;
        close.hidden = false;
        onActive(true);
        status.textContent = advanced ? 'Desmos открыт. Двигай поле графика, меняй масштаб кнопками +/− или открой вид −50…50. Выражения при смене вида сохраняются. Это исследование не оценивается.' : 'Desmos открыт. Введи формулы из описания ниже. Поле можно двигать и масштабировать кнопками +/−. Это исследование не оценивается.';
        if(data.restored) draftStatus.textContent='Черновик этого урока восстановлен.';
        else if(!advanced) draftStatus.textContent='Сохранение графика в этом режиме недоступно. Формулы и таблица остаются под рукой.';
      } else if (data.type === 'replay-desmos-draft-unavailable' && initialized && advanced && (data.revision??0)===revision) {
        draftStatus.textContent='Этот график не удалось сохранить. Сократи число выражений или продолжи работу до закрытия урока.';
      } else if (data.type === 'replay-desmos-draft' && initialized && advanced && (data.revision??0)===revision) {
        const text=stateText(data.state);
        if(!text || (config?.apiKey && text.includes(config.apiKey))) return;
        latestDraft=JSON.parse(text);
        try {
          localStorage.setItem(storageKey,JSON.stringify({version:1,signature,state:latestDraft}));
          if(draftStatus.textContent!=='Черновик этого урока сохранён в браузере.') draftStatus.textContent='Черновик этого урока сохранён в браузере.';
        } catch { draftStatus.textContent='Не удалось сохранить черновик в браузере. Он доступен до закрытия этого урока.'; }
      } else if (data.type === 'replay-desmos-error' && initialized && (data.revision??0)===revision) {
        failed();
      } else if (data.type === 'replay-desmos-view-unavailable' && mounted && data.revision===revision) {
        wide.hidden=true; homeView.hidden=true;
        panButtons.forEach(item=>{item.button.hidden=true;});
        status.textContent='Быстрая смена вида недоступна. Двигай поле и меняй масштаб кнопками самого Desmos; выражения сохранены.';
      } else if(data.type==='replay-desmos-pan-unavailable'&&mounted&&data.revision===revision) {
        panButtons.forEach(item=>{item.button.hidden=true;});
      }
    }

    function createFrame(settings) {
      config = settings;
      frame = document.createElement('iframe');
      frame.title = 'Графический калькулятор Desmos';
      frame.setAttribute('sandbox', 'allow-scripts');
      frame.referrerPolicy = 'no-referrer';
      frame.src = '/desmos-frame.html';
      frame.className = 'desmos-frame';
      frameTimer = setTimeout(() => { if (!disposed) failed(); }, 15000);
      canvas.hidden = false;
      canvas.replaceChildren(frame);
    }

    async function start() {
      if (disposed || busy || mounted) return;
      busy = true;
      open.disabled = true;
      status.textContent = 'Загрузка Desmos…';
      controller = new AbortController();
      const active = controller;
      const timer = setTimeout(() => active.abort(), 8000);
      try {
        const response = await fetch('/api/integrations/desmos', {
          signal: active.signal, cache: 'no-store', credentials: 'same-origin',
        });
        if (!response.ok) throw new Error(UNAVAILABLE);
        const settings = await response.json();
        if (!settings || settings.available !== true || settings.version !== 'v1.12' ||
            typeof settings.apiKey !== 'string' || !/^[A-Za-z0-9_-]{1,256}$/.test(settings.apiKey)) {
          throw new Error(UNAVAILABLE);
        }
        // The timeout bounds the configuration request and its JSON body only.
        clearTimeout(timer);
        if (disposed) return;
        if (active.signal.aborted) throw new Error(UNAVAILABLE);
        createFrame({version:settings.version, apiKey:settings.apiKey});
      } catch {
        if (!disposed) failed();
      } finally {
        clearTimeout(timer);
        if (controller === active) controller = null;
        if (!frame) { busy = false; if (!disposed) open.disabled = false; }
      }
    }

    function resetGraph() {
      if (disposed || !frame || !mounted) return;
      revision++;
      latestDraft=null;
      try { localStorage.removeItem(storageKey); } catch {}
      draftStatus.textContent='Исходный пример восстановлен; прежний черновик сброшен.';
      frame.contentWindow.postMessage({type:'replay-desmos-reset',revision}, '*');
    }

    function closeGraph() {
      if(disposed) return;
      destroy(); busy=false; open.hidden=false; open.disabled=false; reset.hidden=true;
      status.textContent='Desmos закрыт. Можно вернуться к исследованию или продолжить урок.';
      open.focus?.();
    }
    function changeView(mode) {
      if(disposed||!frame||!mounted||!advanced)return;
      frame.contentWindow.postMessage({type:'replay-desmos-view',revision,mode},'*');
    }
    const showWide=()=>changeView('wide');
    const showHome=()=>changeView('lesson');

    window.addEventListener('message', receive);
    open.addEventListener('click', start);
    reset.addEventListener('click', resetGraph);
    close.addEventListener('click', closeGraph);
    wide.addEventListener('click',showWide);
    homeView.addEventListener('click',showHome);
    return () => {
      if (disposed) return;
      disposed = true;
      controller?.abort();
      open.removeEventListener('click', start);
      reset.removeEventListener('click', resetGraph);
      close.removeEventListener('click', closeGraph);
      wide.removeEventListener('click',showWide);
      homeView.removeEventListener('click',showHome);
      panButtons.forEach(item=>item.button.removeEventListener('click',item.handler));
      window.removeEventListener('message', receive);
      destroy();
      section.remove();
    };
  }

  window.ReplayDesmos = Object.freeze({ mount });
})();
