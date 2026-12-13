(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  let serial=0;
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:3}).format(Math.abs(value)<1e-10?0:value);
  function geometry(spec) {
    const n=spec.n,angle=spec.rotationDegrees*Math.PI/180;
    const vertices=Array.from({length:n},(_,i)=>[spec.cx+spec.radius*Math.cos(angle+2*Math.PI*i/n),spec.cy+spec.radius*Math.sin(angle+2*Math.PI*i/n)]);
    return Object.fromEntries([...vertices.map((p,i)=>['V'+i,p]),...vertices.map((p,i)=>['M'+i,p.map((value,axis)=>(value+vertices[(i+1)%n][axis])/2)])]);
  }
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(!Number.isInteger(spec?.n)||spec.n<3||spec.n>10||!['cx','cy','radius','rotationDegrees'].every(key=>typeof spec[key]==='number'&&Number.isFinite(spec[key])&&Math.abs(spec[key])<=1e6)||spec.radius<=0) {
      container.textContent='Не удалось открыть многоугольник.';return ()=>{};
    }
    const id='symmetry-'+(++serial),n=spec.n,points=geometry(spec),names=Object.keys(points);
    let axes=[],turns=[],central='',disposed=false;
    if(answer.value) {
      try {
        const saved=JSON.parse(answer.value);
        if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&Object.keys(saved).sort().join(',')==='axes,central,turns'&&Array.isArray(saved.axes)&&saved.axes.length<=n&&saved.axes.every(axis=>Array.isArray(axis)&&axis.length===2&&axis.every(value=>typeof value==='string'))&&Array.isArray(saved.turns)&&saved.turns.length<n&&saved.turns.every(value=>typeof value==='string')&&typeof saved.central==='string') {
          axes=saved.axes.map(axis=>axis.map(name=>names.includes(name)?name:''));
          turns=saved.turns.filter(k=>Array.from({length:n-1},(_,i)=>String(i+1)).includes(k));
          central=['yes','no'].includes(saved.central)?saved.central:'';
        }
      } catch { /* Broken saved data remains visibly unanswered. */ }
    }
    const fieldset=document.createElement('fieldset');fieldset.className='function-exercise symmetry-exercise';
    const legend=document.createElement('legend');legend.textContent='Все симметрии многоугольника';fieldset.append(legend);
    const help=document.createElement('p');help.className='mathlab__result';help.textContent='Добавь каждую ось двумя разными метками. V — вершины, M — середины сторон; выбранные прямые показаны пунктиром. Повороты отметь по номерам k: угол равен 360°·k/n. Рисунок показывает твой выбор и не подтверждает его правильность.';fieldset.append(window.ReplayInputHelp?.prepare(help,'Отметь оси и повороты: V — вершины, M — середины сторон.')||help);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 440');svg.setAttribute('role','img');svg.setAttribute('aria-label','Правильный многоугольник с метками вершин и середин; твои выбранные оси.');fieldset.append(svg);
    const axisTitle=document.createElement('h3');axisTitle.textContent='Твои оси';fieldset.append(axisTitle);
    const axisRows=document.createElement('div');axisRows.className='function-fields';fieldset.append(axisRows);
    const add=document.createElement('button');add.type='button';add.className='btn plain compact';add.textContent='Добавить ось';add.setAttribute('data-symmetry-add','true');fieldset.append(add);
    const turnGroup=document.createElement('fieldset');const turnLegend=document.createElement('legend');turnLegend.textContent='Все нетождественные повороты вокруг O';turnGroup.append(turnLegend);
    const turnInputs=[];
    for(let k=1;k<n;k++) {
      const label=document.createElement('label');label.className='field';const input=document.createElement('input');input.type='checkbox';input.value=String(k);input.checked=turns.includes(String(k));input.setAttribute('data-symmetry-turn',String(k));
      label.append(input);const text=document.createElement('span');text.textContent='k='+k+'; угол '+fmt(360*k/n)+'°';label.append(text);turnGroup.append(label);turnInputs.push(input);
    }
    fieldset.append(turnGroup);
    const centerLabel=document.createElement('label');centerLabel.htmlFor=id+'-central';centerLabel.textContent='Является ли O центром симметрии?';
    const centralInput=document.createElement('select');centralInput.id=centerLabel.htmlFor;centralInput.className='field';centralInput.required=true;centralInput.setAttribute('data-graph-parameter','central');
    [['','Выбери ответ'],['yes','Да'],['no','Нет']].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;centralInput.append(option);});centralInput.value=central;fieldset.append(centerLabel,centralInput);
    const details=document.createElement('details');details.className='mathlab__alternative';const summary=document.createElement('summary');summary.textContent='Метки и координаты (приближённо)';
    const table=document.createElement('table');table.className='data-table';const head=document.createElement('thead'),headrow=document.createElement('tr');['Метка','x','y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;headrow.append(th);});head.append(headrow);
    const body=document.createElement('tbody');Object.entries(points).forEach(([name,p])=>{const row=document.createElement('tr');[name,...p.map(fmt)].forEach((text,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=text;row.append(cell);});body.append(row);});table.append(head,body);details.append(summary,table);fieldset.append(details);
    const alternative=document.createElement('p');alternative.className='mathlab__result';alternative.setAttribute('role','status');fieldset.append(alternative);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить ввод';reset.setAttribute('data-symmetry-reset','true');fieldset.append(reset);
    container.replaceChildren(fieldset);
    const listeners=[];let rowListeners=[];
    const listen=(node,event,fn,rows=false)=>{node.addEventListener(event,fn);(rows?rowListeners:listeners).push([node,event,fn]);};
    const active=()=>!disposed&&!fieldset.disabled;
    function draw() {
      svg.replaceChildren();
      const project=p=>[300+160*(p[0]-spec.cx)/spec.radius,215-160*(p[1]-spec.cy)/spec.radius];
      function node(tag,attrs,text) {const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=text;svg.append(child);return child;}
      node('polygon',{points:Array.from({length:n},(_,i)=>project(points['V'+i]).join(',')).join(' '),fill:'rgba(49,93,120,.05)',stroke:'#315d78','stroke-width':2,'data-symmetry-polygon':'true'});
      axes.forEach((axis,index)=>{
        if(!points[axis[0]]||!points[axis[1]]||axis[0]===axis[1])return;
        const p=project(points[axis[0]]),q=project(points[axis[1]]),delta=[q[0]-p[0],q[1]-p[1]];
        let low=-Infinity,high=Infinity;
        [[50,550],[25,405]].forEach(([min,max],a)=>{if(Math.abs(delta[a])>1e-12){const values=[(min-p[a])/delta[a],(max-p[a])/delta[a]].sort((a,b)=>a-b);low=Math.max(low,values[0]);high=Math.min(high,values[1]);}});
        if(Number.isFinite(low)&&Number.isFinite(high)&&low<high)node('line',{x1:p[0]+low*delta[0],y1:p[1]+low*delta[1],x2:p[0]+high*delta[0],y2:p[1]+high*delta[1],stroke:'#466a52','stroke-width':2,'stroke-dasharray':'6 4','data-symmetry-axis':index});
      });
      for(const [name,p] of Object.entries(points)) {
        const at=project(p),vertex=name[0]==='V',factor=vertex?1.14:.86;
        node('circle',{cx:at[0],cy:at[1],r:vertex?4:3,fill:vertex?'#315d78':'#fff',stroke:'#315d78','data-symmetry-landmark':name});
        node('text',{x:300+(at[0]-300)*factor,y:215+(at[1]-215)*factor+4,'text-anchor':'middle','font-size':12},name);
      }
      node('circle',{cx:300,cy:215,r:3,fill:'#555'});node('text',{x:307,y:211},'O');
      const text=axes.map(axis=>axis.every(name=>points[name])?axis.join('—'):'Незавершённая ось').join(', ');
      alternative.textContent='Твои оси: '+(text||'не заданы')+'. Номера поворотов k: '+(turns.join(', ')||'не выбраны')+'.';
      svg.setAttribute('aria-label','Правильный '+n+'-угольник; V — вершины, M — середины сторон. '+alternative.textContent);
    }
    function update(emit) {
      answer.value=JSON.stringify({axes:axes.map(axis=>[...axis]),turns:[...turns],central});add.disabled=axes.length>=n;draw();
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function renderRows() {
      rowListeners.forEach(([node,event,fn])=>node.removeEventListener(event,fn));rowListeners=[];axisRows.replaceChildren();
      axes.forEach((axis,index)=>{
        const row=document.createElement('div');row.className='function-field';
        for(let endpoint=0;endpoint<2;endpoint++) {
          const label=document.createElement('label');label.textContent='Ось '+(index+1)+', точка '+(endpoint+1);const select=document.createElement('select');select.className='field';select.required=true;select.setAttribute('aria-label',label.textContent);select.setAttribute('data-symmetry-axis-input',index+':'+endpoint);select.setAttribute('data-graph-parameter','axis'+index+'-'+endpoint);
          const blank=document.createElement('option');blank.value='';blank.textContent='Выбери метку';select.append(blank);
          names.forEach(name=>{const option=document.createElement('option');option.value=name;option.textContent=name;select.append(option);});select.value=axis[endpoint];label.append(select);row.append(label);
          listen(select,'change',()=>{if(!active())return;axes[index][endpoint]=select.value;update(true);},true);
        }
        const remove=document.createElement('button');remove.type='button';remove.className='btn plain compact';remove.textContent='Удалить ось '+(index+1);remove.setAttribute('data-symmetry-remove',index);row.append(remove);
        listen(remove,'click',()=>{if(!active())return;axes.splice(index,1);renderRows();update(true);},true);axisRows.append(row);
      });
    }
    listen(add,'click',()=>{if(!active()||axes.length>=n)return;axes.push(['','']);renderRows();update(true);});
    turnInputs.forEach(input=>listen(input,'change',()=>{if(!active())return;turns=turnInputs.filter(control=>control.checked).map(control=>control.value);update(true);}));
    listen(centralInput,'change',()=>{if(!active())return;central=centralInput.value;update(true);});
    listen(reset,'click',()=>{if(!active())return;axes=[];turns=[];central='';centralInput.value='';turnInputs.forEach(input=>{input.checked=false;});renderRows();update(true);});
    renderRows();update(false);
    return ()=>{if(disposed)return;disposed=true;[...listeners,...rowListeners].forEach(([node,event,fn])=>node.removeEventListener(event,fn));};
  }
  window.ReplaySymmetryExercise={mount,geometry};
})();
