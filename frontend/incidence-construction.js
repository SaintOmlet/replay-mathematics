(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const number=window.ReplayTriangleConstruction.previewNumber;
    const source=Object.fromEntries(Object.entries(spec.source||{}).map(([name,p])=>[name,p.map(number)]));
    if(!source.A||!source.B||Object.values(source).some(p=>p.length!==2||p.includes(null))) {
      container.textContent='Не удалось открыть исходные точки.';return ()=>{};
    }
    const wrapper=document.createElement('section');
    const heading=document.createElement('h3');heading.textContent=spec.title||'Твои точки и прямые';
    const note=document.createElement('p');note.textContent='Синие объекты заданы условием, зелёные строятся только по твоему вводу. Прямые продолжаются за края окна. Масштаб обеих осей одинаков; точные координаты и коэффициенты сохраняются в ответе.';
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 420');svg.setAttribute('role','img');
    const description=document.createElement('p');description.className='mathlab__result';
    const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent='Точные исходные координаты';
    const table=document.createElement('table');table.className='data-table';details.append(summary,table);
    for(const [name,p] of Object.entries(spec.source)) {
      const row=document.createElement('tr');
      [name,...p].forEach((value,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=String(value);row.append(cell);});table.append(row);
    }
    const form=document.createElement('div');wrapper.append(heading,window.ReplayInputHelp?.prepare(note,'Введи координаты построения. Зелёным показан твой ввод.')||note,svg,description,details,form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise.mount(form,spec,answer);const fieldset=form.children[0];let disposed=false;
    function draw() {
      if(disposed||fieldset.disabled)return;
      let values;try{values=JSON.parse(answer.value);}catch{values={};}
      if(!values||typeof values!=='object'||Array.isArray(values))values={};
      const own={};
      for(const field of spec.fields) {
        if(!field.key.startsWith('x')||field.kind!=='number')continue;
        const name=field.key.slice(1),x=number(values['x'+name]),y=number(values['y'+name]);
        if(x!==null&&y!==null)own[name]=[x,y];
      }
      const points=[...Object.values(source),...Object.values(own)];
      const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
      const cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2;
      const scale=Math.min(450/Math.max(2,Math.max(...xs)-Math.min(...xs)),280/Math.max(2,Math.max(...ys)-Math.min(...ys)));
      const screen=p=>[300+(p[0]-cx)*scale,195-(p[1]-cy)*scale];svg.replaceChildren();
      function node(tag,attrs,text) {
        const child=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))child.setAttribute(k,String(v));
        if(text!==undefined)child.textContent=text;svg.append(child);return child;
      }
      function drawLine(a,b,c,color,attribute) {
        if(![a,b,c].every(Number.isFinite)||(a===0&&b===0))return false;
        const xmin=cx-265/scale,xmax=cx+265/scale,ymin=cy-170/scale,ymax=cy+170/scale;
        const candidates=[];
        const push=(x,y)=>{if(x>=xmin-1e-7&&x<=xmax+1e-7&&y>=ymin-1e-7&&y<=ymax+1e-7&&!candidates.some(p=>Math.hypot(p[0]-x,p[1]-y)<1e-7))candidates.push([x,y]);};
        if(b!==0){push(xmin,(-c-a*xmin)/b);push(xmax,(-c-a*xmax)/b);}
        if(a!==0){push((-c-b*ymin)/a,ymin);push((-c-b*ymax)/a,ymax);}
        if(candidates.length<2)return false;
        const p=screen(candidates[0]),q=screen(candidates[1]);
        node('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:color,'stroke-width':2,[attribute]:'true'});return true;
      }
      for(const [start,end] of spec.lines||[]) {
        const p=source[start],q=source[end];if(!p||!q)continue;
        drawLine(q[1]-p[1],p[0]-q[0],(q[0]-p[0])*p[1]-(q[1]-p[1])*p[0],'#315d78','data-incidence-source-line');
      }
      function path(start,end,kind,student) {
        const p=screen(start);let q=screen(end);const dx=q[0]-p[0],dy=q[1]-p[1];
        const length=Math.hypot(dx,dy);if(length<1e-9)return;
        if(kind==='ray') {
          const horizontal=dx>0?(565-p[0])/dx:dx<0?(35-p[0])/dx:Infinity;
          const vertical=dy>0?(365-p[1])/dy:dy<0?(25-p[1])/dy:Infinity;
          const t=Math.min(horizontal,vertical);q=[p[0]+t*dx,p[1]+t*dy];
        }
        const color=student?'#466a52':'#315d78';
        node('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:color,'stroke-width':2,
          [student?'data-incidence-own-path':'data-incidence-source-path']:kind});
        if(kind==='ray') {
          const ux=dx/length,uy=dy/length;
          node('polygon',{points:`${q[0]},${q[1]} ${q[0]-9*ux+4*uy},${q[1]-9*uy-4*ux} ${q[0]-9*ux-4*uy},${q[1]-9*uy+4*ux}`,fill:color,'data-incidence-ray-arrow':student?'own':'source'});
        }
      }
      for(const entry of spec.paths||[])if(source[entry.from]&&source[entry.to])path(source[entry.from],source[entry.to],entry.kind,false);
      for(const entry of spec.ownPaths||[]) {
        const p=own[entry.from]||source[entry.from],q=own[entry.to]||source[entry.to];if(p&&q)path(p,q,entry.kind,true);
      }
      const coefficients=['a','b','c'].map(key=>number(values[key]));let ownLine=false;
      if(coefficients.every(value=>value!==null))ownLine=drawLine(...coefficients,'#466a52','data-incidence-own-line');
      const occupied=new Map();
      for(const [name,p,student] of [...Object.entries(source).map(([n,p])=>[n,p,false]),...Object.entries(own).map(([n,p])=>[n,p,true])]) {
        const at=screen(p),key=at.join(','),offset=occupied.get(key)||0;occupied.set(key,offset+1);
        node('circle',{cx:at[0],cy:at[1],r:student?4:3,fill:student?'#466a52':'#315d78',[student?'data-incidence-own-point':'data-incidence-source-point']:name});
        node('text',{x:at[0]+7,y:at[1]-7+14*offset,'font-size':12},name);
      }
      const ownText=Object.keys(own).map(name=>name+'=('+values['x'+name]+';'+values['y'+name]+')').join(', ');
      description.textContent=(ownText?'Твои точки: '+ownText+'. ':'Твои точки пока не заданы. ')+
        (spec.fields.some(field=>field.key==='a')?(ownLine?'Твоя прямая: ('+values.a+')x+('+values.b+')y+('+values.c+')=0.':coefficients.every(v=>v!==null)?'Твоя прямая не видна в окне либо нормаль нулевая.':'Коэффициенты своей прямой ещё не заданы.'):'');
      svg.setAttribute('aria-label','Исходные точки: '+Object.entries(spec.source).map(([n,p])=>n+'('+p.join(';')+')').join(', ')+'. '+description.textContent);
    }
    answer.addEventListener('input',draw);draw();
    return ()=>{disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayIncidenceConstruction=Object.freeze({mount});
})();
