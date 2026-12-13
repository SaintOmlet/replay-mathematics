(() => {
  'use strict';
  const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const titles={login:'Войти',register:'Создать аккаунт',recover:'Восстановить доступ',account:'Твой аккаунт'};
  function render(mode,identity={}) {
    if(!titles[mode])mode='login';
    if(!identity.authAvailable)return '<header class="page-heading"><h1 tabindex="-1">Аккаунт</h1></header><p>В этой локальной версии вход не используется.</p><a class="btn secondary" href="#topics">К темам</a>';
    const protectionRequired=identity.altchaRequired!==false;
    if(mode==='account'&&!identity.account)mode='login';
    const username=identity.account?.username||'';
    const userField='<label class="setting">Логин<input class="field" name="username" autocomplete="username" minlength="3" maxlength="32" autocapitalize="none" spellcheck="false" required></label>';
    const password=(label,name,autocomplete)=>'<label class="setting">'+label+'<span class="password-field"><input class="field" type="password" spellcheck="false" name="'+name+'" autocomplete="'+autocomplete+'" minlength="'+(autocomplete==='current-password'?1:12)+'" maxlength="128" required><button type="button" class="password-toggle" data-password="'+name+'" aria-label="Показать пароль" aria-pressed="false">Показать</button></span></label>';
    let fields='',tail='',submit=titles[mode];
    if(mode==='account') {
      fields='<p class="account-name">'+esc(username)+'</p>'+password('Текущий пароль','currentPassword','current-password')+password('Новый пароль','newPassword','new-password');
      submit='Сменить пароль';tail='<button class="btn secondary" id="account-logout" type="button">Выйти</button>';
    } else {
      fields=userField;
      if(mode==='recover')fields+='<label class="setting">Резервный код<input class="field" name="recoveryCode" autocomplete="off" spellcheck="false" maxlength="128" required></label>';
      fields+=password(mode==='recover'?'Новый пароль':'Пароль',mode==='recover'?'newPassword':'password',mode==='login'?'current-password':'new-password');
      if(mode!=='login')fields+='<small class="muted">Не меньше 12 символов. Можно использовать фразу из нескольких слов.</small>';
      if(mode==='register')fields+='<label class="setting">Повтори пароль<input class="field" type="password" name="confirmation" autocomplete="new-password" maxlength="128" required></label><small class="muted">Логин: от 3 до 32 латинских букв, цифр или _. Начни с буквы.</small>';
      tail=mode==='login'?'<a class="text-link" href="#register">Создать аккаунт</a><a class="text-link" href="#recover">Забыл пароль</a>':'<a class="text-link" href="#login">Уже есть аккаунт</a>';
    }
    return '<div class="account-page"><header class="page-heading"><h1 tabindex="-1">'+titles[mode]+'</h1></header><div id="account-content"><form id="account-form" method="post" action="/api/auth/'+(mode==='account'?'change-password':mode)+'" class="stack" data-account-mode="'+mode+'">'+fields+
      (protectionRequired?'<div id="account-antibot" class="account-antibot"></div>':'')+'<p id="account-error" role="alert" hidden></p><button class="btn primary" type="submit"'+(protectionRequired?' disabled':'')+'>'+submit+'</button></form><div class="account-links">'+tail+'</div></div></div>';
  }
  function mount(host,{mode,request,onIdentity,onDone}) {
    const form=host.querySelector('#account-form');if(!form)return()=>{};
    mode=form.dataset.accountMode;
    let disposed=false,busy=false,proofReady=false,antibot=null;const handlers=[];
    const security=host.querySelector('#account-antibot'),submit=form.querySelector('[type=submit]');
    const updateSubmit=()=>{submit.disabled=busy||Boolean(security&&!proofReady);};
    const listen=(node,type,fn)=>{if(node){node.addEventListener(type,fn);handlers.push([node,type,fn]);}};
    function showError(text) {const error=host.querySelector('#account-error');if(error){error.textContent=text;error.hidden=false;}}
    if(security) {
      updateSubmit();
      if(window.ReplayAntibot)antibot=window.ReplayAntibot.mount(security,{action:mode==='account'?'change-password':mode,onChange:ready=>{if(disposed)return;proofReady=ready;updateSubmit();}});
      else showError('Проверка безопасности не загрузилась. Обнови страницу.');
    }
    function recovery(value) {
      const content=host.querySelector('#account-content');if(!content)return;
      if(antibot)antibot.dispose();
      content.innerHTML='<section class="recovery-result"><h2>Сохрани резервный код</h2><p>Он поможет вернуть доступ, если забудешь пароль. Код показывается только сейчас.</p><code class="recovery-code"></code><div class="actions"><button class="btn secondary" id="save-recovery" type="button">Скачать код</button><button class="btn primary" id="account-done" type="button">К занятиям</button></div></section>';
      content.querySelector('.recovery-code').textContent=value.recoveryCode;
      listen(content.querySelector('#save-recovery'),'click',()=>{
        const blob=new Blob(['Replay Mathematics\nЛогин: '+value.account.username+'\nРезервный код: '+value.recoveryCode+'\nХрани этот файл отдельно от пароля.\n'],{type:'text/plain;charset=utf-8'});
        const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download='replay-recovery.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      });
      listen(content.querySelector('#account-done'),'click',onDone);
      content.querySelector('#account-done').focus();
    }
    listen(form,'submit',async event=>{
      event.preventDefault();if(busy||disposed)return;
      const values=Object.fromEntries(new FormData(form));
      if(mode==='register'&&values.password!==values.confirmation){showError('Пароли не совпали.');return;}
      const proof=antibot?.proof()||'';
      if(security&&(!proofReady||!proof)){showError('Подожди завершения проверки безопасности.');return;}
      const path=mode==='account'?'change-password':mode;
      const payload=mode==='account'?{currentPassword:values.currentPassword,newPassword:values.newPassword}:mode==='recover'?{username:values.username,recoveryCode:values.recoveryCode,newPassword:values.newPassword}:{username:values.username,password:values.password};
      if(security)payload.altcha=proof;
      busy=true;updateSubmit();
      try {
        const result=await request('auth/'+path,payload);
        if(!disposed)form.reset();
        await onIdentity(result,{stale:disposed});if(disposed)return;
        if(result.recoveryCode)recovery(result);else onDone();
      } catch(error){if(!disposed)showError(error.message);}
      finally {busy=false;if(!disposed&&antibot)antibot.reset();updateSubmit();}
    });
    for(const button of host.querySelectorAll('[data-password]'))listen(button,'click',()=>{
      const input=form.elements.namedItem(button.dataset.password),show=input.type==='password';input.type=show?'text':'password';button.textContent=show?'Скрыть':'Показать';button.setAttribute('aria-pressed',String(show));button.setAttribute('aria-label',show?'Скрыть пароль':'Показать пароль');
    });
    listen(host.querySelector('#account-logout'),'click',async event=>{
      if(busy||disposed)return;busy=true;const button=event.currentTarget;button.disabled=true;
      try{const value=await request('auth/logout',{});await onIdentity(value,{stale:disposed});if(!disposed)onDone();}
      catch(error){if(!disposed)showError(error.message);}
      finally{busy=false;button.disabled=false;}
    });
    return()=>{disposed=true;if(antibot)antibot.dispose();for(const [node,type,fn] of handlers)node.removeEventListener(type,fn);for(const input of host.querySelectorAll('input[name=password],input[name=currentPassword],input[name=newPassword],input[name=confirmation],input[name=recoveryCode]'))input.value='';};
  }
  window.ReplayAccount=Object.freeze({render,mount});
})();
