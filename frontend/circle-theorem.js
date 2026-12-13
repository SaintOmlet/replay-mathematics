(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';let serial=0;
  const modes=new Set(['angle_diameter','angle_inside','angle_outside_a','angle_outside_c','chords','secants','cyclic_necessary','cyclic_sufficient','tangent_necessary','tangent_sufficient','contacts']);
  function number(raw){
    const text=String(raw).trim().replace(/−/g,'-').replace(/,/g,'.');if(!/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:\s*\/\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+))?$/.test(text))return null;
    const parts=text.split('/').map(Number),result=parts.length===1?parts[0]:parts[1]?parts[0]/parts[1]:NaN;return Number.isFinite(result)&&Math.abs(result)<=10000?result:null;
  }
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};const fields=spec?.fields,mode=spec?.given?.mode;
    if(spec?.kind!=='circle_theorem'||!modes.has(mode)||!Array.isArray(fields)||!fields.length||fields.length>16||new Set(fields.map(f=>f?.key)).size!==fields.length||
       fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||!['expression','number','choice'].includes(f.kind)||f.kind==='choice'&&(!Array.isArray(f.options)||!f.options.length||f.options.length>32||f.options.some(o=>!o||typeof o.value!=='string'||typeof o.label!=='string')))){
      container.textContent='Не удалось открыть общий сертификат окружности.';return ()=>{};
    }
    let disposed=false;const id='circle-theorem-'+(++serial),fieldset=document.createElement('fieldset');fieldset.className='circle-theorem';
    const legend=document.createElement('legend');legend.textContent=mode==='contacts'?'Твои четыре точки касания':'Твой общий вывод теоремы';fieldset.append(legend);
    const help=document.createElement('p');help.id=id+'-help';help.className='mathlab__result';
    help.textContent=mode==='contacts'?'Сам введи один центр, положительный радиус и координаты всех4контактов. Окружность и радиусы на черновике строятся ТОЛЬКО по твоему вводу; точки не проецируются автоматически и правильность до отправки не проверяется.':
      'Все буквы формальны при строгих предпосылках условия. Запиши исходные равенства и каждый переход сам, не используя доказываемую теорему как посылку. Вводи левую часть без знака равенства; умножение через*, степень через^. Переменные знаменатели и их неположительные степени запрещены. Числовая схема помогает выбрать дугу, но не является доказательством. Переменные конкретного поля перечислены под ним.';
    fieldset.append(window.ReplayInputHelp?.prepare(help,mode==='contacts'?'Укажи центр, радиус и все четыре точки касания.':'Докажи теорему по условиям; саму теорему нельзя брать как посылку.')||help);
    let svg=null,alternative=null;
    if(spec.diagram?.type==='circle'||spec.diagram?.type==='polygon'){
      svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 560 380');svg.setAttribute('class','function-plot');svg.setAttribute('role','img');fieldset.append(svg);
      alternative=document.createElement('p');alternative.className='mathlab__result';alternative.setAttribute('aria-live','polite');fieldset.append(alternative);
    }
    let saved=null;
    if(typeof answer.value==='string'&&answer.value.length<=8192){
      try{const value=JSON.parse(answer.value);if(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===fields.length&&fields.every(f=>Object.prototype.hasOwnProperty.call(value,f.key)&&typeof value[f.key]==='string'&&value[f.key].length<=160))saved=value;}catch{/* Invalid drafts are not proof steps. */}
    }
    const controls=new Map(),handlers=[];
    function listen(node,type,fn){node.addEventListener(type,fn);handlers.push([node,type,fn]);}
    for(const [index,f] of fields.entries()){
      const row=document.createElement('div');row.className='function-field';const label=document.createElement('label');label.textContent=f.label;label.htmlFor=id+'-'+index;
      const input=document.createElement(f.kind==='choice'?'select':'input');input.id=label.htmlFor;input.className='field';input.required=true;input.setAttribute('data-circle-theorem-field',f.key);input.setAttribute('data-graph-parameter',f.key);input.setAttribute('aria-label',f.label);input.setAttribute('aria-describedby',help.id+' answer-error');
      if(f.kind==='choice'){
        [['','Выбери основание'],...f.options.map(o=>[o.value,o.label])].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;input.append(option);});
      }else{input.type='text';input.inputMode='text';input.maxLength=160;input.autocomplete='off';input.spellcheck=false;input.placeholder=f.kind==='number'?'Точное число или дробь':'Собственный многочлен';}
      const value=saved?.[f.key]||'';input.value=f.kind==='choice'&&!f.options.some(o=>o.value===value)?'':value;
      const change=()=>{if(!disposed&&!fieldset.disabled)update(true);};listen(input,'input',change);listen(input,'change',change);controls.set(f.key,input);row.append(label,input);
      if(Array.isArray(f.variables)){const names=document.createElement('small');names.textContent='Буквы этого поля: '+f.variables.join(', ');row.append(names);}fieldset.append(row);
    }
    const status=document.createElement('p');status.setAttribute('role','status');status.className='field-error';status.hidden=true;fieldset.append(status);
    const reset=document.createElement('button');reset.type='button';reset.className='btn plain compact';reset.textContent='Очистить сертификат и контакты';fieldset.append(reset);container.replaceChildren(fieldset);
    function draw(values){
      if(!svg)return;svg.replaceChildren();
      function node(tag,attributes,text){const element=document.createElementNS(NS,tag);Object.entries(attributes).forEach(([key,value])=>element.setAttribute(key,String(value)));if(text!==undefined)element.textContent=text;svg.append(element);return element;}
      if(spec.diagram.type==='circle'){
        const angles=spec.diagram.angles,names=mode==='angle_diameter'?['A','B','D']:['A','B','C','D'];
        if(!angles||typeof angles!=='object'||Array.isArray(angles)||Object.keys(angles).length!==names.length||!names.every(name=>Object.prototype.hasOwnProperty.call(angles,name))||Object.values(angles).some(v=>typeof v!=='number'||!Number.isFinite(v)||v<0||v>=360)||new Set(Object.values(angles)).size!==names.length){alternative.textContent='Не удалось показать числовую схему.';svg.setAttribute('aria-label',alternative.textContent);return;}
        const at=angle=>[280+135*Math.cos(angle*Math.PI/180),180-135*Math.sin(angle*Math.PI/180)];
        node('circle',{cx:280,cy:180,r:135,fill:'none',stroke:'#747b80','data-circle-given':'circle'});
        const point=(name,angle)=>{const p=at(angle);node('circle',{cx:p[0],cy:p[1],r:4,fill:'#315d78'});node('text',{x:p[0]+8,y:p[1]-7},name);return p;};
        Object.entries(angles).forEach(([name,angle])=>point(name,angle));node('text',{x:286,y:175},'O');
        for(const name of ['A','C','D'])if(name in angles){const p=at(angles.B),q=at(angles[name]);node('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],stroke:name==='D'?'#9b8f7d':'#315d78','stroke-dasharray':name==='D'?'6 4':'none'});}
        const end='C'in angles?'C':'D',start=angles.A,finish=angles[end];let delta=(finish-start+360)%360;
        const selected=values.selectedArc;
        if(selected){
          const containsB=((angles.B-start+360)%360)<delta;
          if(selected==='no_B'&&containsB||selected==='contains_B'&&!containsB||selected==='minor_always'&&delta>180)delta-=360;
          const p=at(start),q=at(start+delta);node('path',{d:'M '+p.join(' ')+' A 135 135 0 '+(Math.abs(delta)>180?'1':'0')+' '+(delta>0?'0':'1')+' '+q.join(' '),fill:'none',stroke:'#ab7039','stroke-width':5,'data-circle-selected-arc':selected});
        }
        alternative.textContent='Числовая иллюстрация положений точек, не основание общего доказательства. Выбор дуги: '+(selected||'не сделан')+'. Формальные u,v и все общие равенства вводятся отдельно.';
      }else{
        const vertices=spec.diagram.vertices;
        if(!Array.isArray(vertices)||vertices.length!==4||vertices.some(p=>!Array.isArray(p)||p.length!==2||p.some(v=>number(v)===null))){alternative.textContent='Не удалось показать контур.';return;}
        const source=vertices.map(p=>p.map(number)),center=[number(values.ox),number(values.oy)],radius=number(values.radius),feet=['AB','BC','CD','DA'].map(side=>[number(values['x'+side]),number(values['y'+side])]);
        const all=[...source,...feet.filter(p=>p.every(v=>v!==null))];if(center.every(v=>v!==null)&&radius!==null&&radius>0)all.push([center[0]-radius,center[1]-radius],[center[0]+radius,center[1]+radius]);
        const xmin=Math.min(...all.map(p=>p[0])),xmax=Math.max(...all.map(p=>p[0])),ymin=Math.min(...all.map(p=>p[1])),ymax=Math.max(...all.map(p=>p[1])),scale=Math.min(460/Math.max(1,xmax-xmin),280/Math.max(1,ymax-ymin));
        const at=p=>[45+(p[0]-xmin)*scale,335-(p[1]-ymin)*scale];
        node('polygon',{points:source.map(p=>at(p).join(',')).join(' '),fill:'none',stroke:'#747b80','stroke-width':2});source.forEach((p,i)=>{const q=at(p);node('text',{x:q[0]+5,y:q[1]-5},'ABCD'[i]);});
        if(center.every(v=>v!==null)&&radius!==null&&radius>0){const O=at(center);node('circle',{cx:O[0],cy:O[1],r:radius*scale,fill:'none',stroke:'#315d78','data-circle-own':'circle'});node('text',{x:O[0]+5,y:O[1]-5},'Твой O');}
        feet.forEach((p,i)=>{if(p.some(v=>v===null))return;const H=at(p);node('circle',{cx:H[0],cy:H[1],r:4,fill:'#a0703d','data-circle-own-contact':['AB','BC','CD','DA'][i]});if(center.every(v=>v!==null)){const O=at(center);node('line',{x1:O[0],y1:O[1],x2:H[0],y2:H[1],stroke:'#a0703d','stroke-dasharray':'5 4'});}});
        alternative.textContent='Твой центр ('+(values.ox||'не задан')+';'+(values.oy||'не задан')+'), радиус '+(values.radius||'не задан')+'. Контакты: '+['AB','BC','CD','DA'].map(side=>side+'('+(values['x'+side]||'?')+';'+(values['y'+side]||'?')+')').join(', ')+'. Чертёж не исправляет точки и не проверяет касания до отправки.';
      }
      svg.setAttribute('aria-label',alternative.textContent);
    }
    function update(emit){const values=Object.fromEntries(fields.map(f=>[f.key,controls.get(f.key).value]));answer.value=JSON.stringify(values);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи сертификат до8192 знаков.';draw(values);if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    listen(reset,'click',()=>{if(disposed||fieldset.disabled)return;controls.forEach(input=>{input.value='';});update(true);});update(false);
    return ()=>{if(disposed)return;disposed=true;handlers.forEach(([node,type,fn])=>node.removeEventListener(type,fn));};
  }
  window.ReplayCircleTheorem=Object.freeze({mount});
})();
