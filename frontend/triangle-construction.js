(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(Math.abs(value)<1e-9?0:value);
  // Preview arithmetic only. The server compares bounded exact radicals; raw
  // strings remain unchanged, and no JavaScript source is evaluated here.
  function previewNumber(raw) {
    if(typeof raw!=='string'||raw.length>120)return null;
    const source=raw.replace(/−/g,'-').replace(/,/g,'.').replace(/√/g,'sqrt').replace(/\s/g,'');
    const tokens=source.match(/sqrt|\d+(?:\.\d*)?|\.\d+|[()+*/^\-]/gi)||[];
    if(!source||tokens.length>100||tokens.join('').toLowerCase()!==source.toLowerCase())return null;
    let at=0,depth=0;
    function checked(value) {if(!Number.isFinite(value)||Math.abs(value)>1e12)throw new Error();return value;}
    function expression(){let value=product();while(['+','-'].includes(tokens[at])){const op=tokens[at++],next=product();value=checked(op==='+'?value+next:value-next);}return value;}
    function product(){let value=unary();while(['*','/'].includes(tokens[at])){const op=tokens[at++],next=unary();if(op==='/'&&next===0)throw new Error();value=checked(op==='*'?value*next:value/next);}return value;}
    function unary(){if(++depth>24)throw new Error();let value;if(tokens[at]==='+'||tokens[at]==='-'){const op=tokens[at++];value=unary()*(op==='-'?-1:1);}else value=power();depth--;return value;}
    function power(){let value=atom();if(tokens[at]==='^'){at++;const exponent=unary();if(!Number.isInteger(exponent)||Math.abs(exponent)>12)throw new Error();value=checked(value**exponent);}return value;}
    function atom(){const token=tokens[at++];if(token==='('){const value=expression();if(tokens[at++]!==')')throw new Error();return value;}if(token?.toLowerCase()==='sqrt'){if(tokens[at++]!=='(')throw new Error();const value=expression();if(tokens[at++]!==')'||value<0)throw new Error();return Math.sqrt(value);}if(!token||!/^\d|^\.\d/.test(token))throw new Error();return checked(Number(token));}
    try{const value=expression();return at===tokens.length&&Number.isFinite(value)&&Math.abs(value)<=10000?value:null;}catch{return null;}
  }
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const source=Object.fromEntries(Object.entries(spec.source||{}).map(([name,p])=>[name,Array.isArray(p)&&p.length===2?p.map(previewNumber):[]]));
    if(!['A','B','C'].every(name=>source[name]?.length===2&&source[name].every(value=>value!==null))) {container.textContent='Не удалось открыть исходный треугольник.';return ()=>{};}
    const wrapper=document.createElement('section');wrapper.className='triangle-construction';
    const heading=document.createElement('h3');heading.textContent='Твой чертёж на исходном треугольнике';wrapper.append(heading);
    const explanation=document.createElement('p');explanation.className='mathlab__result';explanation.textContent='Синий — исходный треугольник, зелёный — только введённые тобой точки и линии. Координаты с корнями вводи как sqrt(3)/2; рисунок приближён, ответ сохраняется точно. Пустые и неверные поля не заменяются правильными координатами.';wrapper.append(window.ReplayInputHelp?.prepare(explanation,'Введи координаты построения; синий — условие, зелёный — твой ввод.')||explanation);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 420');svg.setAttribute('role','img');wrapper.append(svg);
    const details=document.createElement('details');details.className='mathlab__alternative';const summary=document.createElement('summary');summary.textContent='Исходные и твои точные координаты';const table=document.createElement('table');table.className='data-table';details.append(summary,table);wrapper.append(details);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise?.mount(form,{...spec,kind:'function'},answer)||(()=>{});const controls=form.children[0];let disposed=false;
    function draw() {
      if(disposed||controls?.disabled)return;
      let values;try{values=JSON.parse(answer.value);}catch{values={};}
      if(!values||typeof values!=='object'||Array.isArray(values))values={};
      const entered={};
      (spec.fields||[]).filter(field=>field.kind==='number'&&field.key.startsWith('x')).forEach(field=>{const name=field.key.slice(1),x=previewNumber(values[field.key]),y=previewNumber(values['y'+name]);if(x!==null&&y!==null)entered[name]=[x,y];});
      const all=[...Object.values(source),...Object.values(entered)],xs=all.map(p=>p[0]),ys=all.map(p=>p[1]);const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);const scale=Math.min(460/Math.max(2,xmax-xmin),290/Math.max(2,ymax-ymin));const cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
      const screen=p=>[300+(p[0]-cx)*scale,195-(p[1]-cy)*scale];svg.replaceChildren();
      function node(tag,attrs,text){const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=text;svg.append(child);return child;}
      function line(a,b,color,infinite,attribute){
        let p=screen(a),q=screen(b);const d=[q[0]-p[0],q[1]-p[1]];if(Math.hypot(...d)<1e-9)return;
        if(infinite){
          let low=-Infinity,high=Infinity;
          [[35,565],[25,365]].forEach(([min,max],axis)=>{
            if(Math.abs(d[axis])>1e-10){const ts=[(min-p[axis])/d[axis],(max-p[axis])/d[axis]].sort((a,b)=>a-b);low=Math.max(low,ts[0]);high=Math.min(high,ts[1]);}
          });
          q=[p[0]+high*d[0],p[1]+high*d[1]];p=[p[0]+low*d[0],p[1]+low*d[1]];
        }
        node('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:color,'stroke-width':attribute==='data-construction-source'?2:2.5,'stroke-dasharray':attribute==='data-construction-extension'?'5 5':'none',[attribute]:'true'});}
      if(['altitude','all_altitudes'].includes(spec.construction)) [['B','C'],...(spec.construction==='all_altitudes'?[['C','A'],['A','B']]:[])].forEach(([a,b])=>line(source[a],source[b],'#bac1ba',true,'data-construction-extension'));
      [['A','B'],['B','C'],['C','A']].forEach(([a,b])=>line(source[a],source[b],'#315d78',false,'data-construction-source'));
      const endpoint=entry=>entry?.fixed?source[entry.fixed]:entry&&entered[entry.x?.slice(1)];
      (spec.drawn||[]).forEach(path=>{const a=endpoint(path.from),b=endpoint(path.to);if(a&&b)line(a,b,'#466a52',path.infinite===true,'data-construction-student');});
      const labels=new Map();[...Object.entries(source).map(([name,p])=>[name,p,false]),...Object.entries(entered).map(([name,p])=>[name,p,true])].forEach(([name,p,student])=>{
        const at=screen(p),key=JSON.stringify(at),offset=labels.get(key)||0;labels.set(key,offset+1);node('circle',{cx:at[0],cy:at[1],r:student?4:3,fill:student?'#466a52':'#315d78',[student?'data-construction-point':'data-source-point']:name});node('text',{x:at[0]+7,y:at[1]-7+offset*15,'font-size':12},name);
      });
      const head=document.createElement('thead'),header=document.createElement('tr');['Точка','Точный x','Точный y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;header.append(th);});head.append(header);
      const body=document.createElement('tbody');const rows=[...Object.entries(spec.source).map(([name,p])=>[name,...p])];(spec.fields||[]).filter(field=>field.kind==='number'&&field.key.startsWith('x')).forEach(field=>{const name=field.key.slice(1);rows.push([name,values['x'+name]||'Не задано',values['y'+name]||'Не задано']);});
      rows.forEach(row=>{const tr=document.createElement('tr');row.forEach((text,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=String(text);tr.append(cell);});body.append(tr);});table.replaceChildren(head,body);
      svg.setAttribute('aria-label','Исходный треугольник A,B,C. Твои введённые точки: '+(Object.entries(entered).map(([name,p])=>name+'('+p.map(fmt).join(';')+')').join(', ')||'не заданы')+'. Точные координаты доступны в таблице.');
    }
    answer.addEventListener('input',draw);draw();
    return ()=>{disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayTriangleConstruction={mount,previewNumber};
})();
