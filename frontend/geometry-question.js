(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(Math.abs(value)<1e-10?0:value);
  const validPoint=p=>Array.isArray(p)&&p.length===2&&p.every(value=>typeof value==='number'&&Number.isFinite(value)&&Math.abs(value)<=1e6);
  function draw(container,diagram) {
    if(!diagram||typeof diagram!=='object')return;
    const points=Object.fromEntries(Object.entries(diagram.points||{}).filter(([name,p])=>typeof name==='string'&&validPoint(p)).slice(0,40));
    if(!Object.keys(points).length)return;
    const segments=(Array.isArray(diagram.segments)?diagram.segments:[]).filter(s=>s&&points[s.from]&&points[s.to]).slice(0,40);
    const circles=(Array.isArray(diagram.circles)?diagram.circles:[]).filter(c=>c&&points[c.center]&&typeof c.radius==='number'&&Number.isFinite(c.radius)&&c.radius>0&&c.radius<=1e6).slice(0,10);
    const angles=(Array.isArray(diagram.angles)?diagram.angles:[]).filter(a=>a&&points[a.vertex]&&points[a.from]&&points[a.to]).slice(0,20);
    const wrapper=document.createElement('section');wrapper.className='geometry-condition';
    const title=document.createElement('h3');title.textContent='Размеченный чертёж условия';wrapper.append(title);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 420');svg.setAttribute('role','img');svg.setAttribute('aria-label','Размеченный чертёж. Все точки, отрезки и углы перечислены в доступной таблице под рисунком.');
    const extents=[...Object.values(points),...circles.flatMap(c=>{const p=points[c.center];return [[p[0]-c.radius,p[1]-c.radius],[p[0]+c.radius,p[1]+c.radius]];})];
    const xs=extents.map(p=>p[0]),ys=extents.map(p=>p[1]);const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
    const scale=Math.min(480/Math.max(1,xmax-xmin),300/Math.max(1,ymax-ymin));
    const cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
    const screen=p=>[300+(p[0]-cx)*scale,195-(p[1]-cy)*scale];
    function node(tag,attrs,text) {const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=String(text);svg.append(child);return child;}
    const rows=[];
    circles.forEach((circle,index)=>{
      const p=screen(points[circle.center]);node('circle',{cx:p[0],cy:p[1],r:circle.radius*scale,fill:'none',stroke:index?'#466a52':'#315d78','stroke-width':2,'stroke-dasharray':circle.dashed?'6 4':'none','data-geometry-circle':index});
      node('text',{x:p[0]+circle.radius*scale*.65,y:p[1]-circle.radius*scale*.65+index*15,'font-size':12},circle.label||'');
      rows.push(['Окружность',circle.label||String(index+1),'Центр '+circle.center+', радиус '+fmt(circle.radius)]);
    });
    segments.forEach((segment,index)=>{
      const a=screen(points[segment.from]),b=screen(points[segment.to]);node('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:'#315d78','stroke-width':2,'data-geometry-segment':index});
      if(segment.label)node('text',{x:(a[0]+b[0])/2+7,y:(a[1]+b[1])/2-7,'font-size':12},segment.label);
      rows.push(['Отрезок / прямая',segment.from+'—'+segment.to,segment.label||'Без числового условия']);
    });
    (Array.isArray(diagram.arcs)?diagram.arcs:[]).slice(0,10).forEach((arc,index)=>{
      if(!arc||!points[arc.center]||![arc.radius,arc.start,arc.end].every(Number.isFinite)||arc.radius<=0)return;
      function position(t) {
        const theta=(arc.start+(arc.end-arc.start)*t)*Math.PI/180;let x=arc.radius*Math.cos(theta),y=arc.radius*Math.sin(theta);
        if(arc.transform?.reflect)x=-x;
        for(let k=0;k<(arc.transform?.quarterTurns||0)%4;k++)[x,y]=[-y,x];
        return screen([points[arc.center][0]+x,points[arc.center][1]+y]);
      }
      const path=Array.from({length:41},(_,i)=>position(i/40));node('polyline',{points:path.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#b16b38','stroke-width':4,'data-geometry-arc':index});
      const mid=position(.5);node('text',{x:mid[0]+9,y:mid[1]-9,'font-size':13},arc.label||'');rows.push(['Дуга',arc.label||String(index+1),'На окружности с центром '+arc.center]);
    });
    angles.forEach((angle,index)=>{
      const v=screen(points[angle.vertex]),a=screen(points[angle.from]),b=screen(points[angle.to]);
      const va=[a[0]-v[0],a[1]-v[1]],vb=[b[0]-v[0],b[1]-v[1]];const la=Math.hypot(...va),lb=Math.hypot(...vb);
      if(la<1e-9||lb<1e-9)return;
      const first=Math.atan2(va[1],va[0]);let delta=Math.atan2(vb[1],vb[0])-first;
      while(delta>Math.PI)delta-=2*Math.PI;while(delta<-Math.PI)delta+=2*Math.PI;
      const radius=Math.min(23,la*.18,lb*.18);
      const path=angle.right?[[v[0]+va[0]/la*radius,v[1]+va[1]/la*radius],[v[0]+(va[0]/la+vb[0]/lb)*radius,v[1]+(va[1]/la+vb[1]/lb)*radius],[v[0]+vb[0]/lb*radius,v[1]+vb[1]/lb*radius]]:
        Array.from({length:21},(_,k)=>[v[0]+radius*Math.cos(first+delta*k/20),v[1]+radius*Math.sin(first+delta*k/20)]);
      node('polyline',{points:path.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#76654d','stroke-width':1.5,'data-geometry-angle':index});
      const mid=first+delta/2;node('text',{x:v[0]+(radius+15)*Math.cos(mid),y:v[1]+(radius+15)*Math.sin(mid)+4,'text-anchor':'middle','font-size':11,'data-geometry-angle-label':index},angle.label||'');
      rows.push(['Угол',angle.label||String(index+1),'Вершина '+angle.vertex+'; лучи '+angle.vertex+angle.from+' и '+angle.vertex+angle.to]);
    });
    const used=new Map();Object.entries(points).forEach(([name,p])=>{
      const at=screen(p),key=JSON.stringify(p),offset=used.get(key)||0;used.set(key,offset+1);node('circle',{cx:at[0],cy:at[1],r:3,fill:'#315d78','data-geometry-point':name});node('text',{x:at[0]+7,y:at[1]-7+offset*15,'font-size':12},name);rows.push(['Точка',name,'('+fmt(p[0])+';'+fmt(p[1])+')']);
    });
    wrapper.append(svg);
    (Array.isArray(diagram.notes)?diagram.notes:[]).forEach(text=>{const p=document.createElement('p');p.className='mathlab__result';p.textContent=String(text);wrapper.append(p);});
    const details=document.createElement('details');details.className='mathlab__alternative';const summary=document.createElement('summary');summary.textContent='Все подписи и расположение лучей';details.append(summary);
    const table=document.createElement('table');table.className='data-table';const caption=document.createElement('caption');caption.textContent='Объекты чертежа (координаты схематические)';table.append(caption);
    const head=document.createElement('thead'),headrow=document.createElement('tr');['Объект','Метка','Данные / расположение'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;headrow.append(th);});head.append(headrow);
    const body=document.createElement('tbody');rows.forEach(values=>{const row=document.createElement('tr');values.forEach((text,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=text;row.append(cell);});body.append(row);});table.append(head,body);details.append(table);wrapper.append(details);container.append(wrapper);
  }
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const wrapper=document.createElement('section');wrapper.className='geometry-question';draw(wrapper,spec.geometryDiagram);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    return window.ReplayFunctionExercise?.mount(form,{...spec,kind:'function'},answer)||(()=>{});
  }
  window.ReplayGeometryQuestion={mount,draw};
})();
