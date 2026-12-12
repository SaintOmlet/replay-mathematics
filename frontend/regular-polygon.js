(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const labels={a:'a',P:'P',S:'S',R:'R',r:'r'};

  function draw(container,spec) {
    const sides=spec?.n;
    const source=document.createElement('p');source.className='mathlab__result';
    const kind=spec?.given?.element;
    const known=typeof spec?.given?.value==='string'?spec.given.value.slice(0,120):'?';
    source.textContent='Исходные данные: n = '+String(sides)+', '+(labels[kind]||'?')+' = '+known+'. Схема показывает обозначения; её масштаб не задаёт размеры.';
    container.append(source);
    if(!Number.isInteger(sides)||sides<3||sides>360)return;
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 360 280');svg.setAttribute('class','function-plot');
    svg.setAttribute('role','img');svg.setAttribute('aria-label','Схема правильного '+sides+'-угольника. O — центр, R — от центра к вершине, r — перпендикуляр от центра к стороне, a — сторона. Числовые размеры не вычислены.');
    function node(tag,attributes,text) {
      const element=document.createElementNS(NS,tag);
      Object.entries(attributes).forEach(([key,value])=>element.setAttribute(key,String(value)));
      if(text!==undefined)element.textContent=text;
      svg.append(element);return element;
    }
    const center=[180,140],radius=94;
    const vertices=Array.from({length:sides},(_,index)=>{
      const angle=-Math.PI/2+2*Math.PI*index/sides;
      return [center[0]+radius*Math.cos(angle),center[1]+radius*Math.sin(angle)];
    });
    const A=vertices[0],B=vertices[1],M=[(A[0]+B[0])/2,(A[1]+B[1])/2];
    node('polygon',{points:vertices.map(point=>point.join(',')).join(' '),fill:'none',stroke:'#315d78','stroke-width':2,'data-polygon-outline':'given'});
    node('line',{x1:A[0],y1:A[1],x2:B[0],y2:B[1],stroke:'#b16b38','stroke-width':4,'data-polygon-side':'a'});
    node('line',{x1:center[0],y1:center[1],x2:A[0],y2:A[1],stroke:'#466a52','stroke-width':2,'data-polygon-radius':'R'});
    node('line',{x1:center[0],y1:center[1],x2:M[0],y2:M[1],stroke:'#666','stroke-width':2,'stroke-dasharray':'5 4','data-polygon-radius':'r'});
    node('circle',{cx:center[0],cy:center[1],r:3,fill:'#303634'});
    node('text',{x:center[0]-16,y:center[1]+15},'O');
    node('text',{x:center[0]-18,y:(center[1]+A[1])/2},'R = '+(kind==='R'?known:'?'));
    node('text',{x:(center[0]+M[0])/2+9,y:(center[1]+M[1])/2+14},'r = '+(kind==='r'?known:'?'));
    node('text',{x:M[0]+10,y:M[1]-9},'a = '+(kind==='a'?known:'?'));
    container.append(svg);
  }

  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const wrapper=document.createElement('section');wrapper.className='regular-polygon-exercise';
    const note=document.createElement('p');note.className='mathlab__result';
    note.textContent=spec?.mode==='exact'
      ?'Точный режим: все длины, площадь и углы вводи без округления. Для восьмиугольника поддерживаются sqrt(2+sqrt(2)) и sqrt(2-sqrt(2)). Восстанови весь набор самостоятельно.'
      :'Вычислительный режим: все длины, периметр и площадь округляй до 0.001; центральный и внутренний углы — до 0.01°. Промежуточные величины не округляй.';
    const impossible=document.createElement('p');impossible.className='mathlab__result';
    impossible.textContent='Если условия невозможны, выбери «нет», во всех семи числовых полях введи ∅, а для обеих формул выбери «Невырожденной фигуры нет». Выбор не заполняет остальные поля за тебя.';
    const diagram=document.createElement('div'),form=document.createElement('div');
    wrapper.append(window.ReplayInputHelp?.prepare(note,spec?.mode==='exact'?'Введи все величины точно, без округления.':'Длины и площадь до 0.001, углы до 0.01°.')||note,window.ReplayInputHelp?.prepare(impossible,'Если фигуры нет: «нет», числа ∅, формулы «Невырожденной фигуры нет».')||impossible,diagram,form);container.replaceChildren(wrapper);
    draw(diagram,spec);
    const dispose=window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});
    let disposed=false;
    return ()=>{if(disposed)return;disposed=true;dispose();};
  }
  window.ReplayRegularPolygon={mount};
})();
