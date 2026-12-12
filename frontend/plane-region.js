(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',signs={lt:'<',le:'≤',gt:'>',ge:'≥'};
  // Arithmetic parser for preview only; no eval, Function or executable input.
  function expression(raw) {
    if(typeof raw!=='string'||!raw.trim()||raw.length>160)return null;
    const text=raw.replace(/−/g,'-').replace(/,/g,'.').replace(/\s/g,'');
    const tokens=text.match(/\d+(?:\.\d*)?|\.\d+|[xy()+*/^\-]/g)||[];
    if(tokens.join('')!==text||tokens.length>160)return null;
    let at=0,depth=0;
    function sum(){let n=product();while(['+','-'].includes(tokens[at])){const op=tokens[at++];n=[op,n,product()];}return n;}
    function product(){let n=unary();while(tokens[at]!==undefined&&!['+', '-',')'].includes(tokens[at])){const op=['*','/'].includes(tokens[at])?tokens[at++]:'*';n=[op,n,unary()];}return n;}
    function unary(){if(['+','-'].includes(tokens[at])){const op=tokens[at++];return op==='-'?['neg',unary()]:unary();}let n=atom();if(tokens[at]==='^'){at++;n=['^',n,unary()];}return n;}
    function atom(){const t=tokens[at++];if(t==='('){if(++depth>16)throw Error();const n=sum();if(tokens[at++]!==')')throw Error();depth--;return n;}if(['x','y'].includes(t))return[t];if(!t||!/^\d*\.?\d+$/.test(t))throw Error();return['number',Number(t)];}
    function evaluate(n,x,y){if(n[0]==='number')return n[1];if(n[0]==='x')return x;if(n[0]==='y')return y;if(n[0]==='neg')return-evaluate(n[1],x,y);const a=evaluate(n[1],x,y),b=evaluate(n[2],x,y);switch(n[0]){case'+':return a+b;case'-':return a-b;case'*':return a*b;case'/':return a/b;case'^':return Math.abs(b)<=12&&Number.isInteger(b)?a**b:NaN;}return NaN;}
    try{const tree=sum();if(at!==tokens.length)return null;return(x,y)=>evaluate(tree,x,y);}catch{return null;}
  }
  function mount(container,spec,answer) {
    const wrapper=document.createElement('section'),heading=document.createElement('h3');heading.textContent='Твоя область по введённым неравенствам';wrapper.append(heading);
    const help=document.createElement('p');help.className='mathlab__result';help.textContent='Заливка и границы строятся только из твоего ввода. Пунктир означает строгий знак; сплошная линия включает границу. Рисунок приближён; окно не ограничивает математическую область. Точная проверка — после сдачи.';wrapper.append(window.ReplayInputHelp?.prepare(help,'Введи неравенства: пунктир — строгая граница, сплошная — включённая.')||help);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 420');svg.setAttribute('role','img');wrapper.append(svg);
    const summary=document.createElement('p');summary.className='mathlab__result';summary.setAttribute('aria-live','polite');wrapper.append(summary);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise.mount(form,{...spec,kind:'plane_region'},answer);let disposed=false;
    function node(tag,attrs,text){const n=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>n.setAttribute(key,String(value)));if(text!==undefined)n.textContent=text;svg.append(n);return n;}
    function draw() {
      if(disposed)return;
      let values;try{values=JSON.parse(answer.value);}catch{values={};}
      const count=spec.boundaryCount,compiled=[],captions=[];
      for(let k=1;k<=count;k++){const fn=expression(values['boundary'+k]),op=values['sign'+k];if(!fn||!signs[op]){svg.replaceChildren();summary.textContent='Заполни все выражения границ и выбери знаки, чтобы увидеть свою область.';svg.setAttribute('aria-label',summary.textContent);return;}compiled.push({fn,op});captions.push(values['boundary'+k]+' '+signs[op]+' 0');}
      const given=Array.isArray(spec.window)&&spec.window.length===4&&spec.window.every(Number.isFinite)?spec.window:[-6,6,-6,6];
      let [xmin,xmax,ymin,ymax]=given;if(!(xmax>xmin&&ymax>ymin))return;
      const unit=Math.min(520/(xmax-xmin),340/(ymax-ymin)),cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
      const sx=x=>300+(x-cx)*unit,sy=y=>210-(y-cy)*unit;
      svg.replaceChildren();node('rect',{x:sx(xmin),y:sy(ymax),width:(xmax-xmin)*unit,height:(ymax-ymin)*unit,fill:'#f8faf6',stroke:'#b6beb4'});
      const N=48,dx=(xmax-xmin)/N,dy=(ymax-ymin)/N;
      const satisfied=(v,op)=>Number.isFinite(v)&&(op==='lt'?v<0:op==='le'?v<=0:op==='gt'?v>0:v>=0);
      let shade='';
      for(let i=0;i<N;i++)for(let j=0;j<N;j++){
        const x=xmin+(i+.5)*dx,y=ymin+(j+.5)*dy,tests=compiled.map(({fn,op})=>satisfied(fn(x,y),op));
        const inside=count===1||values.combine!=='or'?tests.every(Boolean):tests.some(Boolean);
        if(inside)shade+='M'+sx(xmin+i*dx)+','+sy(ymin+(j+1)*dy)+'h'+(dx*unit+.2)+'v'+(dy*unit+.2)+'h'+(-dx*unit-.2)+'Z';
      }
      node('path',{d:shade,fill:'#d6e8da','data-student-region':'true'});
      if(xmin<=0&&xmax>=0)node('line',{x1:sx(0),x2:sx(0),y1:sy(ymin),y2:sy(ymax),stroke:'#9aa397'});
      if(ymin<=0&&ymax>=0)node('line',{x1:sx(xmin),x2:sx(xmax),y1:sy(0),y2:sy(0),stroke:'#9aa397'});
      for(const [index,{fn,op}] of compiled.entries()){
        let path='';
        for(let i=0;i<N;i++)for(let j=0;j<N;j++){
          const x=xmin+i*dx,y=ymin+j*dy,points=[[x,y],[x+dx,y],[x+dx,y+dy],[x,y+dy]],v=points.map(p=>fn(...p)),crossings=[];
          for(let edge=0;edge<4;edge++){const next=(edge+1)%4,a=v[edge],b=v[next];if(!Number.isFinite(a)||!Number.isFinite(b)||a===b)continue;if((a<=0&&b>=0)||(a>=0&&b<=0)){const t=a/(a-b);crossings.push(points[edge].map((c,k)=>c+t*(points[next][k]-c)));}}
          if(crossings.length>=2)path+='M'+sx(crossings[0][0])+','+sy(crossings[0][1])+'L'+sx(crossings[1][0])+','+sy(crossings[1][1]);
        }
        node('path',{d:path,fill:'none',stroke:index?'#8d623f':'#315d78','stroke-width':2,'stroke-dasharray':['lt','gt'].includes(op)?'6 4':'none','data-student-boundary':index+1});
      }
      node('text',{x:20,y:405,'font-size':11},'x: '+xmin+'…'+xmax+'; y: '+ymin+'…'+ymax+'; одинаковый масштаб осей');
      summary.textContent=captions.join(values.combine==='or'?' ИЛИ ':' И ')+'. Твоя проекция: '+(values.projection||'не задана')+'.';svg.setAttribute('aria-label',summary.textContent+' Заливка приближённая, окно не часть условия.');
    }
    answer.addEventListener('input',draw);draw();
    return()=>{disposed=true;answer.removeEventListener('input',draw);disposeForm();};
  }
  window.ReplayPlaneRegion={mount,previewExpression:expression};
})();
