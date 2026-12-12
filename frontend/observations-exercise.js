(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  let sequence=0;
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(Math.abs(value)<1e-10?0:value);
  const element=(tag,text,className)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(className)node.className=className;return node;};
  function drawDiagram(container,spec) {
    const diagram=spec.statisticsDiagram;
    if(!diagram||!['table','polygon','histogram'].includes(diagram.kind))return;
    const source=element('section',undefined,'statistics-condition');source.append(element('h3','Данные условия'));
    if(diagram.kind!=='table') {
      const points=Array.isArray(diagram.points)?diagram.points.filter(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&p[1]>=0).slice(0,30).sort((a,b)=>a[0]-b[0]):[];
      const bins=Array.isArray(diagram.bins)?diagram.bins.filter(bin=>bin&&[bin.left,bin.right,bin.height].every(Number.isFinite)&&bin.left<bin.right&&bin.height>=0).slice(0,30):[];
      const xs=diagram.kind==='polygon'?points.map(p=>p[0]):bins.flatMap(bin=>[bin.left,bin.right]);
      const ys=diagram.kind==='polygon'?points.map(p=>p[1]):bins.map(bin=>bin.height);
      if(xs.length) {
        const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 560 320');svg.setAttribute('role','img');
        svg.setAttribute('aria-label',(diagram.kind==='polygon'?'Заданный полигон частот.':'Заданная гистограмма: частоты равны площадям столбцов.')+' Точные данные представлены в таблице условия.');
        const xmin=Math.min(...xs),xmax=Math.max(...xs),max=Math.max(1,...ys),top=max*1.15;
        const x=value=>60+(value-xmin)/(xmax-xmin||1)*460,y=value=>260-value/top*220;
        function node(tag,attrs,text) {const child=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>child.setAttribute(key,String(value)));if(text!==undefined)child.textContent=text;svg.append(child);return child;}
        for(let k=0;k<=4;k++) {
          const value=max*k/4;node('line',{x1:60,x2:520,y1:y(value),y2:y(value),stroke:'#d9dbd4'});node('text',{x:52,y:y(value)+4,'text-anchor':'end','font-size':11},fmt(value));
        }
        node('line',{x1:60,x2:520,y1:260,y2:260,stroke:'#666'});node('line',{x1:60,x2:60,y1:35,y2:260,stroke:'#666'});
        node('text',{x:60,y:19,'font-size':12},diagram.yLabel||'Частота');node('text',{x:290,y:309,'text-anchor':'middle','font-size':12},diagram.xLabel||'Значение признака');
        [...new Set(xs)].forEach(value=>node('text',{x:x(value),y:279,'text-anchor':'middle','font-size':11},fmt(value)));
        if(diagram.kind==='polygon') {
          points.forEach((p,index)=>{
            if(index)node('line',{x1:x(points[index-1][0]),y1:y(points[index-1][1]),x2:x(p[0]),y2:y(p[1]),stroke:'#315d78','stroke-width':2.5,'data-statistics-segment':'true'});
            node('circle',{cx:x(p[0]),cy:y(p[1]),r:4,fill:'#315d78','data-statistics-point':index});
            node('text',{x:x(p[0]),y:y(p[1])-9,'text-anchor':'middle','font-size':11},'('+fmt(p[0])+';'+fmt(p[1])+')');
          });
        } else bins.forEach((bin,index)=>{
          node('rect',{x:x(bin.left),y:y(bin.height),width:x(bin.right)-x(bin.left),height:260-y(bin.height),fill:'rgba(49,93,120,.12)',stroke:'#315d78','stroke-width':2,'data-statistics-bin':index});
          node('text',{x:x((bin.left+bin.right)/2),y:y(bin.height)-8,'text-anchor':'middle','font-size':11},fmt(bin.height));
        });source.append(svg);
      }
    }
    if(Array.isArray(diagram.headers)&&diagram.headers.length<=8&&Array.isArray(diagram.rows)&&diagram.rows.length<=40) {
      const table=element('table',undefined,'data-table'),caption=element('caption','Точные исходные данные');table.append(caption);
      const head=element('thead'),row=element('tr');diagram.headers.forEach(text=>{const th=element('th',String(text));th.scope='col';row.append(th);});head.append(row);
      const body=element('tbody');diagram.rows.forEach(values=>{if(!Array.isArray(values))return;const tr=element('tr');values.slice(0,diagram.headers.length).forEach((text,index)=>{const cell=element(index?'td':'th',String(text));if(!index)cell.scope='row';tr.append(cell);});body.append(tr);});table.append(head,body);source.append(table);
    }
    container.append(source);
  }
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    if(spec?.kind==='function'&&spec.statisticsDiagram) {
      const wrapper=element('section',undefined,'statistics-exercise'),form=element('div');drawDiagram(wrapper,spec);wrapper.append(form);container.replaceChildren(wrapper);
      return window.ReplayFunctionExercise?.mount(form,spec,answer)||(()=>{});
    }
    if(spec?.kind!=='observations') {container.textContent='Не удалось открыть наблюдения.';return ()=>{};}
    const min=Number.isInteger(spec.minObservations)?Math.max(1,spec.minObservations):6;
    const max=Number.isInteger(spec.maxObservations)?Math.min(24,spec.maxObservations):24;
    const maxVariants=Number.isInteger(spec.maxVariants)?Math.min(8,spec.maxVariants):8;
    let topic='',method='',values=Array(min).fill(''),rows=[{value:'',count:'',relative:''}],total='',disposed=false;
    if(answer.value) {
      try {
        const saved=JSON.parse(answer.value);
        if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&Object.keys(saved).sort().join(',')==='method,table,topic,total,values'&&typeof saved.topic==='string'&&saved.topic.length<=80&&typeof saved.method==='string'&&saved.method.length<=200&&typeof saved.total==='string'&&saved.total.length<=24&&Array.isArray(saved.values)&&saved.values.length<=max&&saved.values.every(value=>typeof value==='string'&&value.length<=24)&&Array.isArray(saved.table)&&saved.table.length<=maxVariants&&saved.table.every(row=>row&&typeof row==='object'&&!Array.isArray(row)&&Object.keys(row).sort().join(',')==='count,relative,value'&&Object.values(row).every(value=>typeof value==='string'&&value.length<=24))) {
          topic=saved.topic;method=saved.method;values=[...saved.values];rows=saved.table.map(row=>({...row}));total=saved.total;
        }
      } catch { /* Restore no fabricated default data from broken drafts. */ }
    }
    const id='observations-'+(++sequence),fieldset=element('fieldset',undefined,'function-exercise observations-exercise');fieldset.append(element('legend','Твои собственные наблюдения'));
    const help=element('p','Выбери неперсональную тему и единый способ измерения. Сначала запиши все наблюдения, включая повторы, затем самостоятельно составь таблицу. Частоты, доли и объём не подставляются автоматически. Система проверяет согласованность; реальное происхождение данных из чисел не устанавливается.','mathlab__result');
    fieldset.append(window.ReplayInputHelp?.prepare(help,'Выбери тему без личных данных, запиши наблюдения и составь таблицу.')||help);
    const topicInput=element('input',undefined,'field');topicInput.type='text';topicInput.value=topic;topicInput.maxLength=80;topicInput.required=true;topicInput.id=id+'-topic';topicInput.setAttribute('data-observations-field','topic');topicInput.setAttribute('data-graph-parameter','topic');
    const topicLabel=element('label','Тема и единицы измерения');topicLabel.htmlFor=topicInput.id;fieldset.append(topicLabel,topicInput);
    const methodInput=element('textarea',undefined,'field');methodInput.value=method;methodInput.maxLength=200;methodInput.required=true;methodInput.id=id+'-method';methodInput.setAttribute('data-observations-field','method');
    const methodLabel=element('label','Метод: объекты, их отбор и одинаковый способ измерения');methodLabel.htmlFor=methodInput.id;fieldset.append(methodLabel,methodInput);
    fieldset.append(element('h3','Исходные наблюдения'));
    const valueTable=element('table',undefined,'data-table');fieldset.append(valueTable);
    const addValue=element('button','Добавить наблюдение','btn plain compact');addValue.type='button';addValue.setAttribute('data-observations-add','value');fieldset.append(addValue);
    fieldset.append(element('h3','Полная частотная таблица'));
    const frequencyTable=element('table',undefined,'data-table');fieldset.append(frequencyTable);
    const addRow=element('button','Добавить строку варианта','btn plain compact');addRow.type='button';addRow.setAttribute('data-observations-add','row');fieldset.append(addRow);
    const totalInput=element('input',undefined,'field');totalInput.type='text';totalInput.value=total;totalInput.maxLength=24;totalInput.required=true;totalInput.id=id+'-total';totalInput.setAttribute('data-observations-field','total');
    const totalLabel=element('label','Объём N — введи самостоятельно');totalLabel.htmlFor=totalInput.id;fieldset.append(totalLabel,totalInput);
    const status=element('p',undefined,'field-error');status.setAttribute('role','status');fieldset.append(status);
    const reset=element('button','Сбросить ввод','btn plain compact');reset.type='button';reset.setAttribute('data-observations-reset','true');fieldset.append(reset);container.replaceChildren(fieldset);
    const listeners=[];let dynamic=[];
    const listen=(node,event,fn,changing=false)=>{node.addEventListener(event,fn);(changing?dynamic:listeners).push([node,event,fn]);};
    const active=()=>!disposed&&!fieldset.disabled;
    function update(emit) {
      answer.value=JSON.stringify({topic,method,values:[...values],table:rows.map(row=>({...row})),total});
      status.hidden=answer.value.length<=2048;status.textContent=status.hidden?'':'Сократи запись: общий предел 2048 знаков.';
      addValue.disabled=values.length>=max;addRow.disabled=rows.length>=maxVariants;
      if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function textInput(value,label,change,attribute) {
      const input=element('input',undefined,'field');input.type='text';input.inputMode='text';input.value=value;input.required=true;input.maxLength=24;input.setAttribute('aria-label',label);input.setAttribute(attribute[0],attribute[1]);
      listen(input,'input',()=>{if(!active())return;change(input.value);update(true);},true);return input;
    }
    function renderTables() {
      dynamic.forEach(([node,event,fn])=>node.removeEventListener(event,fn));dynamic=[];
      function header(labels) {const head=element('thead'),row=element('tr');labels.forEach(text=>{const th=element('th',text);th.scope='col';row.append(th);});head.append(row);return head;}
      const valueBody=element('tbody');values.forEach((value,index)=>{
        const tr=element('tr'),th=element('th',String(index+1));th.scope='row';const td=element('td');td.append(textInput(value,'Наблюдение '+(index+1),value=>{values[index]=value;},['data-observation-value',String(index)]));
        const action=element('td'),remove=element('button','Удалить '+(index+1),'btn plain compact');remove.type='button';remove.setAttribute('data-observation-delete',String(index));
        listen(remove,'click',()=>{if(!active())return;values.splice(index,1);renderTables();update(true);},true);action.append(remove);tr.append(th,td,action);valueBody.append(tr);
      });valueTable.replaceChildren(header(['№','Значение наблюдения','Действие']),valueBody);
      const rowBody=element('tbody');rows.forEach((row,index)=>{
        const tr=element('tr');['value','count','relative'].forEach(key=>{const td=element('td');td.append(textInput(row[key],({value:'Вариант',count:'Абсолютная частота',relative:'Относительная частота'})[key]+' строки '+(index+1),value=>{rows[index][key]=value;},['data-frequency-input',index+':'+key]));tr.append(td);});
        const action=element('td'),remove=element('button','Удалить строку '+(index+1),'btn plain compact');remove.type='button';remove.setAttribute('data-frequency-delete',String(index));listen(remove,'click',()=>{if(!active())return;rows.splice(index,1);renderTables();update(true);},true);action.append(remove);tr.append(action);rowBody.append(tr);
      });frequencyTable.replaceChildren(header(['Вариант','Абсолютная частота','Точная доля','Действие']),rowBody);
    }
    listen(topicInput,'input',()=>{if(!active())return;topic=topicInput.value;update(true);});listen(methodInput,'input',()=>{if(!active())return;method=methodInput.value;update(true);});listen(totalInput,'input',()=>{if(!active())return;total=totalInput.value;update(true);});
    listen(addValue,'click',()=>{if(!active()||values.length>=max)return;values.push('');renderTables();update(true);});
    listen(addRow,'click',()=>{if(!active()||rows.length>=maxVariants)return;rows.push({value:'',count:'',relative:''});renderTables();update(true);});
    listen(reset,'click',()=>{if(!active())return;topic='';method='';total='';topicInput.value='';methodInput.value='';totalInput.value='';values=Array(min).fill('');rows=[{value:'',count:'',relative:''}];renderTables();update(true);});
    renderTables();update(false);
    return ()=>{if(disposed)return;disposed=true;[...listeners,...dynamic].forEach(([node,event,fn])=>node.removeEventListener(event,fn));};
  }
  window.ReplayObservationsExercise={mount,drawDiagram};
})();
