(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const regions={sector_ccw:'Сектор против часовой стрелки',sector_cw:'Сектор по часовой стрелке',segment_ccw:'Сегмент против часовой стрелки',segment_cw:'Сегмент по часовой стрелке'};
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const angle=window.ReplayFunctionExercise?.previewNumber(spec?.given?.angle);
    const degrees=angle===null?null:angle*(spec?.given?.unit==='pi'?180:1);
    if(spec?.kind!=='circle_region'||!Number.isFinite(degrees)||degrees<0||degrees>360) {
      container.textContent='Не удалось открыть исходную дугу.';return ()=>{};
    }
    const wrapper=document.createElement('section'),note=document.createElement('p');wrapper.className='circle-region-exercise';note.className='mathlab__result';
    note.textContent='Выделение отражает только твой выбор, правильность проверит сервер. Сначала выбери область в форме. Точные числа вводи самостоятельно: площадь = k·π + q, длина дуги = l·π. Коэффициенты при π и слагаемое q вводятся отдельно; π округлять не нужно.';
    const diagram=document.createElement('div'),form=document.createElement('div');wrapper.append(window.ReplayInputHelp?.prepare(note,'Площадь = k·π + q, дуга = l·π. Введи коэффициенты.')||note,diagram,form);container.replaceChildren(wrapper);
    const dispose=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});let disposed=false;
    function draw() {
      if(disposed)return;
      let selected='';try{selected=JSON.parse(answer.value)?.region||'';}catch{/* Incomplete answer remains unshaded. */}
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 400 320');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');
      svg.setAttribute('aria-label','Круг с центром O. A справа, B получена поворотом против часовой стрелки на '+degrees+'°. '+(regions[selected]?'Твоё выделение: '+regions[selected]+'.':'Область ещё не выбрана.')+' Это не оценка правильности.');
      const center=[200,150],radius=100,A=[300,150],radians=degrees*Math.PI/180,B=[200+radius*Math.cos(radians),150-radius*Math.sin(radians)];
      function node(tag,attributes,text) {
        const element=document.createElementNS(NS,tag);Object.entries(attributes).forEach(([key,value])=>element.setAttribute(key,String(value)));if(text!==undefined)element.textContent=text;svg.append(element);return element;
      }
      if(regions[selected]) {
        const ccw=selected.endsWith('ccw'),theta=ccw?degrees:360-degrees,sweep=ccw?0:1;
        if(theta===360)node('circle',{cx:center[0],cy:center[1],r:radius,fill:'#bdd7c6','data-circle-region':selected,'data-circle-sweep':theta});
        else if(theta>0) {
          const prefix=selected.startsWith('sector')?'M '+center.join(' ')+' L '+A.join(' '):'M '+A.join(' ');
          node('path',{d:prefix+' A '+radius+' '+radius+' 0 '+(theta>180?1:0)+' '+sweep+' '+B.join(' ')+' Z',fill:'#bdd7c6','data-circle-region':selected,'data-circle-sweep':theta});
        } else node('text',{x:12,y:26,'data-circle-region':selected,'data-circle-sweep':0},'Твоё выделение — пустая область');
      }
      node('circle',{cx:center[0],cy:center[1],r:radius,fill:'none',stroke:'#315d78','stroke-width':2,'data-circle-outline':'source'});
      for(const end of [A,B])node('line',{x1:center[0],y1:center[1],x2:end[0],y2:end[1],stroke:'#707a71','stroke-width':1.5,'stroke-dasharray':'4 3','data-circle-radius':'source'});
      node('line',{x1:A[0],y1:A[1],x2:B[0],y2:B[1],stroke:'#9b613c','stroke-width':2.5,'data-circle-chord':'source'});
      node('circle',{cx:center[0],cy:center[1],r:3,fill:'#315d78'});node('text',{x:182,y:167},'O');
      node('text',{x:A[0]+9,y:A[1]+15},'A');node('text',{x:B[0]+8,y:B[1]-10},degrees===0||degrees===360?'B=A':'B');
      node('text',{x:12,y:286},'R = '+String(spec.given.radius).slice(0,80)+' см; исходный угол '+spec.given.angle+(spec.given.unit==='pi'?'π рад':'°')+' против часовой стрелки');
      node('text',{x:12,y:306},'Штриховые линии — радиусы, сплошная коричневая — хорда.');
      diagram.replaceChildren(svg);
    }
    answer.addEventListener('input',draw);draw();
    return ()=>{if(disposed)return;disposed=true;answer.removeEventListener('input',draw);dispose();};
  }
  window.ReplayCircleRegion=Object.freeze({mount});
})();
