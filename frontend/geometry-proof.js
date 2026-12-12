(() => {
  'use strict';
  let serial=0;
  const node=(tag,text,className)=>{const element=document.createElement(tag);if(text!==undefined)element.textContent=text;if(className)element.className=className;return element;};
  const split=raw=>raw.split(/[;,\s]+/).filter(Boolean);
  const lines=raw=>raw.split(/\r?\n/).filter(value=>value.trim());
  function mount(container,spec,answer){
    if(!container||!answer)return ()=>{};
    const id='geometry-proof-'+(++serial),parts=spec.mode==='parts',metric=spec.mode==='metric',order=spec.proofDomain==='side_angle_order',counterNames=Array.isArray(spec.counterexamplePoints)?spec.counterexamplePoints:[];
    const empty=()=>parts?{premises:[],conclusions:[],conversePremises:[],converseConclusions:[],category:'',converseTruth:'',counterexample:Object.fromEntries(counterNames.map(name=>[name,['','']]))}:{steps:[{rule:'',refs:[],claim:'',weights:[]}],final:[],...(spec.allowAdditional?{extra:[]}: {})};
    let state=empty(),disposed=false;
    if(answer.value){
      try{const saved=JSON.parse(answer.value);
        if(parts){
          const keys=['premises','conclusions','conversePremises','converseConclusions'];
          if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&Object.keys(saved).sort().join(',')==='category,conclusions,converseConclusions,conversePremises,converseTruth,counterexample,premises'&&keys.every(key=>Array.isArray(saved[key])&&saved[key].length<=4&&saved[key].every(value=>typeof value==='string'&&value.length<=240))&&typeof saved.category==='string'&&typeof saved.converseTruth==='string'&&saved.counterexample&&typeof saved.counterexample==='object'&&!Array.isArray(saved.counterexample)&&Object.keys(saved.counterexample).sort().join(',')===[...counterNames].sort().join(',')&&counterNames.every(name=>Array.isArray(saved.counterexample[name])&&saved.counterexample[name].length===2&&saved.counterexample[name].every(value=>typeof value==='string'&&value.length<=32)))state=saved;
        }else if(saved&&typeof saved==='object'&&!Array.isArray(saved)&&Object.keys(saved).sort().join(',')===(spec.allowAdditional?'extra,final,steps':'final,steps')&&(!spec.allowAdditional||Array.isArray(saved.extra)&&saved.extra.length<=1&&saved.extra.every(value=>typeof value==='string'&&value.length<=240))&&Array.isArray(saved.steps)&&saved.steps.length>=1&&saved.steps.length<=32&&Array.isArray(saved.final)&&saved.final.length<=4&&saved.final.every(value=>typeof value==='string')&&saved.steps.every(step=>step&&typeof step==='object'&&!Array.isArray(step)&&Object.keys(step).every(key=>['rule','refs','claim','weights'].includes(key))&&typeof step.rule==='string'&&typeof step.claim==='string'&&step.claim.length<=240&&Array.isArray(step.refs)&&step.refs.length<=6&&step.refs.every(value=>typeof value==='string')&&(!step.weights||Array.isArray(step.weights)&&step.weights.length<=6&&step.weights.every(value=>typeof value==='string'))))state={steps:saved.steps.map(step=>({...step,weights:step.weights||[]})),final:saved.final,...(spec.allowAdditional?{extra:saved.extra}: {})};
      }catch{/* A damaged draft never becomes the sample proof. */}
    }
    const fieldset=node('fieldset',undefined,'geometry-proof function-exercise');fieldset.append(node('legend',parts?'Твоя логическая формулировка':'Твоё доказательство'));
    const help=node('p',parts?'Вводи по одному формальному факту на строку. Обращение меняет условие и заключение местами; общий контекст не переносится. При ложном обращении нужен собственный контрпример.':'Самостоятельно добавляй шаги: правило, ссылки на данные g1,… или предыдущие s1,…, свой вывод и коэффициенты для combine. Нельзя ссылаться вперёд или на сам шаг. Итоговые ссылки также укажи сам.','mathlab__result');fieldset.append(window.ReplayInputHelp?.prepare(help,parts?'Заполни условие, заключение и обращение.':'Добавь шаги доказательства и укажи итоговые ссылки.')||help);
    const symbols=node('p','Разрешённые точки: '+(spec.symbols?.points||[]).join(', ')+'.'+((spec.symbols?.polygons||[]).length?' Многоугольники: '+spec.symbols.polygons.join(', ')+'.':'')+((spec.freshPoints||[]).length?' Новые точки для своей конструкции: '+spec.freshPoints.join(', ')+'.':''),'mathlab__result');fieldset.append(symbols);
    if((spec.context||[]).length)fieldset.append(node('p','Общий контекст: '+spec.context.join('; '),'mathlab__result'));
    const givenSection=node('section');
    if(!parts){givenSection.append(node('h3','Дано'));(spec.givens||[]).forEach(given=>givenSection.append(node('p',given.id+': '+given.fact)));givenSection.append(node('h3','Цели'));(spec.goals||[]).forEach(goal=>givenSection.append(node('p',goal)));}fieldset.append(givenSection);
    const diagramHost=node('div');fieldset.append(diagramHost);
    const language=node('details',undefined,'mathlab__alternative');language.append(node('summary','Язык фактов и разрешённые правила'));
    const texts=parts?(spec.languageHelp||[]):[order?'len(P,Q) — длина, ang(P,O,Q) — угол с вершиной O. Коэффициенты linear_combine разделяй ТОЛЬКО точкой с запятой. Строгие неравенства складываются только с положительными рациональными коэффициентами. Ветви трихотомии проверяются отдельно; лишь order_cases_join снимает все три случая.':metric?'len(P,Q) — длина, ang(P,O,Q) — угол, sin/cos/tg/ctg(P,O,Q) — функция угла с вершиной O. Допустимы произведения, целые степени до 6, sqrt(2), sqrt(3), деление на ненулевое рациональное число. Множители polynomial_combine разделяй ТОЛЬКО точкой с запятой: запятые в именах величин сохраняются.':'ang(P,O,Q) — угол с вершиной O; len(P,Q) — длина. Допустимы точные числа/дроби, +,−, умножение или деление на число; геометрические предикаты пишутся как в данных.',...Object.entries(spec.ruleHelp||{}).map(([rule,text])=>rule+': '+text)];texts.forEach(text=>language.append(node('p',text)));fieldset.append(language);
    const editing=node('div');fieldset.append(editing);
    const status=node('p',undefined,'field-error');status.setAttribute('role','status');fieldset.append(status);
    const reset=node('button','Сбросить собственный ввод','btn plain compact');reset.type='button';reset.setAttribute('data-proof-reset','true');fieldset.append(reset);container.replaceChildren(fieldset);
    let handlers=[],dynamic=[],controlNumber=0;const active=()=>!disposed&&!fieldset.disabled;
    const listen=(element,event,fn,changing=false)=>{element.addEventListener(event,fn);(changing?dynamic:handlers).push([element,event,fn]);};
    function draw(){
      diagramHost.replaceChildren();let diagram=spec.geometryDiagram;
      if(!parts&&diagram){
        const points={...diagram.points},segments=[...(diagram.segments||[])];
        state.steps.forEach(step=>{
          if(order&&step.rule==='construct_side_cut'){
            const match=/^\s*side_cut\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,a,b,c,d]=match;if(new Set([a,b,c,d]).size!==4||![a,b,c].every(name=>points[name])||points[d]||!(spec.freshPoints||[]).includes(d))return;
            const length=(x,y)=>Math.hypot(points[x][0]-points[y][0],points[x][1]-points[y][1]),ratio=length(a,c)/length(a,b);if(!(ratio>0&&ratio<1))return;
            points[d]=points[a].map((value,axis)=>value+ratio*(points[b][axis]-value));segments.push({from:a,to:d,label:'твоё откладывание'},{from:c,to:d,label:'твоя вспомогательная'});return;
          }
          if(metric&&['construct_right_double','construct_median_double'].includes(step.rule)){
            const median=step.rule==='construct_median_double',match=(median?/^\s*median_double\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/:/^\s*right_double\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/).exec(step.claim);if(!match)return;
            const [,a,b,c,...fresh]=match;if(![a,b,c].every(name=>points[name])||new Set(fresh).size!==fresh.length||fresh.some(name=>points[name]||!(spec.freshPoints||[]).includes(name)))return;
            if(median){const [m,d]=fresh;points[m]=points[a].map((value,axis)=>(value+points[b][axis])/2);points[d]=points[m].map((value,axis)=>2*value-points[c][axis]);segments.push({from:c,to:d,label:'твоя удвоенная медиана'},{from:b,to:d,label:'твоя вспомогательная'});}
            else{const [d]=fresh;points[d]=points[c].map((value,axis)=>2*value-points[b][axis]);segments.push({from:b,to:d,label:'твой удвоенный катет'},{from:a,to:d,label:'твоя вспомогательная'});}return;
          }
          if(metric&&step.rule==='construct_scaled'){
            const match=/^\s*scaled_copy\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,d,e,f,a,b,g,h]=match;if(![d,e,f,a,b].every(name=>points[name])||g===h||[g,h].some(name=>points[name]||!(spec.freshPoints||[]).includes(name)))return;
            const length=(x,y)=>Math.hypot(points[x][0]-points[y][0],points[x][1]-points[y][1]),den=length(d,e),num=length(a,b);if(!(den>0&&num>0))return;
            const k=num/den;points[g]=points[d].map((value,axis)=>value+k*(points[e][axis]-value));points[h]=points[d].map((value,axis)=>value+k*(points[f][axis]-value));segments.push({from:d,to:g,label:'твоя масштабная'},{from:g,to:h,label:'твоя параллельная'},{from:h,to:d,label:'твоя масштабная'});return;
          }
          if(metric&&['construct_height','construct_equilateral_height'].includes(step.rule)){
            const match=/^\s*(?:altitude|eq_altitude)\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,a,b,c,h]=match;if(![a,b,c].every(name=>points[name])||points[h]||!(spec.freshPoints||[]).includes(h))return;
            const u=points[b].map((value,axis)=>value-points[a][axis]),square=u[0]*u[0]+u[1]*u[1];if(!square)return;
            const ratio=u.reduce((sum,value,axis)=>sum+value*(points[c][axis]-points[a][axis]),0)/square;
            if(!(ratio>0&&ratio<1))return;points[h]=points[a].map((value,axis)=>value+ratio*u[axis]);segments.push({from:c,to:h,label:'твоя высота'});return;
          }
          if(step.rule==='construct_exterior_aux'){
            const match=/^\s*external_aux\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,a,b,c,d,e,f]=match;if(![a,b,c,d].every(name=>points[name])||e===f||[e,f].some(name=>points[name]||!(spec.freshPoints||[]).includes(name)))return;
            points[e]=points[a].map((value,axis)=>(value+points[c][axis])/2);points[f]=points[a].map((value,axis)=>value+points[c][axis]-points[b][axis]);segments.push({from:b,to:f,label:'твоя удвоенная'},{from:c,to:f,label:'твоя вспомогательная'});return;
          }
          if(step.rule==='copy_alternate'){
            const match=/^\s*copied_alternate\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,a,o,b,c,p,d,s,u,v]=match;if(![a,o,b,c,p,d,s].every(name=>points[name])||u===v||[u,v].some(name=>points[name]||!(spec.freshPoints||[]).includes(name)))return;
            const direction=points[b].map((value,axis)=>value-points[a][axis]);points[u]=points[p].map((value,axis)=>value-direction[axis]);points[v]=points[p].map((value,axis)=>value+direction[axis]);segments.push({from:u,to:v,label:'твоя скопированная'});return;
          }
          if(step.rule==='construct_fan'){
            const match=/^\s*fan\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);if(!match)return;
            const [,polygon,vertex]=match,ring=spec.polygonVertices?.[polygon];if(!Array.isArray(ring)||!ring.includes(vertex)||!ring.every(name=>points[name]))return;
            const index=ring.indexOf(vertex);ring.forEach((other,k)=>{if(k!==index&&k!==(index+1)%ring.length&&k!==(index+ring.length-1)%ring.length)segments.push({from:vertex,to:other,label:'твой веер'});});return;
          }
          if(step.rule!=='construct_parallel')return;
          const match=/^\s*aux_parallel\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)\s*$/.exec(step.claim);
          if(!match)return;const [,a,b,c,d,e]=match;
          if(!points[a]||!points[b]||!points[c]||d===e||points[d]||points[e]||!(spec.freshPoints||[]).includes(d)||!(spec.freshPoints||[]).includes(e))return;
          const u=[points[c][0]-points[b][0],points[c][1]-points[b][1]];points[d]=points[a].map((value,axis)=>value-u[axis]);points[e]=points[a].map((value,axis)=>value+u[axis]);segments.push({from:d,to:e,label:'твоя вспомогательная'});
        });diagram={...diagram,points,segments};
      }
      window.ReplayGeometryQuestion?.draw(diagramHost,diagram);
      if(!parts||!counterNames.length)return;
      const points={};counterNames.forEach(name=>{const pair=state.counterexample[name].map(raw=>window.ReplayFunctionExercise?.previewNumber(raw)??null);if(pair.every(value=>value!==null))points[name]=pair;});
      const segments=[];counterNames.forEach((name,index)=>{const next=counterNames[(index+1)%counterNames.length];if(points[name]&&points[next])segments.push({from:name,to:next});});
      const title=node('h3','Твой контрпример (правильность проверит сервер)');diagramHost.append(title);window.ReplayGeometryQuestion?.draw(diagramHost,{type:'quadrilateral',points,segments,notes:['Это только твои координаты; изображение не подтверждает истинность контрпримера.']});
    }
    function save(emit){answer.value=JSON.stringify(state);status.hidden=answer.value.length<=8192;status.textContent=status.hidden?'':'Сократи запись: общий предел8192 знака.';draw();if(emit)answer.dispatchEvent(new Event('input',{bubbles:true}));}
    function labelControl(parent,label,control){const wrapper=node('div',undefined,'function-field'),caption=node('label',label);control.id=id+'-control-'+(++controlNumber);caption.htmlFor=control.id;wrapper.append(caption,control);parent.append(wrapper);return control;}
    function area(parent,label,value,attribute,onchange,maxLength=240){const input=node('textarea',undefined,'field');input.value=value;input.maxLength=maxLength;input.setAttribute('aria-label',label);input.setAttribute(attribute[0],attribute[1]);input.setAttribute('data-graph-parameter',attribute[1]);labelControl(parent,label,input);listen(input,'input',()=>{if(!active())return;onchange(input.value);save(true);},true);return input;}
    function select(parent,label,value,options,attribute,onchange){const input=node('select',undefined,'field');input.required=true;input.setAttribute('aria-label',label);input.setAttribute(attribute[0],attribute[1]);[['','Выбери'],...options].forEach(([key,text])=>{const option=node('option',text);option.value=key;input.append(option);});input.value=options.some(([key])=>key===value)?value:'';labelControl(parent,label,input);listen(input,'change',()=>{if(!active())return;onchange(input.value);save(true);},true);return input;}
    function render(){
      dynamic.forEach(([element,event,fn])=>element.removeEventListener(event,fn));dynamic=[];editing.replaceChildren();
      if(parts){
        for(const [key,label] of [['premises','Условие: все посылки'],['conclusions','Заключение: все выводы'],['conversePremises','Условие ОБРАТНОГО утверждения'],['converseConclusions','Заключение ОБРАТНОГО утверждения']])area(editing,label,state[key].join('\n'),['data-proof-part',key],raw=>{state[key]=lines(raw);},960);
        select(editing,'Вид утверждения',state.category,[['axiom','Аксиома'],['definition','Определение'],['theorem','Теорема']],['data-proof-part','category'],value=>{state.category=value;});
        select(editing,'Обращение в указанном контексте',state.converseTruth,[['true','Истинно'],['false','Ложно']],['data-proof-part','converseTruth'],value=>{state.converseTruth=value;});
        if(counterNames.length){
          editing.append(node('h3','Собственный выпуклый контрпример'));
          const table=node('table',undefined,'data-table'),head=node('thead'),row=node('tr');['Точка','x','y'].forEach(text=>{const th=node('th',text);th.scope='col';row.append(th);});head.append(row);const body=node('tbody');
          counterNames.forEach(name=>{const tr=node('tr'),th=node('th',name);th.scope='row';tr.append(th);for(let axis=0;axis<2;axis++){const td=node('td'),input=node('input',undefined,'field');input.type='text';input.value=state.counterexample[name][axis];input.maxLength=32;input.required=true;input.setAttribute('aria-label',name+', '+(axis?'y':'x'));input.setAttribute('data-proof-counter',name+':'+axis);listen(input,'input',()=>{if(!active())return;state.counterexample[name][axis]=input.value;save(true);},true);td.append(input);tr.append(td);}body.append(tr);});table.append(head,body);editing.append(table);
        }
      }else{
        if(spec.allowAdditional){editing.append(node('p','Это УСЛОВНОЕ доказательство: самостоятельно добавь одно новое соответствующее равенство. Оно доступно как h1 и остаётся предпосылкой итогового вывода. Исходный неполный набор не становится достаточным сам по себе.','mathlab__result'));area(editing,'Твоё дополнительное условие h1',state.extra.join('\n'),['data-proof-extra','true'],raw=>{state.extra=lines(raw);});}
        state.steps.forEach((step,index)=>{
          const section=node('fieldset',undefined,'proof-step');section.append(node('legend','s'+(index+1)));
          select(section,'Правило s'+(index+1),step.rule,(spec.allowedRules||[]).map(rule=>[rule,rule]),['data-proof-rule',String(index)],value=>{step.rule=value;});
          area(section,'Ссылки (например g1; s2)',step.refs.join('; '),['data-proof-refs',String(index)],raw=>{step.refs=split(raw);},96);
          area(section,'Собственный вывод s'+(index+1),step.claim,['data-proof-claim',String(index)],raw=>{step.claim=raw;});
          area(section,order?'Рациональные коэффициенты для linear_combine (через ;)':metric?'Полиномиальные множители для polynomial_combine (через ;)':'Коэффициенты для combine, в порядке ссылок',step.weights.join('; '),['data-proof-weights',String(index)],raw=>{step.weights=metric?raw.split(';').map(value=>value.trim()).filter(Boolean):split(raw);},metric?960:160);
          const remove=node('button','Удалить s'+(index+1),'btn plain compact');remove.type='button';remove.setAttribute('data-proof-delete',String(index));listen(remove,'click',()=>{if(!active())return;state.steps.splice(index,1);if(!state.steps.length)state.steps.push({rule:'',refs:[],claim:'',weights:[]});render();save(true);},true);section.append(remove);editing.append(section);
        });
        const add=node('button','Добавить свой шаг','btn plain compact');add.type='button';add.disabled=state.steps.length>=32;add.setAttribute('data-proof-add','true');listen(add,'click',()=>{if(!active()||state.steps.length>=32)return;state.steps.push({rule:'',refs:[],claim:'',weights:[]});render();save(true);},true);editing.append(add,node('p','После удаления номера s изменятся. Ссылки остаются твоими: проверь их самостоятельно.','mathlab__result'));
        area(editing,'Итоговые ссылки на ВСЕ доказанные цели',state.final.join('; '),['data-proof-final','true'],raw=>{state.final=split(raw);},64);
      }
    }
    listen(reset,'click',()=>{if(!active())return;state=empty();render();save(true);});render();save(false);
    return ()=>{if(disposed)return;disposed=true;[...handlers,...dynamic].forEach(([element,event,fn])=>element.removeEventListener(event,fn));};
  }
  window.ReplayGeometryProof={mount};
})();
