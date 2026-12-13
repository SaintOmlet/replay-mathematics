(() => {
  'use strict';

  const NS='http://www.w3.org/2000/svg';
  const ink='#315d78';
  const fmt=value=>new Intl.NumberFormat('ru',{maximumFractionDigits:4}).format(Object.is(value,-0)?0:value);
  let sequence=0;

  // This parser is only for plotting the learner's own table. The exact raw
  // strings are submitted, and the backend decides mathematical correctness.
  function previewNumber(raw) {
    const source=String(raw).trim().replace(/−/g,'-').replace(/,/g,'.');
    if(source.length>80||!/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:\s*\/\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+))?$/.test(source)) return null;
    const parts=source.split('/').map(Number);
    if(parts.length===2&&parts[1]===0) return null;
    const value=parts.length===2?parts[0]/parts[1]:parts[0];
    return Number.isFinite(value)&&Math.abs(value)<=1000000?value:null;
  }

  function point(value) {
    return Array.isArray(value)&&value.length===2&&value.every(number=>typeof number==='number'&&Number.isFinite(number)&&Math.abs(number)<=1000000);
  }

  function extent(values) {
    const low=Math.min(0,...values), high=Math.max(0,...values);
    const span=Math.max(4,high-low), middle=(low+high)/2;
    return [Math.floor(middle-span*.62),Math.ceil(middle+span*.62)];
  }

  function plot(svg, points, segments, label, options={}) {
    svg.replaceChildren();
    const all=[...points,...segments.flatMap(segment=>[segment.from,segment.to])];
    let [xmin,xmax]=extent(all.map(value=>value[0])),[ymin,ymax]=extent(all.map(value=>value[1]));
    if(options.viewport) ({xmin,xmax,ymin,ymax}=options.viewport);
    if(options.sameScale) {
      const cx=(xmin+xmax)/2,cy=(ymin+ymax)/2,half=Math.max((xmax-xmin)/4,(ymax-ymin)/2);
      xmin=cx-2*half;xmax=cx+2*half;ymin=cy-half;ymax=cy+half;
    }
    const x=value=>50+(value-xmin)/(xmax-xmin)*400;
    const y=value=>225-(value-ymin)/(ymax-ymin)*200;
    function node(tag,attrs,text) {
      const element=document.createElementNS(NS,tag);
      Object.entries(attrs).forEach(([key,value])=>element.setAttribute(key,String(value)));
      if(text!==undefined) element.textContent=String(text);
      svg.append(element);return element;
    }
    const clipId=svg.getAttribute?.('data-function-plot-id')||'function-plot-'+(++sequence);
    svg.setAttribute('data-function-plot-id',clipId);svg.setAttribute('overflow','hidden');
    const defs=document.createElementNS(NS,'defs'),clip=document.createElementNS(NS,'clipPath'),rect=document.createElementNS(NS,'rect');
    clip.setAttribute('id',clipId);[['x',50],['y',25],['width',400],['height',200]].forEach(([key,value])=>rect.setAttribute(key,String(value)));
    clip.append(rect);defs.append(clip);svg.append(defs);
    const clipped={'clip-path':'url(#'+clipId+')'};
    function ticks(min,max) {
      const wanted=(max-min)/6, scale=10**Math.floor(Math.log10(wanted));
      const step=([1,2,5,10].find(value=>value*scale>=wanted)||10)*scale;
      const values=[];
      for(let value=Math.ceil(min/step)*step;value<=max;value+=step) values.push(value);
      return values;
    }
    for(const value of ticks(xmin,xmax)) {
      node('line',{x1:x(value),x2:x(value),y1:25,y2:225,stroke:'#d9dbd4','data-function-grid':'x'});
      node('text',{x:x(value),y:244,'text-anchor':'middle'},fmt(value));
    }
    for(const value of ticks(ymin,ymax)) {
      node('line',{x1:50,x2:450,y1:y(value),y2:y(value),stroke:'#d9dbd4','data-function-grid':'y'});
      node('text',{x:44,y:y(value)+4,'text-anchor':'end'},fmt(value));
    }
    node('line',{x1:50,x2:450,y1:y(0),y2:y(0),stroke:'#666','data-function-axis':'x',...clipped});
    node('line',{x1:x(0),x2:x(0),y1:25,y2:225,stroke:'#666','data-function-axis':'y',...clipped});
    node('text',{x:465,y:y(0)+4},'x');
    node('text',{x:x(0)+6,y:17},'y');
    const markers=new Map();
    function endpoint(value,closed) {
      const key=JSON.stringify(value),prior=markers.get(key);
      markers.set(key,{point:value,closed:closed||!!prior?.closed});
    }
    for(const segment of segments) {
      let left=xmin,right=xmax;
      if(segment.infinite&&!segment.vertical&&segment.m!==0) {
        const crossings=[(ymin-segment.b)/segment.m,(ymax-segment.b)/segment.m].sort((a,b)=>a-b);
        left=Math.max(left,crossings[0]);right=Math.min(right,crossings[1]);
      }
      const from=segment.infinite?(segment.vertical?[segment.from[0],ymin]:[left,segment.m*left+segment.b]):segment.from;
      const to=segment.infinite?(segment.vertical?[segment.from[0],ymax]:[right,segment.m*right+segment.b]):segment.to;
      node('line',{x1:x(from[0]),y1:y(from[1]),x2:x(to[0]),y2:y(to[1]),stroke:segment.color||ink,'stroke-width':2.5,'stroke-dasharray':segment.dashed?'6 4':'none','data-function-segment':segment.infinite?'student':'given',...clipped});
      if(!segment.infinite) {endpoint(segment.from,segment.leftClosed);endpoint(segment.to,segment.rightClosed);}
    }
    points.forEach(value=>endpoint(value,true));
    for(const item of markers.values()) {
      const px=x(item.point[0]),py=y(item.point[1]);
      node('circle',{cx:px,cy:py,r:5,fill:item.closed?ink:'#fff',stroke:ink,'stroke-width':2,
        'data-function-point':item.closed?'closed':'open',...clipped});
      if(px<50||px>450||py<25||py>225)continue;
      node('text',{x:px+(px>380?-8:8),y:py+(py<45?17:-9),'text-anchor':px>380?'end':'start','font-size':11,
        'data-function-coordinate':'true'},(options.labels?.get(JSON.stringify(item.point))||'')+'('+fmt(item.point[0])+'; '+fmt(item.point[1])+')');
    }
    const description=[label,
      ...points.map(value=>'Включена точка ('+fmt(value[0])+'; '+fmt(value[1])+').'),
      ...segments.map(segment=>segment.infinite?'Твоя прямая '+(segment.vertical?'x='+fmt(segment.from[0]):'y=('+fmt(segment.m)+')x+('+fmt(segment.b)+')')+', продолжается в обе стороны.':'Отрезок от ('+fmt(segment.from[0])+'; '+fmt(segment.from[1])+') '+(segment.leftClosed?'с включённым':'с исключённым')+' началом до ('+fmt(segment.to[0])+'; '+fmt(segment.to[1])+') '+(segment.rightClosed?'с включённым':'с исключённым')+' концом.')];
    if(!all.length) description.push('Точки пока не заданы.');
    svg.setAttribute('aria-label',description.join(' '));
    return {x,y,getBounds:()=>({xmin,xmax,ymin,ymax}),coordinates:(px,py)=>{
      const bounds=svg.getBoundingClientRect();
      const scale=Math.max(.0001,Math.min(bounds.width/480,bounds.height/270));
      const sx=(px-(bounds.width-480*scale)/2)/scale,sy=(py-(bounds.height-270*scale)/2)/scale;
      return [xmin+(sx-50)/400*(xmax-xmin),ymin+(225-sy)/200*(ymax-ymin)];
    }};
  }

  function mount(container,spec,answer,options={}) {
    if(!container||!answer) return ()=>{};
    const allowed=new Set(['number','expression','roots','interval_set','choice']);
    const fields=spec?.fields;
    if(!Array.isArray(fields)||!fields.length||fields.length>12||new Set(fields.map(field=>field?.key)).size!==fields.length||
        fields.some(field=>!field||typeof field.key!=='string'||!field.key||field.key.length>32||!allowed.has(field.kind)||typeof field.label!=='string'||
          field.kind==='choice'&&(!Array.isArray(field.options)||!field.options.length||field.options.length>32||
            field.options.some(option=>!option||typeof option.value!=='string'||!option.value||typeof option.label!=='string')||
            new Set(field.options.map(option=>option.value)).size!==field.options.length))) {
      container.textContent='Не удалось открыть форму задания. Обнови страницу.';
      return ()=>{};
    }
    const id='function-exercise-'+(++sequence);
    let disposed=false;
    const fieldset=document.createElement('fieldset');fieldset.className='function-exercise';
    const svgViews=new Map();
    function drawPlot(svg,points,segments,label,settings={}) {
      let entry=svgViews.get(svg);
      if(!entry){entry={controller:null,current:null,args:null};svgViews.set(svg,entry);}
      entry.args=[points,segments,label,settings];
      const redraw=()=>{
        const [p,s,title,opts]=entry.args;
        entry.current=plot(svg,p,s,title,{...opts,viewport:entry.controller?.view()});
        entry.controller?.refresh();
      };
      redraw();
      if(!entry.controller&&window.MathLab?.mountViewport) {
        entry.controller=window.MathLab.mountViewport(svg,{getPlot:()=>entry.current,redraw,container:fieldset,
          canStart:()=>!disposed&&!fieldset.disabled});
        entry.controller.refresh();
      }
    }
    const legend=document.createElement('legend');legend.textContent='Твой ответ';fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent=spec.kind==='layoff_construction'?'Координаты и длины вводи точно, включая sqrt(2)/2. Меру угла округляй до 0.01°; направление нового луча проверяется по точным координатам. Проверь выбранную полуплоскость и начало луча. В копии фигуры единое движение должно совмещать все три вершины.':spec.kind==='incidence_construction'?'Введи свои точные координаты и, когда требуется, все коэффициенты прямой ax+by+c=0. Для прямой хотя бы один из a,b должен быть ненулевым; общий ненулевой множитель допустим. Координаты отсутствующей единственной точки обозначай ∅. Рисунок показывает твой ввод и не проверяет ответ до отправки.':spec.kind==='right_triangle'?'Заполни все стороны, оба острых угла и четыре функции отмеченного угла. Соблюдай режим точности из условия: корни вводи как sqrt(5)/5, углы — в градусах. При невозможных условиях числовые поля заполняются ∅.':spec.kind==='regular_polygon'?'Введи весь набор элементов и выбери обе формулы. В точном режиме используй дроби и sqrt; в численном соблюдай указанное округление. Для несуществующей фигуры числовые поля заполни ∅.':spec.kind==='triangle_metrics'?'Проверь совместимость всех исходных данных. Для существующего треугольника введи полупериметр, площадь и оба радиуса точно, например 4*sqrt(6). Если данные несовместимы, выбери «Нет» и введи ∅ в числовых полях. Для описанного многоугольника используй S=Pr/2, не предполагая его правильность.':spec.kind==='trig_properties'?'Угловые границы, фазы, шаги и период вводи как коэффициенты при π: для π/2 пиши 1/2. Промежутки знаков и монотонности повторяются через твой период T. Для непрерывных sin/cos включи допустимые концы максимальных промежутков; полюса исключи. Множество значений задаётся обычными числами. Для отсутствующих полюсов введи ∅ в обоих полях.':spec.kind==='unit_circle'?'Введи собственные координаты и все четыре функции точно: например sqrt(3)/2. Неопределённая функция обозначается ∅. Для направленного угла сохрани полные обороты и остаток, для заданной точки укажи основной угол до 0.01°. Рисунок отражает только твой ввод.':spec.kind==='plane_region'?'Введи все границы многочленами от x,y слева, выбери знаки и пересечение. Проекция — точные промежутки с sqrt, например [-sqrt(2);sqrt(2)]. Заливка отражает только твой ввод; окно рисунка не ограничивает ответ.':spec.kind==='calculator'?'Вычисли выражение инструментом выше, затем самостоятельно запиши исходное выражение, обе части показания E и обе части окончательного округлённого результата. В полях значащих частей вводи число, в полях порядка — целую степень10.':spec.kind==='text_model'?'Заполни все поля. Запиши каждую связь многочленом слева, справа уже 0. В системе используй x и y. Единицы и физическую область укажи отдельно: например (0;+inf) или [0;5]. После освобождения от знаменателей исходные физические ограничения сохраняются.':spec.kind==='induction'?'Запиши каждую часть доказательства самостоятельно. x обозначает произвольный целый индекс n. Для перехода нужен раскрытый приведённый многочлен; дроби вводи точно. Несколько числовых примеров не заменяют общего перехода.':'Заполни все поля. Числа и дроби вводи точно, например −3/2; выражение записывай от x без «y=». Конечное множество: {−2;0;2}, пустое — ∅. Промежутки: (−inf;2] U [5;+inf). Предпросмотр приближён и показывает только твой ввод; точные строки сохраняются в ответе, правильность проверяется после отправки.';
    if(['locus_certificate','perpendicular_certificate','proportional_certificate','center_concurrency'].includes(spec.kind)) {
      help.textContent='Заполни все поля общего доказательства. Используй формальные переменные из условия, явное умножение * и степени ^. Записывай выражения без знака равенства; числовые дроби допускаются, переменные в знаменателе запрещены. Проверяются точные тождества для всех допустимых координат.';
    }
    if(spec.kind==='perpendicular_construction')help.textContent='Введи свою прямую ax+by+c=0, точную проекцию H и, если требуется, любую другую точку Q на перпендикуляре. Общий ненулевой множитель коэффициентов допустим. Квадраты длин и сравнения вычисли из исходных точек; рисунок показывает твой ввод.';
    if(spec.kind==='figure_motion')help.textContent='Введи все восемь координат образа, сохраняя соответствие вершин. Выполняй преобразования по порядку и округляй только окончательные координаты до 0.001, точную половину шага — от нуля. Множитель площади введи точно. При k=0 выбери вырожденный обход. Предпросмотр построен только по твоему вводу.';
    if(spec.kind==='triangle_model')help.textContent='Составь обе исходные связи от x,y и перенеси всё влево: справа уже0. Числа, дроби и sqrt в коэффициентах вводи точно. Допустимы перестановка уравнений и ненулевой числовой множитель. Затем введи оба решения, исходные физические области, единицы и метод. Готовые x=число,y=число не заменяют связи из текста.';
    if(spec.kind==='polygon_angle_proof')help.textContent='Все n,t,d,s — формальные переменные из условия. Вводи левые многочленные части без =0, точные числовые множители и обоснование разбиения. Числовая подстановка одного многоугольника не заменяет общего вывода.';
    if(spec.kind==='implicit_line')help.textContent='Запиши a, b, c для прямой ax+by+c=0.';
    const shortHelp={
      layoff_construction:'Задай координаты построения и заполни отмеченные величины.',
      incidence_construction:'Задай точки и коэффициенты прямой точными числами.',
      right_triangle:'Заполни элементы треугольника с точностью из условия.',
      regular_polygon:'Заполни элементы многоугольника с точностью из условия.',
      triangle_metrics:'Проверь существование фигуры и заполни её элементы.',
      trig_properties:'Углы вводи как коэффициенты при π, значения функций — обычными числами.',
      unit_circle:'Запиши координаты и значения функций; неопределённое значение — ∅.',
      plane_region:'Задай границы, знаки неравенств и проекцию области.',
      calculator:'Запиши показание калькулятора и окончательный результат.',
      induction:'Запиши общий переход доказательства через переменную x.',
      locus_certificate:'Заполни общий вывод через формальные переменные из условия.',
      perpendicular_certificate:'Заполни общий вывод через формальные переменные из условия.',
      proportional_certificate:'Заполни общий вывод через формальные переменные из условия.',
      center_concurrency:'Заполни общий вывод через формальные переменные из условия.',
      perpendicular_construction:'Задай свою прямую, проекцию и отмеченные точки.',
      figure_motion:'Заполни координаты образа, сохраняя соответствие вершин.',
      polygon_angle_proof:'Запиши общий вывод через формальные переменные n,t,d,s.'
    };
    const canCollapse=!['text_model','triangle_model'].includes(spec.kind)&&help.textContent.length>100;
    fieldset.append(canCollapse&&window.ReplayInputHelp?.prepare?
      window.ReplayInputHelp.prepare(help,shortHelp[spec.kind]||'Заполни поля ответа; нужные знаки доступны кнопками.'):
      help);
    const rawLimit=['locus_certificate','perpendicular_certificate','proportional_certificate','triangle_model','center_concurrency','polygon_angle_proof'].includes(spec.kind)?4096:spec.kind==='perpendicular_construction'?1024:512;
    let saved=null;
    if(answer.value) {
      try {
        const value=JSON.parse(answer.value);
        if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&
            fields.every(field=>Object.prototype.hasOwnProperty.call(value,field.key)&&typeof value[field.key]==='string'&&value[field.key].length<=160)) saved=value;
      } catch { /* Invalid drafts remain unanswered. */ }
    }
    const inputs=new Map(),handlers=[],nestedEditors=[],toolbars=[];
    function createInput(field,index) {
      const control=document.createElement(field.kind==='choice'?'select':'input');
      control.id=id+'-'+index;control.className='field';control.required=true;
      control.setAttribute('data-function-field',field.key);control.setAttribute('data-graph-parameter',field.key);
      control.setAttribute('aria-describedby',help.id+' answer-error');control.setAttribute('aria-label',field.label);
      if(field.kind==='choice') {
        const empty=document.createElement('option');empty.value='';empty.textContent='Выбери ответ';control.append(empty);
        field.options.forEach(item=>{const option=document.createElement('option');option.value=item.value;option.textContent=item.label;control.append(option);});
      } else {
        control.type='text';control.inputMode='text';control.maxLength=160;control.autocomplete='off';
        control.placeholder={number:'Например −3/2',expression:'Например 2*x−1',roots:'Например −2;0;2 или ∅',interval_set:'Например (−inf;2] U {3}'}[field.kind];
        if(field.kind==='expression'&&Array.isArray(field.variables))control.placeholder='Многочлен через '+field.variables.join(', ');
      }
      const draft=saved?.[field.key]||'';
      control.value=field.kind==='choice'&&!field.options.some(option=>option.value===draft)?'':draft;
      const handler=()=>{if(!disposed&&!fieldset.disabled) update(true);};
      control.addEventListener('input',handler);control.addEventListener('change',handler);
      handlers.push([control,handler]);inputs.set(field.key,control);
      return control;
    }
    fields.forEach(createInput);
    function makeSvg(label) {
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 480 270');
      svg.setAttribute('class','function-plot');svg.setAttribute('role','img');svg.setAttribute('aria-label',label);
      return svg;
    }
    const given=spec.given;
    if(given&&['points','segments'].includes(given.mode)) {
      const points=(Array.isArray(given.points)?given.points:[]).filter(point).slice(0,100);
      const segments=given.mode==='segments'?(Array.isArray(given.segments)?given.segments:[]).filter(segment=>segment&&point(segment.from)&&point(segment.to)&&typeof segment.leftClosed==='boolean'&&typeof segment.rightClosed==='boolean').slice(0,50):[];
      const givenTitle=spec.kind==='figure_motion'?'Исходная фигура':'Заданный график';
      const title=document.createElement('h3');title.textContent=givenTitle;fieldset.append(title);
      const svg=makeSvg(givenTitle);drawPlot(svg,points,segments,givenTitle+'.',{sameScale:spec.sameScale===true});fieldset.append(svg);
      {
        const details=document.createElement('details');details.className='mathlab__alternative';details.open=given.showTable===true;
        const summary=document.createElement('summary');summary.textContent='Исходные точки и границы';details.append(summary);
        const table=document.createElement('table');table.className='data-table';
        const head=document.createElement('thead'),headrow=document.createElement('tr');
        ['Элемент','x','y','Включение'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;headrow.append(th);});
        head.append(headrow);const body=document.createElement('tbody');
        const rows=points.map((value,index)=>['Точка '+(index+1),value[0],value[1],'Включена']);
        segments.forEach((segment,index)=>{
          rows.push(['Начало отрезка '+(index+1),...segment.from,segment.leftClosed?'Включено':'Исключено']);
          rows.push(['Конец отрезка '+(index+1),...segment.to,segment.rightClosed?'Включён':'Исключён']);
        });
        rows.forEach(values=>{const row=document.createElement('tr');values.forEach((value,index)=>{const cell=document.createElement(index?'td':'th');if(!index) cell.scope='row';cell.textContent=typeof value==='number'?fmt(value):value;row.append(cell);});body.append(row);});
        table.append(head,body);details.append(table);fieldset.append(details);
      }
    }
    const tableSpec=spec.table;
    const tableKeys=tableSpec&&Array.isArray(tableSpec.x)&&Array.isArray(tableSpec.fields)&&tableSpec.x.length===tableSpec.fields.length&&
      tableSpec.x.every(value=>typeof value==='number'&&Number.isFinite(value)&&Math.abs(value)<=1000000)&&
      new Set(tableSpec.fields).size===tableSpec.fields.length&&tableSpec.fields.every(key=>inputs.has(key))?tableSpec.fields:[];
    if(tableKeys.length) {
      const table=document.createElement('table');table.className='data-table';
      const caption=document.createElement('caption');caption.textContent='Заполни значения функции';table.append(caption);
      const head=document.createElement('thead'),row=document.createElement('tr');
      ['x','Твоё значение y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;row.append(th);});head.append(row);
      const body=document.createElement('tbody');tableKeys.forEach((key,index)=>{
        const tr=document.createElement('tr'),th=document.createElement('th'),td=document.createElement('td');
        th.scope='row';const label=document.createElement('label');label.htmlFor=inputs.get(key).id;label.textContent='x = '+fmt(tableSpec.x[index]);th.append(label);
        inputs.get(key).setAttribute('aria-label',fields.find(field=>field.key===key).label+' при x = '+fmt(tableSpec.x[index]));
        td.append(inputs.get(key));tr.append(th,td);body.append(tr);
      });table.append(head,body);fieldset.append(table);
    }
    const otherFields=document.createElement('div');otherFields.className='function-fields';
    fields.filter(field=>!tableKeys.includes(field.key)).forEach(field=>{
      const group=document.createElement('div');group.className='function-field';
      const label=document.createElement('label');label.htmlFor=inputs.get(field.key).id;label.textContent=field.label;
      group.append(label,inputs.get(field.key));otherFields.append(group);
    });fieldset.append(otherFields);
    let preview=null;
    if(tableKeys.length) {
      const title=document.createElement('h3');title.textContent='Предпросмотр твоей таблицы';fieldset.append(title);
      preview=makeSvg('Твои введённые точки.');fieldset.append(preview);
    }
    const figureSpec=spec.figurePreview;
    let figurePreview=null,figureTable=null;
    if(figureSpec&&Array.isArray(figureSpec.vertices)&&figureSpec.vertices.length>=3&&figureSpec.vertices.length<=6&&
        figureSpec.vertices.every(vertex=>vertex&&inputs.has(vertex.x)&&inputs.has(vertex.y)&&typeof vertex.label==='string')) {
      const title=document.createElement('h3');title.textContent='Твой образ фигуры';fieldset.append(title);
      figurePreview=makeSvg('Твои вершины образа');fieldset.append(figurePreview);
      const details=document.createElement('details');details.className='mathlab__alternative';
      const summary=document.createElement('summary');summary.textContent='Твои координаты вершин';
      figureTable=document.createElement('table');figureTable.className='data-table';details.append(summary,figureTable);fieldset.append(details);
    }
    const lineSpec=spec.linePreview;
    let linePreview=null,lineAlternative=null;
    if(lineSpec&&Array.isArray(lineSpec.lines)&&lineSpec.lines.length>=1&&lineSpec.lines.length<=2&&
        lineSpec.lines.every(line=>line&&(inputs.has(line.m)&&inputs.has(line.b)||inputs.has(line.a)&&inputs.has(line.b)&&inputs.has(line.c)))) {
      const title=document.createElement('h3');title.textContent='Твои построенные прямые';fieldset.append(title);
      const explanation=document.createElement('p');explanation.className='mathlab__result';
      explanation.textContent='Прямые продолжаются в обе стороны за пределы рисунка. Вторая показана пунктиром. Общую точку отметь своими координатами; рисунок не вычисляет ответ за тебя.';fieldset.append(explanation);
      linePreview=makeSvg('Твои построенные прямые');fieldset.append(linePreview);
      lineAlternative=document.createElement('p');lineAlternative.className='mathlab__result';fieldset.append(lineAlternative);
    }
    const inputStatus=document.createElement('p');inputStatus.className='field-error mathlab__result';inputStatus.setAttribute('role','status');inputStatus.hidden=true;fieldset.append(inputStatus);
    const actions=document.createElement('div');actions.className='graph-actions';
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Сбросить ввод';actions.append(reset);fieldset.append(actions);
    container.replaceChildren(fieldset);
    const composer=window.ReplayAnswerComposer;
    if(composer) {
      fields.forEach(field=>{
        const control=inputs.get(field.key);
        if(composer.supports?.(field)) {
          const host=document.createElement('div');host.setAttribute('data-composer-owner',field.key);
          host.setAttribute('role','group');host.setAttribute('aria-label',field.label);
          control.type='hidden';control.removeAttribute('data-graph-parameter');control.parentNode.append(host);
          // Plane-region projection uses the exact algebraic interval parser;
          // ordinary function domains and ranges use rational endpoints.
          const kind=spec.kind==='plane_region'&&field.kind==='interval_set'?'algebraic_intervals':field.kind;
          nestedEditors.push(composer.mount(host,{...field,kind},control,{lang:options.lang}));
        } else if(['number','expression'].includes(field.kind)&&composer.mountToolbar) {
          const variables=Array.isArray(field.variables)?field.variables:Array.isArray(spec.variables)?spec.variables:
            ['plane_region','triangle_model'].includes(spec.kind)?['x','y']:['x'];
          toolbars.push(composer.mountToolbar(control,{kind:field.kind,variables,lang:options.lang}));
        }
      });
      if(spec.kind==='function'||spec.kind==='algebra'||!spec.kind) help.textContent='Заполни все поля. Числа и дроби вводи точно; формулу записывай от x без «y=». Для корней, промежутков и отдельных точек используй поля и кнопки. Предпросмотр показывает только твой ввод; правильность проверяется после отправки.';
    }
    function update(emit) {
      answer.value=JSON.stringify(Object.fromEntries(fields.map(field=>[field.key,inputs.get(field.key).value])));
      inputStatus.hidden=answer.value.length<=rawLimit;inputStatus.textContent=inputStatus.hidden?'':'Сократи запись ответа: вместе с названиями полей допускается не более '+rawLimit+' символов.';
      if(preview) {
        const points=[];
        tableKeys.forEach((key,index)=>{const y=previewNumber(inputs.get(key).value);if(y!==null) points.push([tableSpec.x[index],y]);});
        drawPlot(preview,points,[],'Твои введённые точки. Они не соединяются автоматически.',{sameScale:spec.sameScale===true});
      }
      if(figurePreview) {
        const values=figureSpec.vertices.map(vertex=>{
          const x=previewNumber(inputs.get(vertex.x).value),y=previewNumber(inputs.get(vertex.y).value);
          return x===null||y===null?null:[x,y];
        });
        const labels=new Map();values.forEach((value,index)=>{if(value) {const key=JSON.stringify(value);labels.set(key,(labels.get(key)||'')+figureSpec.vertices[index].label+' ');}});
        const edges=[];
        values.forEach((value,index)=>{
          const next=index+1<values.length?index+1:figureSpec.closed===true?0:-1;
          if(value&&next>=0&&values[next])edges.push({from:value,to:values[next],leftClosed:true,rightClosed:true});
        });
        drawPlot(figurePreview,values.filter(Boolean),edges,'Образ только по твоим введённым вершинам.',{sameScale:spec.sameScale===true,labels});
        const head=document.createElement('thead'),row=document.createElement('tr');
        ['Вершина','Твой x','Твой y'].forEach(text=>{const th=document.createElement('th');th.scope='col';th.textContent=text;row.append(th);});head.append(row);
        const body=document.createElement('tbody');figureSpec.vertices.forEach(vertex=>{
          const tr=document.createElement('tr');[vertex.label,inputs.get(vertex.x).value||'Не задано',inputs.get(vertex.y).value||'Не задано'].forEach((text,index)=>{const cell=document.createElement(index?'td':'th');if(!index)cell.scope='row';cell.textContent=text;tr.append(cell);});body.append(tr);
        });figureTable.replaceChildren(head,body);
      }
      if(linePreview) {
        const lines=[];
        lineSpec.lines.forEach((line,index)=>{
          const style={infinite:true,dashed:index===1,color:index===1?'#466a52':ink,lineIndex:index+1};
          if(inputs.has(line.a)&&inputs.has(line.c)) {
            const a=previewNumber(inputs.get(line.a).value),b=previewNumber(inputs.get(line.b).value),c=previewNumber(inputs.get(line.c).value);
            if(a===null||b===null||c===null||a===0&&b===0) return;
            if(b===0) {
              const x=c/a;
              if(Number.isFinite(x)) lines.push({...style,from:[x,-6],to:[x,6],vertical:true});
            } else {
              const m=-a/b,intercept=c/b;
              if(Number.isFinite(m)&&Number.isFinite(intercept)) lines.push({...style,from:[-6,-6*m+intercept],to:[6,6*m+intercept],m,b:intercept});
            }
          } else {
            const m=previewNumber(inputs.get(line.m).value),b=previewNumber(inputs.get(line.b).value);
            if(m!==null&&b!==null) lines.push({...style,from:[-6,-6*m+b],to:[6,6*m+b],m,b});
          }
        });
        const marker=lineSpec.marker;
        const mx=marker&&inputs.has(marker.x)?previewNumber(inputs.get(marker.x).value):null;
        const my=marker&&inputs.has(marker.y)?previewNumber(inputs.get(marker.y).value):null;
        drawPlot(linePreview,mx!==null&&my!==null?[[mx,my]]:[],lines,'Твои прямые и твоя отмеченная точка.');
        lineAlternative.textContent=lines.length?lines.map(line=>'Прямая '+line.lineIndex+': '+(line.vertical?'x='+fmt(line.from[0])+'. Вертикальная: все действительные y; точки ('+fmt(line.from[0])+'; −2), ('+fmt(line.from[0])+'; 0), ('+fmt(line.from[0])+'; 2).':'y=('+fmt(line.m)+')x+('+fmt(line.b)+'). При x=−2,0,2 получаются y='+[-2,0,2].map(x=>fmt(line.m*x+line.b)).join('; ')+'.')).join(' '):'Введи все коэффициенты каждой прямой. A=B=0 не задаёт прямую.';
      }
      if(emit) answer.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function clear() {
      if(disposed||fieldset.disabled) return;
      inputs.forEach(input=>{input.value='';});nestedEditors.forEach(editor=>editor.refresh?.());update(true);
    }
    reset.addEventListener('click',clear);update(false);
    return ()=>{
      if(disposed) return;disposed=true;
      handlers.forEach(([control,handler])=>{control.removeEventListener('input',handler);control.removeEventListener('change',handler);});
      nestedEditors.forEach(cleanup=>cleanup());toolbars.forEach(cleanup=>cleanup());
      svgViews.forEach(entry=>entry.controller?.destroy());svgViews.clear();
      reset.removeEventListener('click',clear);
    };
  }

  window.ReplayFunctionExercise=Object.freeze({mount,previewNumber});
})();
