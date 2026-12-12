"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const mount={innerHTML:"",addEventListener(){}};
const guide={window:{},document:{querySelector:()=>mount,querySelectorAll:()=>[]},localStorage:{getItem:()=>null},location:{hash:"#guide"}};
vm.createContext(guide);vm.runInContext(fs.readFileSync("frontend/guide.js","utf8"),guide);
const hosted=guide.window.ReplayGuide.content("browser"),local=guide.window.ReplayGuide.content("local");
assert.match(hosted,/история хранится на сервере отдельно для каждого профиля браузера/);
assert.match(hosted,/При очистке cookie доступ к прежней истории потеряется/);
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
  assert.equal(notice.hidden,false);assert.match(notice.textContent,/для этого браузера/);
  assert.equal(vm.runInContext("model.identity.mode",ctx),"browser");
  console.log("Hosted frontend PASS: identity bootstrap ordering and accurate browser/local data guidance");
})().catch(error=>{console.error(error);process.exitCode=1;});
