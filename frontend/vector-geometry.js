(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(Math.abs(value)<1e-10?0:value);
  function number(raw){return window.ReplayFunctionExercise?.previewNumber(raw)??null;}
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const source=Object.fromEntries(Object.entries(spec.source||{}).map(([name,p])=>[name,Array.isArray(p)&&p.length===2?p.map(number):[]]));
    if(!['A','B','C','D','O',...(spec.mode==='basis'?['E','F']:[])].every(name=>source[name]?.length===2&&source[name].every(value=>value!==null))){container.textContent='Не удалось открыть векторы.';return ()=>{};}
    const ownNames=spec.mode==='operations'?['S','T','W']:['relations','basis'].includes(spec.mode)?[]:['Q','R'];
    const wrapper=document.createElement('section');wrapper.className='vector-geometry';
    const heading=document.createElement('h3');heading.textContent='Исходные стрелки и твой перенос';wrapper.append(heading);
    const help=document.createElement('p');help.className='mathlab__result';help.textContent=spec.mode==='operations'?'Синие стрелки — исходные u=AB,v=CD. Самостоятельно введи обе компоненты u+v, k·u, u−v и концы своих OS,OT,OW из O. Стрелки показывают только твои координаты S,T,W; они не вычисляются из введённых компонент. k='+String(spec.scalar)+'.':spec.mode==='basis'?'Исходные стрелки u=AB,v=CD,w=EF. Введи САМИ два коэффициента λ и μ, чтобы λu+μv=w по обеим компонентам. Рисунок не подставляет коэффициенты; их суммы недостаточно.':'Синие стрелки — исходные u=AB,v=CD. Твои OQ,OR появятся после ввода обеих координат концов. Дуга показывает выбранную тобой область между твоими направлениями; число градусов не подставляется. Рисунок и отметка не подтверждают правильность ввода.';wrapper.append(window.ReplayInputHelp?.prepare(help,spec.mode==='operations'?'u=AB, v=CD, k='+String(spec.scalar)+'. Заполни компоненты и концы стрелок.':spec.mode==='basis'?'w=λu+μv. Введи оба коэффициента λ и μ.':'Введи концы перенесённых векторов и отметь угол.')||help);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 440');svg.setAttribute('role','img');wrapper.append(svg);
    const details=document.createElement('details');details.className='mathlab__alternative';const summary=document.createElement('summary');summary.textContent='Точные координаты и твоя отметка';const table=document.createElement('table');table.className='data-table';details.append(summary,table);wrapper.append(details);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise?.mount(form,{...spec,kind:'function'},answer)||(()=>{});const controls=form.children[0];let disposed=false;
    function draw(){
      if(disposed||controls?.disabled)return;
      let values;try{values=JSON.parse(answer.value);}catch{values={};}if(!values||typeof values!=='object'||Array.isArray(values))values={};
      const own={};for(const name of ownNames){const x=number(values['x'+name]),y=number(values['y'+name]);if(x!==null&&y!==null)own[name]=[x,y];}
      const points={...source,...own},list=Object.values(points),xs=list.map(p=>p[0]),ys=list.map(p=>p[1]);const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys),scale=Math.min(460/Math.max(2,xmax-xmin),310/Math.max(2,ymax-ymin)),cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
      const screen=p=>[300+(p[0]-cx)*scale,205-(p[1]-cy)*scale];svg.replaceChildren();
      function node(tag,attrs,text){const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=text;svg.append(child);return child;}
      function arrow(a,b,color,label,student){const p=screen(a),q=screen(b),dx=q[0]-p[0],dy=q[1]-p[1],length=Math.hypot(dx,dy);if(length>1e-9){node('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:color,'stroke-width':2.5,[student?'data-vector-student':'data-vector-source']:label});const ux=dx/length,uy=dy/length,head=Math.min(10,length*.25);node('polyline',{points:[[q[0]-head*ux+head*.45*uy,q[1]-head*uy-head*.45*ux],q,[q[0]-head*ux-head*.45*uy,q[1]-head*uy+head*.45*ux]].map(p=>p.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':2.5});}
        node('text',{x:(p[0]+q[0])/2+9,y:(p[1]+q[1])/2-9,'font-size':12},label);}
      arrow(source.A,source.B,'#315d78','u',false);arrow(source.C,source.D,'#517484','v',false);
      if(spec.mode==='basis')arrow(source.E,source.F,'#795647','w',false);
      if(own.Q)arrow(source.O,own.Q,'#466a52','OQ',true);if(own.R)arrow(source.O,own.R,'#a2693e','OR',true);
      for(const [name,color,label] of [['S','#466a52','OS=u+v'],['T','#a2693e','OT=k·u'],['W','#795647','OW=u−v']])if(own[name])arrow(source.O,own[name],color,label,true);
      if(spec.mode==='angle'&&own.Q&&own.R&&['minor','reflex'].includes(values.arc)){
        const o=screen(source.O),q=screen(own.Q),r=screen(own.R),u=[q[0]-o[0],q[1]-o[1]],v=[r[0]-o[0],r[1]-o[1]],ul=Math.hypot(...u),vl=Math.hypot(...v);
        if(ul>1e-9&&vl>1e-9){const start=Math.atan2(u[1],u[0]);let delta=Math.atan2(v[1],v[0])-start;while(delta>Math.PI)delta-=2*Math.PI;while(delta<-Math.PI)delta+=2*Math.PI;if(values.arc==='reflex')delta+=delta>0?-2*Math.PI:2*Math.PI;const radius=Math.min(45,ul*.35,vl*.35);const path=Array.from({length:61},(_,i)=>[o[0]+radius*Math.cos(start+delta*i/60),o[1]+radius*Math.sin(start+delta*i/60)]);node('polyline',{points:path.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#795647','stroke-width':2,'data-vector-angle':values.arc});node('text',{x:o[0]+(radius+16)*Math.cos(start+delta/2),y:o[1]+(radius+16)*Math.sin(start+delta/2),'text-anchor':'middle','font-size':12},values.angle?values.angle+'°':'Твоя дуга');}
      }
      const used=new Map();Object.entries(points).forEach(([name,p])=>{const at=screen(p),key=JSON.stringify(at),offset=used.get(key)||0;used.set(key,offset+1);node('circle',{cx:at[0],cy:at[1],r:own[name]?4:3,fill:own[name]?'#466a52':'#315d78',[own[name]?'data-vector-endpoint':'data-vector-point']:name});node('text',{x:at[0]+7,y:at[1]-7+offset*14,'font-size':11},name);});
      const head=document.createElement('thead'),header=document.createElement('tr');['Точка','x','y'].forEach(text=>{const cell=document.createElement('th');cell.scope='col';cell.textContent=text;header.append(cell);});head.append(header);const body=document.createElement('tbody');
      const rows=[...Object.entries(spec.source).map(([name,p])=>[name,...p])];for(const name of ownNames)rows.push([name,values['x'+name]||'Не задано',values['y'+name]||'Не задано']);
      rows.forEach(row=>{const tr=document.createElement('tr');row.forEach((text,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=String(text);tr.append(cell);});body.append(tr);});table.replaceChildren(head,body);
      svg.setAttribute('aria-label','Исходные u=AB,v=CD'+(spec.mode==='basis'?',w=EF':'')+'; '+Object.entries(own).map(([name,p])=>name+'('+p.map(fmt).join(';')+')').join(', ')+(spec.mode==='operations'?'. Три собственных результата OS,OT,OW.':spec.mode==='basis'?'. Твои коэффициенты: λ='+(values.lambda||'не задан')+', μ='+(values.mu||'не задан')+'.':'. Твоя дуга: '+(values.arc||'не задана')+', твой угол: '+(values.angle||'не задан')+'.')+' Точные координаты в таблице.');
    }
    answer.addEventListener('input',draw);draw();return ()=>{disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayVectorGeometry={mount};
})();
