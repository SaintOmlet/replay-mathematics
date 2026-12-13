'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context={window:{},FormData:class {constructor(form){return new Map(Object.entries(form.values));}},setTimeout,Blob,URL};
vm.createContext(context);vm.runInContext(fs.readFileSync('frontend/account.js','utf8'),context);
const ui=context.window.ReplayAccount;
const login=ui.render('login',{authAvailable:true});assert.match(login,/autocomplete="current-password"/);assert.doesNotMatch(login,/type="email"/);
assert.match(login,/method="post" action="\/api\/auth\/login"/,'Native fallback must never put passwords in the URL');
const register=ui.render('register',{authAvailable:true});assert.match(register,/minlength="12"/);assert.match(register,/name="confirmation"/);
assert.doesNotMatch(ui.render('account',{authAvailable:true,account:{username:'<script>'}}),/<script>/);
assert.match(ui.render('account',{authAvailable:true,account:null}),/data-account-mode="login"/);
function fixture(mode='login') {
  const button={disabled:false},error={hidden:true,textContent:''},secret={value:'do not retain'};
  const form={dataset:{accountMode:mode},values:{username:'student',password:'long test phrase'},events:{},reset(){secret.value='';},querySelector:()=>button,addEventListener(type,fn){this.events[type]=fn;},removeEventListener(type){delete this.events[type];}};
  const host={querySelector(selector){return selector==='#account-form'?form:selector==='#account-error'?error:null;},querySelectorAll(selector){return selector==='[data-password]'?[]:[secret];}};
  return {host,form,button,error,secret};
}
(async()=>{
  let changed=0,done=0,captured;
  const f=fixture();const dispose=ui.mount(f.host,{mode:'account',request:async(path,payload)=>{captured={path,payload};return{account:{username:'student'}};},onIdentity:async()=>changed++,onDone:()=>done++});
  await f.form.events.submit({preventDefault(){}});
  assert.equal(captured.path,'auth/login','A guest opening #account gets an actual login form');assert.equal(changed,1);assert.equal(done,1);assert.equal(f.secret.value,'');dispose();
  const g=fixture('register');g.form.values.confirmation='different';let requests=0;
  ui.mount(g.host,{request:async()=>requests++,onIdentity:async()=>{},onDone(){}});await g.form.events.submit({preventDefault(){}});assert.equal(requests,0);assert.match(g.error.textContent,/не совпали/);
  const h=fixture();let resolve;let stale=0;
  let lateOptions;
  const cleanup=ui.mount(h.host,{request:()=>new Promise(r=>resolve=r),onIdentity:async(value,options)=>{stale++;lateOptions=options;},onDone:()=>stale++});const pending=h.form.events.submit({preventDefault(){}});cleanup();resolve({account:{username:'student'}});await pending;assert.equal(stale,1,'Cookie-changing success must synchronize identity even after leaving the form');assert.equal(lateOptions.stale,true);assert.equal(h.secret.value,'');
  console.log('Account UI PASS: guest route, password confirmation, late cookie synchronization and secret cleanup');
})().catch(error=>{console.error(error);process.exitCode=1;});
