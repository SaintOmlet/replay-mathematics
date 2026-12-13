"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const mount={innerHTML:"",addEventListener(){}};
const guide={window:{},document:{querySelector:()=>mount,querySelectorAll:()=>[]},localStorage:{getItem:()=>null},location:{hash:"#guide"}};
vm.createContext(guide);vm.runInContext(fs.readFileSync("frontend/guide.js","utf8"),guide);
const hosted=guide.window.ReplayGuide.content("browser"),local=guide.window.ReplayGuide.content("local");
assert.match(hosted,/история привязана к этому браузеру/);
assert.match(hosted,/При очистке cookie доступ к ней потеряется/);
const account=guide.window.ReplayGuide.content({mode:'browser',authAvailable:true});
assert.match(account,/открыть свой прогресс на другом устройстве/);
assert.match(account,/резервный код/);
assert.doesNotMatch(hosted,/Историю хранит локальный файл/);
assert.match(local,/Историю хранит локальный файл data\/study.sqlite3/);

const notice={hidden:true,textContent:""},calls=[];
const page={querySelector:()=>null,querySelectorAll:()=>[]};
const ctx={window:{},document:{querySelector:s=>s==="#page"?page:s==="#storage-notice"?notice:s===".skip"?{addEventListener(){}}:{hidden:true}},
  location:{hash:"#home"},addEventListener(){},Intl,Date,console,sessionStorage:{getItem:()=>null}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync("frontend/app.js","utf8").replace(/\ninit\(\);\s*$/,"\n"),ctx);
ctx.calls=calls;
vm.runInContext("request=async path=>{calls.push(path);return path==='identity'?{mode:'browser'}:{topics:[]};};route=async()=>calls.push('route');",ctx);
(async()=>{
  await vm.runInContext("init()",ctx);
  assert.deepEqual(calls,["identity","catalog","route"],"Identity must exist before any progress/session route");
  assert.equal(notice.hidden,true,'A permanent storage banner must not clutter every page');
  assert.equal(vm.runInContext("model.identity.mode",ctx),"browser");
  calls.length=0;
  vm.runInContext("request=async path=>{calls.push(path);if(path==='identity')throw Error('Guest quota');return path==='auth/me'?{mode:'browser',authAvailable:true,account:null,guestAvailable:false}:{topics:[]};};",ctx);
  await vm.runInContext('init()',ctx);
  assert.deepEqual(calls,['identity','auth/me','catalog','route'],'A full guest pool must still allow account sign-in bootstrap');
  const before=vm.runInContext('routeVersion',ctx);
  await vm.runInContext("changeIdentity({mode:'browser',authAvailable:true,altchaRequired:true,account:{username:'student'},recoveryCode:'must-not-persist'})",ctx);
  assert.equal(vm.runInContext('routeVersion',ctx),before+1,'Identity change invalidates old-user page requests');
  assert.equal(vm.runInContext('model.identity.recoveryCode',ctx),undefined);
  assert.equal(vm.runInContext('model.identity.altchaRequired',ctx),true,'Account changes preserve server captcha requirements');
  assert.equal(vm.runInContext('session',ctx),null);
  console.log("Hosted frontend PASS: identity bootstrap ordering and accurate browser/local data guidance");
})().catch(error=>{console.error(error);process.exitCode=1;});
