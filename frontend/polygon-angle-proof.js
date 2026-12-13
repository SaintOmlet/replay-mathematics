(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';let serial=0;
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const points=Array.isArray(spec?.source)?spec.source.map(p=>Array.isArray(p)?p.map(Number):[]):[];
    if(spec?.kind!=='polygon_angle_proof'||points.length<3||points.length>16||points.some(p=>p.length!==2||p.some(v=>!Number.isFinite(v)||Math.abs(v)>10000))||!Array.isArray(spec.fields)||spec.fields.length>12) {
      container.textContent='Не удалось открыть контур и общий вывод углов.';return ()=>{};
    }
    const node=(tag,text)=>{const value=document.createElement(tag);if(text!==undefined)value.textContent=text;return value;};
    const id='polygon-angle-'+(++serial),fieldset=node('fieldset'),legend=node('legend','Твоё разбиение и общий вывод');fieldset.className='function-exercise';fieldset.append(legend);
    const help=node('p','Вводи тройки номеров исходных вершин: 1,2,3; 1,3,4. Допускается любое правильное разбиение внутри контура без дыр и внутренних наложений. Укажи знак внешнего поворота у КАЖДОЙ вершины по порядку: + против часовой стрелки, − по часовой. Цвета показывают только твой ввод и не оценивают правильность.');help.className='mathlab__result';fieldset.append(window.ReplayInputHelp?.prepare(help,'Разбей контур на треугольники и отметь поворот у каждой вершины.')||help);
    const coordinates=node('p',points.map((p,k)=>(k+1)+'('+p.join(';')+')').join(', '));fieldset.append(coordinates);
    let state={triangles:'',turns:'',proof:{}},disposed=false;
    try{const saved=JSON.parse(answer.value);if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&typeof saved.triangles==='string'&&saved.triangles.length<=1000&&typeof saved.turns==='string'&&saved.turns.length<=100&&saved.proof&&typeof saved.proof==='object'&&!Array.isArray(saved.proof))state=saved;}catch{}
    const handlers=[];function listen(el,type,fn){el.addEventListener(type,fn);handlers.push([el,type,fn]);}
    function input(label,key,multiline,max){const row=node('label'),caption=node('span',label),control=node(multiline?'textarea':'input');control.id=id+'-'+key;control.className='field';control.required=true;control.maxLength=max;control.setAttribute('aria-label',label);control.setAttribute('data-polygon-angle',key);control.setAttribute('data-graph-parameter',key);if(!multiline)control.type='text';else control.rows=4;control.value=state[key];row.append(caption,control);fieldset.append(row);return control;}
    const triangles=input('Твои треугольники: номера вершин через запятую, части через ;','triangles',true,1000),turns=input('Знаки внешних поворотов по порядку вершин через ;','turns',false,100);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 600 360');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');fieldset.append(svg);
    const proofTitle=node('h3','Твой общий подсчёт для любого n≥3'),proofHelp=node('p','n — число граничных вершин, t — число частей, d — число внутренних диагоналей, s — сумма внутренних углов в градусах. Записывай свои общие многочлены без =0 и множители двух исключений; внешний итог учитывает обход данного контура.');proofHelp.className='mathlab__result';fieldset.append(proofTitle,proofHelp);
    const proofHost=node('div'),proxy=node('input');proxy.type='hidden';proxy.value=JSON.stringify(state.proof);fieldset.append(proofHost,proxy);
    const status=node('p');status.className='field-error';status.setAttribute('role','status');fieldset.append(status);
    const reset=node('button','Очистить разбиение и общий вывод');reset.type='button';reset.className='btn plain compact';fieldset.append(reset);container.replaceChildren(fieldset);
    let proofDispose=null;
    function proofMount(){proofDispose?.();proxy.value=JSON.stringify(state.proof);proofDispose=window.ReplayFunctionExercise?.mount(proofHost,spec,proxy)||(()=>{});}
    function draw(){
      svg.replaceChildren();const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2,scale=Math.min(500/Math.max(3,Math.max(...xs)-Math.min(...xs)),280/Math.max(3,Math.max(...ys)-Math.min(...ys)));
      const screen=p=>[300+(p[0]-cx)*scale,180-(p[1]-cy)*scale],poly=values=>values.map(p=>screen(p).join(',')).join(' ');
      function shape(tag,attrs,text){const el=document.createElementNS(NS,tag);for(const [key,value] of Object.entries(attrs))el.setAttribute(key,String(value));if(text!==undefined)el.textContent=text;svg.append(el);}
      const rows=triangles.value.replace(/\n/g,';').split(';').slice(0,32),colors=['#259b73','#e6a33d','#5b74c5','#bd638f'];
      rows.forEach((row,index)=>{const ids=row.trim().replace(/,/g,' ').split(/\s+/);if(ids.length!==3||ids.some(v=>!/^\d{1,2}$/.test(v)))return;const values=ids.map(Number);if(new Set(values).size!==3||values.some(v=>v<1||v>points.length))return;shape('polygon',{points:poly(values.map(v=>points[v-1])),fill:colors[index%colors.length],'fill-opacity':.2,stroke:colors[index%colors.length],'stroke-width':1.5,'data-polygon-angle-triangle':index});});
      shape('polygon',{points:poly(points),fill:'none',stroke:'#315d78','stroke-width':3});points.forEach((p,k)=>{const [x,y]=screen(p);shape('circle',{cx:x,cy:y,r:4,fill:'#315d78'});shape('text',{x:x+7,y:y-7,'font-size':13},k+1);});
      svg.setAttribute('aria-label','Исходный контур с '+points.length+' вершинами. Твои треугольники: '+triangles.value+'. Правильность рисунка не оценена.');
    }
    function update(emit){if(disposed||fieldset.disabled)return;state.triangles=triangles.value;state.turns=turns.value;try{state.proof=JSON.parse(proxy.value);}catch{state.proof={};}answer.value=JSON.stringify(state);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи общий ответ до8192 знаков.';draw();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(triangles,'input',()=>update(true));listen(turns,'input',()=>update(true));listen(proxy,'input',event=>{event.stopPropagation();update(true);});
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;state={triangles:'',turns:'',proof:{}};triangles.value='';turns.value='';proofMount();update(true);});proofMount();update(false);
    return ()=>{if(disposed)return;disposed=true;proofDispose?.();handlers.forEach(([el,type,fn])=>el.removeEventListener(type,fn));};
  }
  window.ReplayPolygonAngleProof=Object.freeze({mount});
})();
