(() => {
  'use strict';
  const format=new Intl.NumberFormat('ru',{maximumFractionDigits:4});
  const fmt=n=>format.format(Math.abs(n)<1e-10?0:n);
  function evaluate(model,p,x) {
    if(model==='power2') return p.a*x*x;
    if(model==='power3') return p.a*x*x*x;
    if(model==='reciprocal') return x===0?undefined:p.k/x;
    if(model==='root') return x<p.h?undefined:p.a*Math.sqrt(x-p.h)+p.k;
    if(model==='quadratic') return p.a*x*x+p.b*x+p.c;
    return undefined;
  }
  function formula(model,p) {
    const signed=n=>n<0?' − '+fmt(-n):' + '+fmt(n);
    if(model==='power2'||model==='power3') return 'y = '+fmt(p.a)+'x'+(model==='power2'?'²':'³');
    if(model==='reciprocal') return 'y = '+fmt(p.k)+'/x; x ≠ 0';
    if(model==='root') return 'y = '+fmt(p.a)+'√(x'+signed(-p.h)+')'+signed(p.k)+'; x ≥ '+fmt(p.h);
    return 'y = '+fmt(p.a)+'x²'+signed(p.b)+'x'+signed(p.c);
  }
  function validParameter(spec,parameter,value) {
    return typeof value==='number'&&Number.isFinite(value)&&value>=parameter.min&&value<=parameter.max&&
      Math.abs((value-parameter.min)/parameter.step-Math.round((value-parameter.min)/parameter.step))<1e-9&&
      !(value===0&&(parameter.key==='a'||spec.model==='reciprocal'&&parameter.key==='k'));
  }
  function initialValues(spec,raw) {
    if(!raw) return Object.fromEntries(spec.parameters.map(p=>[p.key,p.initial]));
    let parsed;
    try {parsed=JSON.parse(raw);} catch {parsed=null;}
    const object=parsed&&typeof parsed==='object'&&!Array.isArray(parsed)&&Object.keys(parsed).length===spec.parameters.length&&Object.keys(parsed).every(key=>spec.parameters.some(p=>p.key===key));
    return Object.fromEntries(spec.parameters.map(p=>[p.key,object&&typeof parsed[p.key]==='number'&&Number.isFinite(parsed[p.key])?parsed[p.key]:null]));
  }
  function samples(model,p) {
    if(model==='root') return [0,.25,1,4,9].map(offset=>p.h+offset);
    if(model==='quadratic') return [-2,-1,0,1,2].map(offset=>-p.b/(2*p.a)+offset);
    return model==='reciprocal'?[-4,-2,-1,0,1,2,4]:[-2,-1,0,1,2];
  }
  function mount(element,spec,answer) {
    if(!element||!window.MathLab?.createPlot) return;
    const draft=initialValues(spec,answer.value);
    const state=Object.fromEntries(spec.parameters.map(p=>[p.key,validParameter(spec,p,draft[p.key])?draft[p.key]:p.initial]));
    const card=document.createElement('section');card.className='mathlab graph-exercise curve-exercise';
    const heading=document.createElement('div');heading.className='mathlab__head';
    const title=document.createElement('strong');title.textContent='Твой график';
    const expression=document.createElement('output');expression.className='mathlab__tag';heading.append(title,expression);
    const canvas=document.createElement('canvas');canvas.className='mathlab__plot';canvas.setAttribute('role','img');
    const instructions=document.createElement('p');instructions.className='mathlab__result';
    instructions.textContent='Задай все коэффициенты числом или ползунком. Ненулевой множитель обязателен. Таблица показывает точки твоего графика; область не ограничена размером окна. Сброс возвращает начальное построение.';
    const status=document.createElement('p');status.className='field-error graph-input-status';status.setAttribute('role','status');
    const controls=document.createElement('fieldset');controls.className='mathlab__controls graph-parameters';
    const legend=document.createElement('legend');legend.className='sr-only';legend.textContent='Коэффициенты твоего графика';controls.append(legend);
    const details=document.createElement('details');details.className='mathlab__alternative';
    const summary=document.createElement('summary');summary.textContent='Таблица точек твоего графика (приближённые значения)';
    const table=document.createElement('table');table.className='data-table';details.append(summary,table);
    const actions=document.createElement('div');actions.className='graph-actions';
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить построение';actions.append(reset);
    const instructionView=window.ReplayInputHelp?.prepare(instructions,'Измени коэффициенты графика.')||instructions;
    card.append(heading,canvas,status,controls,actions,instructionView,details);element.replaceChildren(card);
    const inputs=new Map(),sliders=new Map(),listeners=[];
    const context=canvas.getContext('2d');let disposed=false,frame=0,plot=null,navigation=null;
    const listen=(node,event,callback)=>{node.addEventListener(event,callback);listeners.push([node,event,callback]);};
    function publish() {
      const values=Object.fromEntries(spec.parameters.map(p=>{
        const raw=inputs.get(p.key).value;const value=raw===''?null:Number(raw);
        return [p.key,Number.isFinite(value)?value:null];
      }));
      answer.value=JSON.stringify(values);
      const invalid=spec.parameters.some(p=>!validParameter(spec,p,values[p.key]));
      status.hidden=!invalid;
      status.textContent=invalid?'Проверь диапазоны и шаг коэффициентов. Множитель a (для гиперболы k) не может быть нулём. Показан последний допустимый график.':'';
      answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function updateTable() {
      const head=document.createElement('thead'),header=document.createElement('tr');
      ['x','Твой y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;header.append(th);});head.append(header);
      const body=document.createElement('tbody');
      samples(spec.model,state).forEach(x=>{
        const row=document.createElement('tr'),label=document.createElement('th'),value=document.createElement('td');label.scope='row';label.textContent=fmt(x);
        const y=evaluate(spec.model,state,x);value.textContent=Number.isFinite(y)?fmt(y):'Не определено';row.append(label,value);body.append(row);
      });table.replaceChildren(head,body);
    }
    function draw() {
      if(disposed||frame) return;
      frame=requestAnimationFrame(()=>{
        frame=0;if(disposed) return;
        expression.textContent=formula(spec.model,state);updateTable();
        canvas.setAttribute('aria-label',expression.textContent+'. Координаты приведены в раскрываемой таблице.');
        if(!context||canvas.clientWidth<75) return;
        context.clearRect(0,0,canvas.width,canvas.height);
        plot=window.MathLab.createPlot(canvas,context,navigation?.view());
        let view={...(spec.view||{xmin:-10,xmax:10,ymin:-12,ymax:12})};
        if(spec.model==='quadratic'||spec.model==='root') {
          const h=spec.model==='root'?state.h:-state.b/(2*state.a),k=spec.model==='root'?state.k:evaluate(spec.model,state,h);
          view={xmin:Math.min(view.xmin,h-3),xmax:Math.max(view.xmax,h+5),ymin:Math.min(view.ymin,k-3),ymax:Math.max(view.ymax,k+3)};
        }
        const domain=plot.axes([view.xmin,view.xmax],[view.ymin,view.ymax],false,view);
        const curve=range=>{if(range[0]<range[1]) plot.curve(x=>evaluate(spec.model,state,x),range,{color:'#315d78'});};
        if(spec.model==='reciprocal') {
          // Split the pole explicitly: canvas must never bridge the two branches.
          const epsilon=Math.min(.001,Math.abs(state.k)/(Math.max(Math.abs(view.ymin),Math.abs(view.ymax))+1));
          curve([domain[0],Math.min(domain[1],-epsilon)]);curve([Math.max(domain[0],epsilon),domain[1]]);
        } else if(spec.model==='root') {curve([Math.max(domain[0],state.h),domain[1]]);plot.point(state.h,state.k,'#315d78',5);}
        else curve(domain);
        navigation?.refresh();
      });
    }
    for(const p of spec.parameters) {
      const wrapper=document.createElement('div');wrapper.className='mathlab__control';
      const label=document.createElement('label');label.htmlFor='curve-parameter-'+p.key;label.textContent=p.label;
      const input=document.createElement('input');input.className='field graph-number';input.id=label.htmlFor;input.type='number';input.required=true;
      input.min=String(p.min);input.max=String(p.max);input.step=String(p.step);input.value=draft[p.key]===null?'':String(draft[p.key]);input.dataset.graphParameter=p.key;
      const slider=document.createElement('input');slider.type='range';slider.min=input.min;slider.max=input.max;slider.step=input.step;slider.value=String(state[p.key]);slider.setAttribute('aria-label',p.label+' — ползунок');
      inputs.set(p.key,input);sliders.set(p.key,slider);
      listen(input,'input',()=>{
        if(disposed||controls.disabled) return;
        if(input.value!==''&&validParameter(spec,p,Number(input.value))) {state[p.key]=Number(input.value);slider.value=input.value;draw();}
        publish();
      });
      listen(slider,'input',()=>{
        if(disposed||controls.disabled) return;
        const value=Number(slider.value);input.value=slider.value;
        if(validParameter(spec,p,value)) {state[p.key]=value;draw();}publish();
      });wrapper.append(label,input,slider);controls.append(wrapper);
    }
    listen(reset,'click',()=>{
      if(disposed||controls.disabled) return;
      spec.parameters.forEach(p=>{state[p.key]=p.initial;inputs.get(p.key).value=String(p.initial);sliders.get(p.key).value=String(p.initial);});publish();draw();
    });
    navigation=window.MathLab.mountViewport?.(canvas,{getPlot:()=>plot,redraw:draw,container:card,
      canStart:()=>!disposed&&!controls.disabled});
    const observer=typeof ResizeObserver!=='undefined'?new ResizeObserver(draw):null;observer?.observe(canvas);
    publish();draw();
    return ()=>{disposed=true;navigation?.destroy();if(frame) cancelAnimationFrame(frame);observer?.disconnect();listeners.forEach(([node,event,fn])=>node.removeEventListener(event,fn));};
  }
  window.ReplayCurveExercise={mount,evaluate,validParameter,initialValues,samples};
})();
