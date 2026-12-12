(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',modes=new Set(['midpoint','perp_bisector','perp_on','perp_off','copy_angle','angle_bisector','triangle_sss','triangle_sas','triangle_asa','divide_segment','proportional_length','angle_sine','angle_cosine','angle_tangent','angle_cotangent','regular3','regular4','regular5','regular6','regular8']);
  const split=raw=>raw.split(/[;,\s]+/).filter(Boolean);
  const node=(tag,text)=>{const element=document.createElement(tag);if(text!==undefined)element.textContent=text;return element;};
  const kind=operation=>operation==='intersection'?'point':operation;
  function mount(container,spec,answer) {
    if(!container||!answer)return ()=>{};
    const number=window.ReplayTriangleConstruction?.previewNumber,mode=spec?.given?.mode;
    const source=Object.fromEntries(Object.entries(spec?.source||{}).map(([name,p])=>[name,Array.isArray(p)&&p.length===2&&number?p.map(number):[]]));
    if(spec?.kind!=='compass_construction'||!modes.has(mode)||(mode==='regular5'?spec.numberDomain!=='pentagon':spec.numberDomain!==undefined)||!Object.keys(source).length||Object.values(source).some(p=>p.length!==2||p.some(value=>value===null))) {
      container.textContent='Не удалось открыть исходные объекты циркуля и линейки.';return ()=>{};
    }
    const triangle=mode.startsWith('triangle_'),polygon=mode.startsWith('regular'),division=mode==='divide_segment',multiple=triangle||polygon||division;
    const finalKeys=triangle||polygon?['vertices','sides']:division?['points']:['midpoint','proportional_length'].includes(mode)?['point']:mode==='perp_bisector'?['line']:mode.startsWith('perp_')?['line','foot']:['line','point'];
    const emptyFinal=()=>Object.fromEntries(finalKeys.map(key=>[key,multiple?[]:'']));
    let state={steps:[],final:emptyFinal()},disposed=false;const handlers=[];
    function freeze(step){return Object.freeze({...step,refs:Object.freeze([...step.refs]),...(step.point?{point:Object.freeze([...step.point])}:{})});}
    if(typeof answer.value==='string'&&answer.value.length<=8192) {
      try {
        const saved=JSON.parse(answer.value);
        if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&Object.keys(saved).sort().join(',')==='final,steps'&&Array.isArray(saved.steps)&&saved.steps.length<=32&&saved.steps.every((step,index)=>step&&typeof step==='object'&&!Array.isArray(step)&&step.id==='s'+(index+1)&&['line','circle','intersection'].includes(step.op)&&Object.keys(step).sort().join(',')===(step.op==='intersection'?'id,op,point,refs':'id,op,refs')&&Array.isArray(step.refs)&&step.refs.length===(step.op==='circle'?3:2)&&step.refs.every(ref=>typeof ref==='string'&&ref.length<=32)&&(step.op!=='intersection'||Array.isArray(step.point)&&step.point.length===2&&step.point.every(value=>typeof value==='string'&&value.length<=120)))&&saved.final&&typeof saved.final==='object'&&!Array.isArray(saved.final)&&Object.keys(saved.final).sort().join(',')===[...finalKeys].sort().join(',')&&finalKeys.every(key=>multiple?Array.isArray(saved.final[key])&&saved.final[key].length<=64&&saved.final[key].every(value=>typeof value==='string'&&value.length<=32):typeof saved.final[key]==='string'&&saved.final[key].length<=32))state={steps:saved.steps.map(freeze),final:saved.final};
      } catch { /* An unrelated draft never becomes an implicit free point. */ }
    }
    const fieldset=node('fieldset');fieldset.className='function-exercise';fieldset.append(node('legend','Собственные шаги циркуля и линейки'));
    const help=node('p','Синий — исходные точки и отрезки, зелёный — только созданные тобой объекты. Добавляй прямую по двум точкам, окружность по центру и двум концам переносимого радиуса, пересечение двух предыдущих кривых с собственными точными координатами. После добавления шаг неизменяем: отменяй только последний. Свободных точек нет. Нажми «Добавить объект», чтобы сохранить текущий шаг; незавершённая строка ещё не является построением. До32 шагов, до8192 знаков. Рисунок приближён; точную принадлежность и итог проверяет сервер. '+(mode==='regular5'?'Для пятиугольника разрешены sqrt(10+2*sqrt(5)) и sqrt(10-2*sqrt(5)), их рациональные масштабирования и точная арифметика. Другие вложенные корни не округляй.':'Несводимые вложенные корни не округляй: они вне текущего языка чисел.'));help.className='mathlab__result';fieldset.append(window.ReplayInputHelp?.prepare(help,'Создавай объекты по шагам и укажи итоговые ссылки.')||help);
    const details=node('details'),summary=node('summary','Все точные исходные координаты'),sourceTable=node('table');sourceTable.className='data-table';details.append(summary,sourceTable);
    for(const [name,p] of Object.entries(spec.source)){const row=node('tr');[name,...p].forEach((value,index)=>row.append(node(index?'td':'th',value)));sourceTable.append(row);}fieldset.append(details);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 640 440');svg.setAttribute('role','img');fieldset.append(svg);
    const available=node('p'),history=node('ol');available.className='mathlab__result';history.setAttribute('data-compass-history','true');fieldset.append(available,history);
    const editing=node('section');editing.append(node('h3','Создать следующий объект'));fieldset.append(editing);
    function listen(element,event,fn){element.addEventListener(event,fn);handlers.push([element,event,fn]);}
    const active=()=>!disposed&&!fieldset.disabled;
    function input(parent,label,key,maxLength=120){const wrapper=node('label'),caption=node('span',label),control=node('input');control.type='text';control.className='field';control.maxLength=maxLength;control.autocomplete='off';control.setAttribute('aria-label',label);control.setAttribute('data-compass-control',key);wrapper.append(caption,control);parent.append(wrapper);return control;}
    const opLabel=node('label'),opCaption=node('span','Операция'),operation=node('select');operation.className='field';operation.setAttribute('aria-label','Операция следующего объекта');operation.setAttribute('data-compass-control','operation');
    [['line','Прямая через две точки'],['circle','Окружность: центр и отрезок радиуса'],['intersection','Точка пересечения двух кривых']].forEach(([value,text])=>{const option=node('option',text);option.value=value;operation.append(option);});operation.value='line';opLabel.append(opCaption,operation);editing.append(opLabel);
    const refs=input(editing,'Предыдущие объекты через ;','refs',100),refHelp=node('p');refHelp.className='mathlab__result';editing.append(refHelp);
    const coordinates=node('div'),x=input(coordinates,'Точный x своей точки пересечения','x'),y=input(coordinates,'Точный y своей точки пересечения','y');editing.append(coordinates);
    const add=node('button','Добавить объект');add.type='button';add.className='btn primary compact';add.setAttribute('data-compass-add','true');editing.append(add);
    const undo=node('button','Отменить последний объект');undo.type='button';undo.className='btn plain compact';undo.setAttribute('data-compass-undo','true');editing.append(undo);
    const operationError=node('p');operationError.className='field-error';operationError.setAttribute('role','status');editing.append(operationError);
    const finalSection=node('section');finalSection.append(node('h3','Итоговые ссылки на твои объекты'));fieldset.append(finalSection);
    const finalLabels={line:'Итоговая построенная прямая',point:'Итоговая построенная точка',foot:'Основание: построенная точка пересечения',points:'Все '+(spec.given.n-1)+' точки деления через ; от A к B',vertices:polygon?'Все '+mode.slice(-1)+' вершины через ;, начиная с A':'Три вершины через ;, начиная с T',sides:polygon?'Все '+mode.slice(-1)+' прямые сторон через ; по циклу вершин':'Три прямые сторон через ; в порядке AB; BC; CA'};
    const finals={};for(const key of finalKeys){const control=input(finalSection,finalLabels[key],'final-'+key,110);control.required=true;control.setAttribute('data-compass-final',key);control.setAttribute('data-graph-parameter','compass-'+key);control.value=multiple?state.final[key].join('; '):state.final[key];finals[key]=control;listen(control,'input',()=>{if(!active())return;state.final[key]=multiple?split(control.value):control.value.trim();save(true);});}
    const rawStatus=node('p');rawStatus.className='field-error';rawStatus.setAttribute('role','status');fieldset.append(rawStatus);
    const reset=node('button','Сбросить собственное построение');reset.type='button';reset.className='btn plain compact';reset.setAttribute('data-compass-reset','true');fieldset.append(reset);container.replaceChildren(fieldset);
    function operationHelp(){coordinates.hidden=operation.value!=='intersection';refHelp.textContent=operation.value==='line'?'Две различные предыдущие точки: имя1; имя2.':operation.value==='circle'?'Три предыдущие точки: центр; начало отрезка радиуса; конец отрезка радиуса. Центр может совпасть с концом радиуса.':'Две предыдущие прямые/окружности: объект1; объект2. Затем самостоятельно введи точные x и y нужной ветви.';}
    function save(emit){answer.value=JSON.stringify(state);rawStatus.hidden=answer.value.length<=8192;rawStatus.textContent=rawStatus.hidden?'':'Сократи построение: общий предел8192 знака.';render();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    function render(){
      const types=new Map(Object.keys(source).map(name=>[name,'point']));state.steps.forEach(step=>types.set(step.id,kind(step.op)));
      available.textContent='Доступны: '+[...types].map(([name,type])=>name+' ('+({point:'точка',line:'прямая',circle:'окружность'})[type]+')').join(', ')+'. Следующий объект: s'+(state.steps.length+1)+'.';
      history.replaceChildren();state.steps.forEach(step=>{const row=node('li',step.id+' = '+step.op+'('+step.refs.join('; ')+')'+(step.point?' → ('+step.point.join('; ')+')':''));row.setAttribute('data-compass-step',step.id);history.append(row);});add.disabled=state.steps.length>=32;undo.disabled=!state.steps.length;draw();
    }
    function draw(){
      const objects=new Map(Object.entries(source).map(([name,p])=>[name,{type:'point',point:p,source:true}]));
      for(const step of state.steps){const parents=step.refs.map(ref=>objects.get(ref));if(parents.some(obj=>!obj))continue;
        if(step.op==='intersection'){const point=step.point.map(number);if(point.some(value=>value===null))continue;objects.set(step.id,{type:'point',point});}
        else if(parents.every(obj=>obj.type==='point')){
          if(step.op==='line'){const [p,q]=parents.map(obj=>obj.point);if(p[0]===q[0]&&p[1]===q[1])continue;objects.set(step.id,{type:'line',a:p[1]-q[1],b:q[0]-p[0],c:p[0]*q[1]-q[0]*p[1]});}
          else{const [center,p,q]=parents.map(obj=>obj.point),radius=Math.hypot(p[0]-q[0],p[1]-q[1]);if(radius>0&&Number.isFinite(radius))objects.set(step.id,{type:'circle',center,radius});}
        }
      }
      const points=[...objects.values()].filter(obj=>obj.type==='point').map(obj=>obj.point),xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);const cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2,scale=Math.min(500/Math.max(3,Math.max(...xs)-Math.min(...xs)),300/Math.max(3,Math.max(...ys)-Math.min(...ys)));const screen=p=>[320+(p[0]-cx)*scale,210-(p[1]-cy)*scale];svg.replaceChildren();
      function svgNode(tag,attrs,text){const element=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>element.setAttribute(key,String(value)));if(text!==undefined)element.textContent=text;svg.append(element);return element;}
      for(const [a,b] of spec.paths||[]){if(!source[a]||!source[b])continue;const p=screen(source[a]),q=screen(source[b]);svgNode('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:'#315d78','stroke-width':2,'data-compass-source-path':'true'});}
      const xmin=cx-285/scale,xmax=cx+285/scale,ymin=cy-185/scale,ymax=cy+185/scale;
      for(const [name,obj] of objects){if(obj.type==='line'){
          const candidates=[],push=(x,y)=>{if(Number.isFinite(x)&&Number.isFinite(y)&&x>=xmin-1e-8&&x<=xmax+1e-8&&y>=ymin-1e-8&&y<=ymax+1e-8&&!candidates.some(p=>Math.hypot(p[0]-x,p[1]-y)<1e-8))candidates.push([x,y]);};
          if(obj.b!==0){push(xmin,(-obj.c-obj.a*xmin)/obj.b);push(xmax,(-obj.c-obj.a*xmax)/obj.b);}if(obj.a!==0){push((-obj.c-obj.b*ymin)/obj.a,ymin);push((-obj.c-obj.b*ymax)/obj.a,ymax);}if(candidates.length<2)continue;
          const p=screen(candidates[0]),q=screen(candidates[1]);svgNode('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:'#466a52','stroke-width':1.6,'data-compass-own-line':name});svgNode('text',{x:p[0]+4,y:p[1]+13,'font-size':11},name);
        }else if(obj.type==='circle'){const p=screen(obj.center);svgNode('circle',{cx:p[0],cy:p[1],r:obj.radius*scale,fill:'none',stroke:'#6b8a70','stroke-width':1.3,'data-compass-own-circle':name});svgNode('text',{x:p[0]+obj.radius*scale,y:p[1],'font-size':11},name);}}
      for(const [name,obj] of objects){if(obj.type!=='point')continue;const p=screen(obj.point);svgNode('circle',{cx:p[0],cy:p[1],r:obj.source?3:4,fill:obj.source?'#315d78':'#466a52',[obj.source?'data-compass-source-point':'data-compass-own-point']:name});svgNode('text',{x:p[0]+6,y:p[1]-7,'font-size':12},name);}
      svg.setAttribute('aria-label','Синие исходные точки: '+Object.keys(source).join(', ')+'. Собственные шаги: '+(state.steps.map(step=>step.id+' '+step.op+' '+step.refs.join(', ')+(step.point?' координаты '+step.point.join('; '):'')).join('. ')||'пока нет')+'. Это только предпросмотр твоего ввода; сервер проверит точные уравнения.');
    }
    listen(operation,'change',()=>{if(active())operationHelp();});
    listen(add,'click',()=>{
      if(!active()||state.steps.length>=32)return;if(!['line','circle','intersection'].includes(operation.value)){operationError.textContent='Выбери разрешённую операцию.';return;}const used=split(refs.value),types=new Map(Object.keys(source).map(name=>[name,'point']));state.steps.forEach(step=>types.set(step.id,kind(step.op)));const needed=operation.value==='circle'?3:2;
      if(used.length!==needed||used.some(ref=>!types.has(ref))){operationError.textContent='Укажи '+needed+' предыдущих объекта через ;. Ссылки вперёд не разрешены.';return;}
      if(operation.value==='intersection'?used.some(ref=>!['line','circle'].includes(types.get(ref))):used.some(ref=>types.get(ref)!=='point')){operationError.textContent=operation.value==='intersection'?'Для пересечения нужны две предыдущие кривые.':'Для этой операции нужны предыдущие точки.';return;}
      if(operation.value==='intersection'&&(!x.value.trim()||!y.value.trim())){operationError.textContent='Введи обе собственные точные координаты пересечения.';return;}
      const step={id:'s'+(state.steps.length+1),op:operation.value,refs:used,...(operation.value==='intersection'?{point:[x.value,y.value]}:{})};state.steps.push(freeze(step));operationError.textContent='';refs.value='';x.value='';y.value='';save(true);
    });
    listen(undo,'click',()=>{if(!active()||!state.steps.length)return;state.steps.pop();operationError.textContent='Последний объект отменён. Итоговые ссылки не изменены автоматически; проверь их.';save(true);});
    listen(reset,'click',()=>{if(!active())return;state={steps:[],final:emptyFinal()};operation.value='line';refs.value='';x.value='';y.value='';Object.values(finals).forEach(control=>control.value='');operationError.textContent='';operationHelp();save(true);});
    operationHelp();save(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([element,event,fn])=>element.removeEventListener(event,fn));};
  }
  window.ReplayCompassConstruction=Object.freeze({mount});
})();
