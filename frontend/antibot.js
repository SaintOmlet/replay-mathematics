(() => {
  'use strict';
  const actions=new Set(['login','register','recover','change-password']);
  const base='/vendor/altcha/2.3.0/';
  // Fetch rejects with this explicit reason for expected lifecycle cancellation.
  // Real network errors remain Error objects and retain ALTCHA's normal logging.
  const cancellationReason=()=>({name:'AbortError',message:'Verification no longer needed.',expected:true});
  let loading;
  function loadWidget() {
    if(!loading)loading=import(base+'altcha.js').then(()=>import(base+'ru.js')).catch(error=>{loading=null;throw error;});
    return loading;
  }
  function mount(container,{action,onChange,load=loadWidget}) {
    if(!actions.has(action))throw new Error('Unknown verification action');
    let disposed=false,widget=null,payload='',loaded=false,requests=new AbortController();
    const status=document.createElement('p');status.className='muted antibot-status';status.setAttribute('role','status');status.textContent='Загрузка проверки безопасности…';container.append(status);
    const notify=value=>{if(!disposed)onChange(value);};
    const clear=()=>{payload='';notify(false);};
    const failure=()=>{if(disposed)return;clear();status.textContent='Проверка не загрузилась. Обнови страницу и попробуй ещё раз.';status.hidden=false;};
    const statechange=event=>{if(disposed)return;if(event.detail?.state!=='verified')clear();};
    const verified=event=>{
      if(disposed)return;
      const value=event.detail?.payload;
      payload=typeof value==='string'&&value.length>0&&value.length<=2048?value:'';
      notify(Boolean(payload));
    };
    const verify=()=>{try{Promise.resolve(widget.verify()).catch(failure);}catch(error){failure();}};
    const onload=()=>{
      if(disposed)return;loaded=true;status.hidden=true;
      try{widget.configure({customfetch:(url,options)=>fetch(url,{...options,signal:requests.signal})});verify();}catch(error){failure();}
    };
    const ready=Promise.resolve().then(load).then(()=>{
      if(disposed)return;
      widget=document.createElement('altcha-widget');
      for(const [key,value] of Object.entries({challengeurl:'/api/auth/challenge?action='+action,workerurl:base+'worker.js',auto:'off',workers:'1',name:'altcha',language:'ru',credentials:'same-origin',disableautofocus:'true',disablerefetchonexpire:'true'}))widget.setAttribute(key,value);
      widget.addEventListener('load',onload);widget.addEventListener('statechange',statechange);widget.addEventListener('verified',verified);
      container.append(widget);
    }).catch(failure);
    notify(false);
    return {
      ready,
      proof:()=>disposed?'':payload,
      reset() {
        if(disposed)return;clear();requests.abort(cancellationReason());requests=new AbortController();
        if(!loaded||!widget)return;
        try {widget.reset();verify();}catch(error){failure();}
      },
      dispose() {
        if(disposed)return;disposed=true;payload='';requests.abort(cancellationReason());
        if(widget){widget.removeEventListener('load',onload);widget.removeEventListener('statechange',statechange);widget.removeEventListener('verified',verified);try{if(loaded)widget.reset();}catch(error){/* Detached third-party components cannot block route cleanup. */}widget.remove();}
        status.remove();
      }
    };
  }
  window.ReplayAntibot=Object.freeze({mount});
})();
