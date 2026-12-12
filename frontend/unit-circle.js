(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(value);
  function mount(container,spec,answer){
    const wrapper=document.createElement('section'),heading=document.createElement('h3');heading.textContent='Твоя точка и направленный угол';wrapper.append(heading);
    const help=document.createElement('p');help.className='mathlab__result';help.textContent='Отметь точку обеими координатами и отдельно задай свою дугу. P и дуга строятся только по твоим полям и могут не совпасть при ошибке. Правильные координаты не подставляются. Координаты с корнями вводи через sqrt; экран показывает приближения.';wrapper.append(window.ReplayInputHelp?.prepare(help,'Введи обе координаты точки и задай дугу.')||help);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 560 440');svg.setAttribute('role','img');wrapper.append(svg);
    const alternative=document.createElement('p');alternative.className='mathlab__result';alternative.setAttribute('aria-live','polite');wrapper.append(alternative);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise.mount(form,{...spec,kind:'unit_circle'},answer);let disposed=false;
    const numeric=raw=>window.ReplayTriangleConstruction.previewNumber(raw);
    function node(tag,attrs,text){const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=text;svg.append(child);return child;}
    function draw(){
      if(disposed)return;let raw;try{raw=JSON.parse(answer.value);}catch{raw={};}
      svg.replaceChildren();const sx=x=>280+x*150,sy=y=>220-y*150;
      node('circle',{cx:280,cy:220,r:150,fill:'none',stroke:'#b5bcb0','stroke-width':2,'data-unit-circle':'true'});
      node('line',{x1:65,x2:495,y1:220,y2:220,stroke:'#8a9385'});node('line',{x1:280,x2:280,y1:25,y2:415,stroke:'#8a9385'});
      node('text',{x:505,y:225},'x');node('text',{x:287,y:22},'y');
      for(const [x,y,label] of [[1,0,'1'],[-1,0,'−1'],[0,1,'1'],[0,-1,'−1']])node('text',{x:sx(x)+7,y:sy(y)+16,'font-size':12},label);
      const x=numeric(raw.xP),y=numeric(raw.yP);let point='P пока не задана.';
      if(x!==null&&y!==null&&Math.abs(x)<=2&&Math.abs(y)<=2){node('line',{x1:280,y1:220,x2:sx(x),y2:sy(y),stroke:'#477850','stroke-width':2,'data-own-radius':'true'});node('circle',{cx:sx(x),cy:sy(y),r:5,fill:'#315d78','data-own-point':'P'});node('text',{x:sx(x)+8,y:sy(y)-8},'P');point='Твоя P: ('+raw.xP+'; '+raw.yP+'), на экране ('+fmt(x)+'; '+fmt(y)+').';}
      else if(x!==null&&y!==null)point='Твоя P: ('+raw.xP+'; '+raw.yP+'), за пределами окна. Координаты сохраняются точно.';
      let angle=spec.mode==='angle'?numeric(raw.remainder):numeric(raw.principal);
      if(angle!==null)angle*=spec.mode==='angle'?Math.PI:Math.PI/180;
      let arc='Дуга не задана.';
      if(angle!==null&&Number.isFinite(angle)&&Math.abs(angle)<=2*Math.PI+.001){
        const r=65,count=Math.max(1,Math.ceil(Math.abs(angle)*20)),points=[];
        for(let k=0;k<=count;k++){const t=angle*k/count;points.push([280+r*Math.cos(t),220-r*Math.sin(t)]);}
        node('polyline',{points:points.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#aa7937','stroke-width':2.5,'data-own-angle':'true'});
        const end=points.at(-1),prev=points.at(-2);
        if(prev&&Math.abs(angle)>.001){const dx=end[0]-prev[0],dy=end[1]-prev[1],length=Math.hypot(dx,dy),ux=dx/length,uy=dy/length;node('polygon',{points:[end,[end[0]-ux*10+uy*4,end[1]-uy*10-ux*4],[end[0]-ux*10-uy*4,end[1]-uy*10+ux*4]].map(p=>p.join(',')).join(' '),fill:'#aa7937','data-own-arrow':'true'});}
        arc=spec.mode==='angle'?'Твой остаток: '+raw.remainder+'·π; полные обороты со знаком: '+(raw.turns||'не заданы')+'.':'Твой основной угол: '+raw.principal+'°.';
      }
      alternative.textContent=point+' '+arc;svg.setAttribute('aria-label',alternative.textContent+' Единичная окружность, начало поворота(1;0).');
    }
    answer.addEventListener('input',draw);draw();return()=>{disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayUnitCircle={mount};
})();
