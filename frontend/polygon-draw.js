(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',letters='ABCDEFG';let sequence=0;
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const n=spec?.n,numeric=window.ReplayFunctionExercise?.previewNumber;
    const anchor=Array.isArray(spec?.anchor)&&numeric?spec.anchor.map(numeric):[];
    if(spec?.kind!=='polygon_draw'||!Number.isInteger(n)||n<4||n>7||anchor.length!==2||anchor.some(value=>value===null)) {
      container.textContent='Не удалось открыть задание на собственный контур.';return ()=>{};
    }
    const id='polygon-draw-'+(++sequence),fieldset=document.createElement('fieldset');fieldset.className='function-exercise';
    const legend=document.createElement('legend');legend.textContent='Собственный контур';fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent='Введи все вершины самостоятельно, включая A('+spec.anchor.join('; ')+'). Порядок '+letters.slice(0,n).split('').join('→')+'→A задаёт черновой контур. Координаты в квадрате A±12. Затем отдельно отметь все стороны/звенья и диагонали. Рисунок показывает только твой ввод, ничего не классифицирует и не исправляет. Область не закрашивается: площадь самопересекающегося контура без соглашения о заполнении не определена.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,'A('+spec.anchor.join('; ')+'); координаты в квадрате A±12. Заполни вершины по порядку и отметь звенья.')||help);container.replaceChildren(fieldset);let disposed=false,saved=null;const handlers=[];
    const pairs=[];for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)pairs.push(letters[i]+letters[j]);
    if(typeof answer.value==='string'&&answer.value.length<=4096) {
      try {
        const raw=JSON.parse(answer.value);
        if(raw&&typeof raw==='object'&&!Array.isArray(raw)&&Object.keys(raw).sort().join(',')==='convexity,diagonals,isPolygon,sides,vertices'&&Array.isArray(raw.vertices)&&raw.vertices.length===n&&raw.vertices.every(row=>row&&typeof row==='object'&&!Array.isArray(row)&&Object.keys(row).sort().join(',')==='x,y'&&['x','y'].every(key=>typeof row[key]==='string'&&row[key].length<=80))&&['','yes','no'].includes(raw.isPolygon)&&['','convex','concave','not_polygon'].includes(raw.convexity)&&['sides','diagonals'].every(key=>Array.isArray(raw[key])&&raw[key].length<=21&&new Set(raw[key]).size===raw[key].length&&raw[key].every(pair=>pairs.includes(pair))))saved=raw;
      } catch { /* Invalid or unrelated drafts are not used as coordinates. */ }
    }
    function listen(element,type,handler){element.addEventListener(type,handler);handlers.push([element,type,handler]);}
    const controls=[];
    function number(name,axis) {
      const input=document.createElement('input');input.type='text';input.inputMode='text';input.maxLength=80;input.autocomplete='off';input.required=true;input.className='field';input.id=id+'-'+name+'-'+axis;
      input.setAttribute('data-polygon-coordinate',name+'.'+axis);input.setAttribute('aria-label','Твоя '+axis+'-координата вершины '+name);input.setAttribute('aria-describedby',help.id+' answer-error');input.placeholder='Число или дробь';input.value=saved?.vertices[letters.indexOf(name)]?.[axis]||'';
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);return input;
    }
    const coordinateTable=document.createElement('table');coordinateTable.className='data-table';
    const coordinateHead=document.createElement('thead'),header=document.createElement('tr');['Вершина','Твой x','Твой y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;header.append(th);});coordinateHead.append(header);
    const coordinateBody=document.createElement('tbody');
    for(let index=0;index<n;index++) {
      const name=letters[index],row=document.createElement('tr'),label=document.createElement('th');label.scope='row';label.textContent=name;row.append(label);
      const item={};for(const axis of ['x','y']){const cell=document.createElement('td'),input=number(name,axis);item[axis]=input;cell.append(input);row.append(cell);}controls.push(item);coordinateBody.append(row);
    }
    coordinateTable.append(coordinateHead,coordinateBody);fieldset.append(coordinateTable);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 600 500');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');fieldset.append(svg);
    const alternative=document.createElement('p');alternative.className='mathlab__result';alternative.setAttribute('aria-live','polite');fieldset.append(alternative);
    function select(key,label,options) {
      const wrapper=document.createElement('label'),title=document.createElement('span'),input=document.createElement('select');title.textContent=label;input.className='field';input.required=true;input.id=id+'-'+key;
      input.setAttribute('data-polygon-classification',key);input.setAttribute('aria-label',label);input.setAttribute('aria-describedby',help.id+' answer-error');
      [['','Выбери ответ'],...options].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});input.value=saved?.[key]||'';
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);wrapper.append(title,input);fieldset.append(wrapper);return input;
    }
    const isPolygon=select('isPolygon','Это простой многоугольник?',[['yes','Да'],['no','Нет']]);
    const convexity=select('convexity','Вид контура',[['convex','Выпуклый'],['concave','Невыпуклый простой'],['not_polygon','Не простой многоугольник']]);
    const pairTable=document.createElement('table');pairTable.className='data-table';const caption=document.createElement('caption');caption.textContent='Назови все стороны/звенья и диагонали; галочки независимы';pairTable.append(caption);
    const pairHead=document.createElement('thead'),pairHeader=document.createElement('tr');['Пара вершин','Сторона / звено','Диагональ многоугольника'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;pairHeader.append(th);});pairHead.append(pairHeader);
    const pairBody=document.createElement('tbody'),checks={sides:new Map(),diagonals:new Map()};
    pairs.forEach(pair=>{
      const row=document.createElement('tr'),title=document.createElement('th');title.scope='row';title.textContent=pair;row.append(title);
      for(const role of ['sides','diagonals']) {
        const cell=document.createElement('td'),checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=saved?.[role]?.includes(pair)||false;
        checkbox.setAttribute('data-polygon-pair',pair);checkbox.setAttribute('data-polygon-role',role);checkbox.setAttribute('aria-label',pair+' — '+(role==='sides'?'сторона или звено':'диагональ'));checkbox.setAttribute('aria-describedby',help.id+' answer-error');
        const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(checkbox,'change',change);checks[role].set(pair,checkbox);cell.append(checkbox);row.append(cell);
      }pairBody.append(row);
    });pairTable.append(pairHead,pairBody);fieldset.append(pairTable);
    const reset=document.createElement('button');reset.type='button';reset.className='button button--ghost';reset.textContent='Очистить собственный контур и все отметки';fieldset.append(reset);
    function draw(values) {
      svg.replaceChildren();const scale=400/24,screen=p=>[300+(p[0]-anchor[0])*scale,235-(p[1]-anchor[1])*scale];
      function node(tag,attributes,text){const element=document.createElementNS(NS,tag);Object.entries(attributes).forEach(([key,value])=>element.setAttribute(key,String(value)));if(text!==undefined)element.textContent=text;svg.append(element);return element;}
      node('rect',{x:100,y:35,width:400,height:400,fill:'none',stroke:'#c4c9bf','stroke-width':1,'data-polygon-bounds':'source'});
      node('circle',{cx:300,cy:235,r:4,fill:'none',stroke:'#777','data-polygon-anchor':'source'});node('text',{x:307,y:230},'A исходная');
      const points=values.vertices.map(row=>[numeric(row.x),numeric(row.y)]),valid=p=>p.every(value=>value!==null)&&Math.abs(p[0]-anchor[0])<=12&&Math.abs(p[1]-anchor[1])<=12;
      function line(i,j,attributes){if(!valid(points[i])||!valid(points[j]))return;const a=screen(points[i]),b=screen(points[j]);node('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],...attributes});}
      for(let index=0;index<n;index++)line(index,(index+1)%n,{stroke:'#9ca8af','stroke-width':1.5,'data-polygon-contour':'student'});
      values.sides.forEach(pair=>line(letters.indexOf(pair[0]),letters.indexOf(pair[1]),{stroke:'#466a52','stroke-width':3,'data-polygon-side':pair}));
      values.diagonals.forEach(pair=>line(letters.indexOf(pair[0]),letters.indexOf(pair[1]),{stroke:'#a16b3c','stroke-width':2,'stroke-dasharray':'6 4','data-polygon-diagonal':pair}));
      points.forEach((point,index)=>{if(!valid(point))return;const at=screen(point);node('circle',{cx:at[0],cy:at[1],r:4,fill:'#315d78','data-polygon-vertex':letters[index]});node('text',{x:at[0]+7,y:at[1]+15},letters[index]);});
      alternative.textContent='Твои вершины: '+values.vertices.map((row,index)=>letters[index]+'('+(row.x||'не задано')+'; '+(row.y||'не задано')+')').join(', ')+'. Отмеченные стороны/звенья: '+(values.sides.join(', ')||'нет')+'. Диагонали: '+(values.diagonals.join(', ')||'нет')+'. Выходящие за квадрат точки не показаны, но их точные строки сохраняются. Правильность проверяется после отправки.';
      svg.setAttribute('aria-label',alternative.textContent);
    }
    function update(emit) {
      const values={vertices:controls.map(row=>({x:row.x.value,y:row.y.value})),isPolygon:isPolygon.value,convexity:convexity.value,sides:[...checks.sides].filter(([,input])=>input.checked).map(([pair])=>pair),diagonals:[...checks.diagonals].filter(([,input])=>input.checked).map(([pair])=>pair)};
      answer.value=JSON.stringify(values);draw(values);if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;controls.forEach(row=>{row.x.value='';row.y.value='';});isPolygon.value='';convexity.value='';Object.values(checks).forEach(map=>map.forEach(input=>{input.checked=false;}));update(true);});
    update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([element,type,handler])=>element.removeEventListener(type,handler));};
  }
  window.ReplayPolygonDraw=Object.freeze({mount});
})();
