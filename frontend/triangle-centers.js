(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const numeric=window.ReplayTriangleConstruction?.previewNumber;
    const source=Object.fromEntries(Object.entries(spec?.source||{}).map(([name,p])=>[name,Array.isArray(p)&&p.length===2&&numeric?p.map(numeric):[]]));
    if(spec?.kind!=='triangle_centers'||!['A','B','C'].every(name=>source[name]?.length===2&&source[name].every(Number.isFinite))) {
      container.textContent='Не удалось открыть исходный треугольник.';return ()=>{};
    }
    const wrapper=document.createElement('section'),help=document.createElement('p'),diagram=document.createElement('div'),alternative=document.createElement('p'),form=document.createElement('div');
    wrapper.className='triangle-centers-exercise';help.className='mathlab__result';alternative.className='mathlab__result';alternative.setAttribute('aria-live','polite');
    help.textContent='Синий — исходный треугольник. Зелёная окружность — только твои O и R, коричневая — только твои I и r. Введи центр обеими координатами и положительный радиус. Форма ничего не строит за тебя и не исправляет центры. Рисунок приближён; точные координаты сохраняются в полях и проверяются сервером.';
    wrapper.append(window.ReplayInputHelp?.prepare(help,'Введи обе координаты центров и положительные радиусы.')||help,diagram,alternative,form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});let disposed=false;
    function draw() {
      if(disposed)return;
      let raw;try{raw=JSON.parse(answer.value);}catch{raw={};}
      if(!raw||typeof raw!=='object'||Array.isArray(raw))raw={};
      const centers=[],points=[...Object.values(source)];
      for(const [name,radiusKey,color] of [['O','R','#466a52'],['I','r','#a16b3c']]) {
        if(!(spec.fields||[]).some(field=>field.key==='x'+name))continue;
        const x=numeric(raw['x'+name]),y=numeric(raw['y'+name]),radius=numeric(raw[radiusKey]);
        if(x===null||y===null)continue;
        const validRadius=radius!==null&&radius>0;centers.push({name,p:[x,y],radius:validRadius?radius:null,color,radiusKey});points.push([x,y]);
        if(validRadius)points.push([x-radius,y-radius],[x+radius,y+radius]);
      }
      const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
      const scale=Math.min(460/Math.max(2,xmax-xmin),300/Math.max(2,ymax-ymin)),cx=(xmin+xmax)/2,cy=(ymin+ymax)/2,screen=p=>[300+(p[0]-cx)*scale,185-(p[1]-cy)*scale];
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 600 420');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');
      function node(tag,attributes,text){const element=document.createElementNS(NS,tag);Object.entries(attributes).forEach(([key,value])=>element.setAttribute(key,String(value)));if(text!==undefined)element.textContent=text;svg.append(element);return element;}
      for(const center of centers) {
        const [x,y]=screen(center.p);
        if(center.radius!==null)node('circle',{cx:x,cy:y,r:center.radius*scale,fill:'none',stroke:center.color,'stroke-width':2.3,'data-authored-circle':center.name});
        node('circle',{cx:x,cy:y,r:4,fill:center.color,'data-authored-center':center.name});node('text',{x:x+8,y:y-8},center.name);
      }
      node('polygon',{points:['A','B','C'].map(name=>screen(source[name]).join(',')).join(' '),fill:'none',stroke:'#315d78','stroke-width':2,'data-center-triangle':'source'});
      for(const name of ['A','B','C']){const [x,y]=screen(source[name]);node('circle',{cx:x,cy:y,r:3,fill:'#315d78'});node('text',{x:x+7,y:y+15},name);}
      const description=centers.map(center=>'Твой '+center.name+'('+raw['x'+center.name]+'; '+raw['y'+center.name]+'), '+center.radiusKey+'='+(center.radius!==null?raw[center.radiusKey]:'не задан положительный радиус')+'.').join(' ')||'Центры и окружности пока не заданы.';
      alternative.textContent=description+' Это отображение собственного ввода, не оценка построения. Источник: '+['A','B','C'].map(name=>name+'('+spec.source[name].join('; ')+')').join(', ')+'.';
      svg.setAttribute('aria-label',alternative.textContent);diagram.replaceChildren(svg);
    }
    answer.addEventListener('input',draw);draw();
    return ()=>{if(disposed)return;disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayTriangleCenters=Object.freeze({mount});
})();
