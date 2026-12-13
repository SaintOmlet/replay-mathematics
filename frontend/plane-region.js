(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg',signs={lt:'<',le:'≤',gt:'>',ge:'≥'};
  let sequence=0;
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
    const wrapper=document.createElement('section'),heading=document.createElement('h3');heading.textContent='Твой график';wrapper.append(heading);
    const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','function-plot');svg.setAttribute('viewBox','0 0 600 360');svg.setAttribute('role','img');wrapper.append(svg);
    const summary=document.createElement('p');summary.className='mathlab__result';summary.setAttribute('aria-live','polite');wrapper.append(summary);
    const form=document.createElement('div');wrapper.append(form);container.replaceChildren(wrapper);
    const disposeForm=window.ReplayFunctionExercise.mount(form,{...spec,kind:'plane_region'},answer);
    let disposed=false,navigation=null,currentPlot=null;
    const clipId='plane-region-clip-'+(++sequence);
    const validBounds=b=>Array.isArray(b)&&b.length===4&&b.every(Number.isFinite)&&
      [b[1]-b[0],b[3]-b[2]].every(span=>span>=1e-9&&span<=2e6);
    const initial=validBounds(spec.window)?spec.window:[-6,6,-6,6];
    const count=Number.isInteger(spec.boundaryCount)?Math.max(1,Math.min(4,spec.boundaryCount)):1;
    const fmt=value=>new Intl.NumberFormat('ru-RU',{maximumFractionDigits:3}).format(Math.abs(value)<1e-10?0:value);
    function node(tag,attrs,text,parent=svg){const n=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([key,value])=>n.setAttribute(key,String(value)));if(text!==undefined)n.textContent=text;parent.append(n);return n;}
    function tickStep(span){const order=10**Math.floor(Math.log10(span/7)),scaled=span/7/order;return (scaled<=1?1:scaled<=2?2:scaled<=5?5:10)*order;}
    function draw() {
      if(disposed)return;
      let values;try{values=JSON.parse(answer.value);if(!values||typeof values!=='object'||Array.isArray(values))values={};}catch{values={};}
      const compiled=[],captions=[];
      for(let k=1;k<=count;k++){
        const fn=expression(values['boundary'+k]),op=values['sign'+k];
        if(fn&&Object.hasOwn(signs,op)){compiled.push({fn,op,index:k});captions.push(values['boundary'+k]+' '+signs[op]+' 0');}
      }
      const view=navigation?.view();
      const [xmin,xmax,ymin,ymax]=view?[view.xmin,view.xmax,view.ymin,view.ymax]:initial;
      const unit=Math.min(540/(xmax-xmin),300/(ymax-ymin)),cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
      const sx=x=>310+(x-cx)*unit,sy=y=>170-(y-cy)*unit;
      const left=sx(xmin),top=sy(ymax),width=(xmax-xmin)*unit,height=(ymax-ymin)*unit;
      const rect=svg.getBoundingClientRect?.(),scale=rect?Math.min(rect.width/600,rect.height/360):1;
      const tickFont=Math.min(24,Math.max(11,11/Math.max(.1,scale)));
      currentPlot={getBounds:()=>({xmin,xmax,ymin,ymax}),coordinates:(px,py)=>{
        const rect=svg.getBoundingClientRect(),scale=Math.max(.0001,Math.min(rect.width/600,rect.height/360));
        const x=(px-(rect.width-600*scale)/2)/scale,y=(py-(rect.height-360*scale)/2)/scale;
        return[cx+(x-310)/unit,cy-(y-170)/unit];
      }};
      svg.replaceChildren();
      node('rect',{x:left,y:top,width,height,fill:'#fff',stroke:'#cbd2c9','data-region-frame':'true'});
      const defs=node('defs',{}),clip=node('clipPath',{id:clipId},undefined,defs);
      node('rect',{x:left,y:top,width,height},undefined,clip);
      const layers=node('g',{'clip-path':'url(#'+clipId+')'});
      for(const axis of ['x','y']){
        const min=axis==='x'?xmin:ymin,max=axis==='x'?xmax:ymax,step=tickStep(max-min);
        const first=Math.ceil(min/step)*step;
        for(let i=0;i<20&&first+i*step<=max+step*1e-9;i++){
          const value=first+i*step;
          node('line',axis==='x'?{x1:sx(value),x2:sx(value),y1:top,y2:top+height,stroke:'#e5e9e2','data-region-grid':'x'}:{x1:left,x2:left+width,y1:sy(value),y2:sy(value),stroke:'#e5e9e2','data-region-grid':'y'},undefined,layers);
          node('text',axis==='x'?{x:sx(value),y:top+height+Math.max(18,tickFont),'text-anchor':'middle','font-size':tickFont,fill:'#5e665b','data-region-tick':'x'}:{x:left-8,y:sy(value)+tickFont/3,'text-anchor':'end','font-size':tickFont,fill:'#5e665b','data-region-tick':'y'},fmt(value));
        }
      }
      const N=56,dx=(xmax-xmin)/N,dy=(ymax-ymin)/N;
      const satisfied=(v,op)=>Number.isFinite(v)&&(op==='lt'?v<0:op==='le'?v<=0:op==='gt'?v>0:v>=0);
      let shade='';
      const ready=compiled.length===count&&(count===1||['and','or'].includes(values.combine));
      if(ready){
        for(let i=0;i<N;i++)for(let j=0;j<N;j++){
          const x=xmin+(i+.5)*dx,y=ymin+(j+.5)*dy,tests=compiled.map(({fn,op})=>satisfied(fn(x,y),op));
          const inside=count===1||values.combine==='and'?tests.every(Boolean):tests.some(Boolean);
          if(inside)shade+='M'+sx(xmin+i*dx)+','+sy(ymin+(j+1)*dy)+'h'+(dx*unit+.2)+'v'+(dy*unit+.2)+'h'+(-dx*unit-.2)+'Z';
        }
        node('path',{d:shade,fill:'#b6d4bd','fill-opacity':.65,'data-student-region':'true'},undefined,layers);
      }
      if(xmin<=0&&xmax>=0)node('line',{x1:sx(0),x2:sx(0),y1:top,y2:top+height,stroke:'#8c9686','data-region-axis':'y'},undefined,layers);
      if(ymin<=0&&ymax>=0)node('line',{x1:left,x2:left+width,y1:sy(0),y2:sy(0),stroke:'#8c9686','data-region-axis':'x'},undefined,layers);
      node('text',{x:left+width-3,y:top+height+34,'text-anchor':'end','font-size':Math.max(13,tickFont)},'x');
      node('text',{x:left-20,y:top+10,'text-anchor':'end','font-size':Math.max(13,tickFont)},'y');
      for(const {fn,op,index} of compiled){
        let path='';
        for(let i=0;i<N;i++)for(let j=0;j<N;j++){
          const x=xmin+i*dx,y=ymin+j*dy,points=[[x,y],[x+dx,y],[x+dx,y+dy],[x,y+dy]],v=points.map(p=>fn(...p)),crossings=[];
          for(let edge=0;edge<4;edge++){
            const next=(edge+1)%4,a=v[edge],b=v[next];if(!Number.isFinite(a)||!Number.isFinite(b)||a===b)continue;
            if((a<=0&&b>=0)||(a>=0&&b<=0)){
              const edgePoint=t=>points[edge].map((c,k)=>c+t*(points[next][k]-c));
              let lo=0,hi=1,fa=a,fb=b,finite=true;
              // Refinement distinguishes continuous roots from sign changes at poles.
              if(a!==0&&b!==0)for(let pass=0;pass<12;pass++){
                const middle=(lo+hi)/2,fm=fn(...edgePoint(middle));
                if(!Number.isFinite(fm)){finite=false;break;}
                if(fm===0){lo=hi=middle;fa=fb=0;break;}
                if((fa<0)===(fm<0)){lo=middle;fa=fm;}else{hi=middle;fb=fm;}
              }
              const t=a===0?0:b===0?1:fa===fb?lo:lo+(hi-lo)*fa/(fa-fb),point=edgePoint(t),at=fn(...point);
              // Do not draw an asymptote as a root when a sign changes across a pole.
              if(!finite||!Number.isFinite(at)||Math.abs(at)>Math.max(1e-9,Math.min(Math.abs(a),Math.abs(b))*.001))continue;
              if(!crossings.some(p=>Math.abs(p[0]-point[0])+Math.abs(p[1]-point[1])<1e-10))crossings.push(point);
            }
          }
          const segment=(a,b)=>{path+='M'+sx(a[0])+','+sy(a[1])+'L'+sx(b[0])+','+sy(b[1]);};
          if(crossings.length===2)segment(crossings[0],crossings[1]);
          else if(crossings.length===4){
            if((fn(x+dx/2,y+dy/2)>=0)===(v[0]>=0)){segment(crossings[0],crossings[1]);segment(crossings[2],crossings[3]);}
            else{segment(crossings[0],crossings[3]);segment(crossings[1],crossings[2]);}
          }
        }
        node('path',{d:path,fill:'none',stroke:index===1?'#315d78':'#8d623f','stroke-width':2,'stroke-dasharray':['lt','gt'].includes(op)?'6 4':'none','data-student-boundary':index},undefined,layers);
      }
      summary.textContent=ready?'Область построена.':compiled.length?'Добавь остальные границы и выбери знаки.':'Задай границу ниже.';
      svg.setAttribute('aria-label','Координатная плоскость. '+(captions.length?captions.join(values.combine==='or'?' ИЛИ ':' И ')+'. ':'')+summary.textContent+(values.projection?' Проекция: '+values.projection+'.':'')+' Рисунок приближённый.');
      navigation?.refresh();
    }
    answer.addEventListener('input',draw);draw();
    if(window.MathLab?.mountViewport){
      navigation=window.MathLab.mountViewport(svg,{getPlot:()=>currentPlot,redraw:draw,container:wrapper,
        canStart:()=>!disposed&&!answer.disabled&&!Array.from(form.children||[]).some(child=>child.tagName==='FIELDSET'&&child.disabled)});
      navigation.refresh();
    }
    return()=>{disposed=true;answer.removeEventListener('input',draw);navigation?.destroy();disposeForm();};
  }
  window.ReplayPlaneRegion={mount,previewExpression:expression};
})();
