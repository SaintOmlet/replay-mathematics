(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',keys=['copy','vertices','a','b','c','d','tx','ty'];let serial=0;
  const blank=()=>Object.fromEntries(keys.map(key=>[key,'']));
  function number(raw){
    const text=String(raw).trim().replace(/−/g,'-').replace(/,/g,'.');
    if(!/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:\s*\/\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+))?$/.test(text))return null;
    const parts=text.split('/').map(Number),result=parts.length===1?parts[0]:parts[1]?parts[0]/parts[1]:NaN;
    return Number.isFinite(result)&&Math.abs(result)<=1000000?result:null;
  }
  function points(raw){
    if(typeof raw!=='string'||raw.length>600)return null;
    const rows=raw.replace(/\n/g,'|').split('|').map(v=>v.trim()).filter(Boolean);
    if(rows.length<3||rows.length>6)return null;
    const result=rows.map(row=>row.split(';').map(number));
    return result.every(p=>p.length===2&&p.every(v=>v!==null))?result:null;
  }
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const proofFields=spec?.proofFields,copies=spec?.sourceCopies;
    const contour=raw=>Array.isArray(raw)&&raw.length>=3&&raw.length<=8&&raw.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>typeof v==='string'&&number(v)!==null));
    if(spec?.kind!=='area_dissection'||![1,2].includes(copies)||!contour(spec.source)||!contour(spec.target)||!Array.isArray(proofFields)||!proofFields.length||proofFields.length>12||
       new Set(proofFields.map(f=>f?.key)).size!==proofFields.length||proofFields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['number','expression','choice'].includes(f.kind)||
       f.kind==='choice'&&(!Array.isArray(f.options)||!f.options.length||f.options.some(o=>!o||typeof o.value!=='string'||typeof o.label!=='string')))){
      container.textContent='Не удалось открыть редактор разбиения площади.';return ()=>{};
    }
    const id='area-dissection-'+(++serial),fieldset=document.createElement('fieldset');fieldset.className='area-dissection';
    const legend=document.createElement('legend');legend.textContent='Твои части и движения';fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent='Разрежь каждую исходную копию на2–8 частей в сумме. Вершины каждой выпуклой части запиши по порядку: x;y по строкам или через |. Для каждой части самостоятельно выбери копию и введи все6 коэффициентов движения: x′=m11·x+m12·y+tx, y′=m21·x+m22·y+ty. Единичная матрица вводится как1,0,0,1; перенос — отдельно. Общие границы допустимы, наложения внутренних частей — нет. Цветной рисунок показывает только твои части и образы, не оценивает покрытие и не заполняет ответ.';
    fieldset.append(window.ReplayInputHelp?.prepare?window.ReplayInputHelp.prepare(help,'Разрежь исходные копии на 2–8 частей и задай их движения.'):help);
    let disposed=false,model={pieces:[blank(),blank()],proof:Object.fromEntries(proofFields.map(f=>[f.key,'']))};
    if(typeof answer.value==='string'&&answer.value.length<=8192){
      try{
        const draft=JSON.parse(answer.value);
        if(draft&&typeof draft==='object'&&Object.keys(draft).sort().join(',')==='pieces,proof'&&Array.isArray(draft.pieces)&&draft.pieces.length>=1&&draft.pieces.length<=8&&
           draft.pieces.every(p=>p&&typeof p==='object'&&Object.keys(p).sort().join(',')===[...keys].sort().join(',')&&keys.every(k=>typeof p[k]==='string'&&p[k].length<=(k==='vertices'?600:80)))&&
           draft.proof&&typeof draft.proof==='object'&&Object.keys(draft.proof).length===proofFields.length&&proofFields.every(f=>typeof draft.proof[f.key]==='string'&&draft.proof[f.key].length<=160))model=draft;
      }catch{/* Broken drafts never supply assumed cuts or transformations. */}
    }
    const handlers=[],pieceHandlers=[];
    function listen(node,type,fn,list=handlers){node.addEventListener(type,fn);list.push([node,type,fn]);}
    function clean(list){list.forEach(([node,type,fn])=>node.removeEventListener(type,fn));list.length=0;}
    const charts=document.createElement('div'),svgs=[];
    for(let copy=0;copy<=copies;copy++){
      const heading=document.createElement('h3');heading.textContent=copy===copies?'Твоя собранная итоговая фигура':'Твои разрезы исходной копии '+copy;
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 560 330');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');svg.setAttribute('data-area-chart',copy===copies?'target':'source'+copy);charts.append(heading,svg);svgs.push(svg);
    }
    const alternative=document.createElement('p');alternative.className='mathlab__result';alternative.setAttribute('aria-live','polite');fieldset.append(charts,alternative);
    const partsHost=document.createElement('div');fieldset.append(partsHost);
    const add=document.createElement('button');add.type='button';add.className='btn plain compact';add.textContent='Добавить свою часть';fieldset.append(add);
    function renderParts(){
      clean(pieceHandlers);partsHost.replaceChildren();
      model.pieces.forEach((piece,index)=>{
        const section=document.createElement('section'),title=document.createElement('h3');title.textContent='Часть '+(index+1);section.append(title);
        const labels={copy:'Исходная копия',vertices:'Твои вершины x;y',a:'m11',b:'m12',c:'m21',d:'m22',tx:'Сдвиг tx',ty:'Сдвиг ty'};
        for(const key of keys){
          const row=document.createElement('div');row.className='function-field';const label=document.createElement('label');label.textContent=labels[key]+' — часть '+(index+1);label.htmlFor=id+'-piece-'+index+'-'+key;
          const input=document.createElement(key==='copy'?'select':key==='vertices'?'textarea':'input');input.id=label.htmlFor;input.className='field';input.required=true;
          input.setAttribute('data-area-piece',index);input.setAttribute('data-area-field',key);input.setAttribute('data-graph-parameter','piece'+index+'.'+key);input.setAttribute('aria-label',label.textContent);input.setAttribute('aria-describedby',help.id+' answer-error');
          if(key==='copy'){
            for(const [value,text] of [['','Выбери копию'],...Array.from({length:copies},(_,k)=>[String(k),'Копия '+k])]){const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);}
            if(!['',...Array.from({length:copies},(_,k)=>String(k))].includes(piece[key]))piece[key]='';
          }else{if(key!=='vertices')input.type='text';input.inputMode='text';input.maxLength=key==='vertices'?600:80;input.autocomplete='off';input.spellcheck=false;input.placeholder=key==='vertices'?'Например0;0 | 2;0 | 1;1':'Точное число или дробь';if(key==='vertices')input.rows=4;}
          input.value=piece[key];
          const change=()=>{if(disposed||fieldset.disabled)return;piece[key]=input.value;update(true);};listen(input,'input',change,pieceHandlers);listen(input,'change',change,pieceHandlers);row.append(label,input);section.append(row);
        }
        const remove=document.createElement('button');remove.type='button';remove.className='btn plain compact';remove.textContent='Удалить часть '+(index+1);remove.setAttribute('data-area-remove',index);section.append(remove);
        listen(remove,'click',()=>{if(disposed||fieldset.disabled)return;model.pieces.splice(index,1);renderParts();update(true);},pieceHandlers);partsHost.append(section);
      });
      add.disabled=model.pieces.length>=8;
    }
    const proofTitle=document.createElement('h3');proofTitle.textContent=copies===2||['rhombus','parallelogram_formula'].includes(spec.given?.mode)?'Твой общий вывод в формальных переменных':'Твои свойства и числовые площади';fieldset.append(proofTitle);
    const proofHelp=document.createElement('p');proofHelp.className='mathlab__result';proofHelp.textContent=spec.given?.mode==='rhombus'?'Здесь a,b — ПОЛНЫЕ диагонали любого ромба, не коэффициенты m11,m12 движения. Введи общие многочлены: половины диагоналей, площадь одной из четырёх диагональных частей, ширину и высоту прямоугольника, обе площади. Число четыре относится к общему выводу по диагоналям; собственное верное разбиение может иметь другое число частей.':spec.given?.mode==='parallelogram_formula'?'Здесь a — основание, h — перпендикулярная высота, t — любой горизонтальный сдвиг. Запиши общий вывод через a,h,t, не числовые координаты и не коэффициенты движения. Из ОДНОГО параллелограмма собирается ОДИН прямоугольник; площадь не делится пополам.':copies===2?'В этих полях a,b — длины оснований, h — перпендикулярная высота, t — любой действительный горизонтальный сдвиг; это не m11,m12 матрицы конкретной части. Вводи общие многочлены без знака равенства, числовые дроби допустимы. Внешняя высота не меняет формулу.':'Проверь положительность, нормировку единичного квадрата, сохранение площади каждым движением и аддитивность именно без наложений. Одни равные суммы не подтверждают показанное разбиение.';
    const proofBrief=spec.given?.mode==='rhombus'?'a,b — полные диагонали любого ромба, а не коэффициенты движения.':spec.given?.mode==='parallelogram_formula'?'a — основание, h — перпендикулярная высота, t — любой горизонтальный сдвиг; используется один параллелограмм.':copies===2?'a,b — основания, h — перпендикулярная высота, t — любой действительный горизонтальный сдвиг.':'Запиши свойства разбиения и площади частей.';
    fieldset.append(window.ReplayInputHelp?.prepare?window.ReplayInputHelp.prepare(proofHelp,proofBrief):proofHelp);
    const proofControls=new Map();
    for(const [index,f] of proofFields.entries()){
      const row=document.createElement('div');row.className='function-field';const label=document.createElement('label');label.textContent=f.label;label.htmlFor=id+'-proof-'+index;
      const input=document.createElement(f.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;input.setAttribute('data-area-proof',f.key);input.setAttribute('data-graph-parameter','proof.'+f.key);input.setAttribute('aria-label',f.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(f.kind==='choice'){
        [['','Выбери обоснование'],...f.options.map(o=>[o.value,o.label])].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});
        if(!f.options.some(o=>o.value===model.proof[f.key]))model.proof[f.key]='';
      }else{input.type='text';input.inputMode='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;}
      input.value=model.proof[f.key];proofControls.set(f.key,input);
      const change=()=>{if(disposed||fieldset.disabled)return;model.proof[f.key]=input.value;update(true);};listen(input,'input',change);listen(input,'change',change);row.append(label,input);fieldset.append(row);
    }
    const status=document.createElement('p');status.className='field-error';status.setAttribute('role','status');status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Очистить все части и вывод';fieldset.append(reset);container.replaceChildren(fieldset);
    function draw(){
      const original=spec.source.map(p=>p.map(number)),target=spec.target.map(p=>p.map(number));
      const pieces=model.pieces.map(piece=>{
        const source=points(piece.vertices),m=['a','b','c','d','tx','ty'].map(k=>number(piece[k]));
        const image=source&&m.every(v=>v!==null)?source.map(([x,y])=>[m[0]*x+m[1]*y+m[4],m[2]*x+m[3]*y+m[5]]):null;
        return {source,image:image&&image.every(p=>p.every(v=>Number.isFinite(v)&&Math.abs(v)<=1000000))?image:null,copy:piece.copy};
      });
      const all=[...original,...target,...pieces.flatMap(p=>[...(p.source||[]),...(p.image||[])])];
      const xmin=Math.min(...all.map(p=>p[0])),xmax=Math.max(...all.map(p=>p[0])),ymin=Math.min(...all.map(p=>p[1])),ymax=Math.max(...all.map(p=>p[1]));
      const scale=Math.min(470/Math.max(1,xmax-xmin),260/Math.max(1,ymax-ymin)),at=p=>[45+(p[0]-xmin)*scale,295-(p[1]-ymin)*scale];
      const colors=['#376d91','#ad7034','#5c8860','#a05f83','#7271a6','#698f8b','#9a7144','#906571'];
      svgs.forEach((svg,index)=>{
        svg.replaceChildren();
        function polygon(values,attributes){const node=document.createElementNS(NS,'polygon');node.setAttribute('points',values.map(p=>at(p).join(',')).join(' '));Object.entries(attributes).forEach(([k,v])=>node.setAttribute(k,String(v)));svg.append(node);}
        polygon(index===copies?target:original,{fill:'none',stroke:'#747b80','stroke-width':2,'data-area-given':index===copies?'target':'source'});
        pieces.forEach((piece,k)=>{const values=index===copies?piece.image:piece.copy===String(index)?piece.source:null;if(values)polygon(values,{fill:colors[k], 'fill-opacity':.2,stroke:colors[k],'stroke-width':1.7,'data-area-student-piece':k+1});});
        svg.setAttribute('aria-label',(index===copies?'Итоговые образы':'Разрезы копии '+index)+'. Цвета показывают только введённые части; правильность не оценена.');
      });
      alternative.textContent='Твои части: '+model.pieces.map((piece,index)=>(index+1)+': копия'+(piece.copy||'не выбрана')+', вершины '+(piece.vertices||'не заданы')+', матрица ['+[piece.a,piece.b,piece.c,piece.d].map(v=>v||'?').join('; ')+'], сдвиг ('+(piece.tx||'?')+';'+(piece.ty||'?')+')').join(' | ')+'. Образы строятся только из твоих коэффициентов; неполный ввод не вычисляется.';
    }
    function update(emit){answer.value=JSON.stringify(model);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи разбиение и вывод до8192 знаков.';draw();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(add,'click',()=>{if(disposed||fieldset.disabled||model.pieces.length>=8)return;model.pieces.push(blank());renderParts();update(true);});
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;model.pieces=[blank(),blank()];proofControls.forEach((input,key)=>{input.value='';model.proof[key]='';});renderParts();update(true);});
    renderParts();update(false);
    return ()=>{if(disposed)return;disposed=true;clean(pieceHandlers);clean(handlers);};
  }
  window.ReplayAreaDissection=Object.freeze({mount});
})();
