'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
class Element {
  constructor(tag){this.tag=tag;this.attributes={};this.events={};this.children=[];this.removed=false;this.resets=0;this.verifications=0;}
  setAttribute(key,value){this.attributes[key]=value;}
  append(child){this.children.push(child);}
  remove(){this.removed=true;}
  addEventListener(type,fn){this.events[type]=fn;}
  removeEventListener(type){delete this.events[type];}
  emit(type,detail){this.events[type]?.({detail});}
  reset(){this.resets++;this.emit('statechange',{state:'unverified'});}
  verify(){this.verifications++;return Promise.resolve();}
  configure(options){this.configuration=options;}
}
let fetchOptions;
const context={window:{},document:{createElement:tag=>new Element(tag)},Promise,Set,AbortController,fetch:async(url,options)=>{fetchOptions=options;return {};}};vm.createContext(context);vm.runInContext(fs.readFileSync('frontend/antibot.js','utf8'),context);
(async()=>{
  const host=new Element('div'),changes=[];
  const control=context.window.ReplayAntibot.mount(host,{action:'register',onChange:value=>changes.push(value),load:async()=>{}});
  assert.equal(control.proof(),'');assert.equal(changes.at(-1),false);await control.ready;
  const widget=host.children.find(node=>node.tag==='altcha-widget');assert(widget);
  assert.equal(widget.attributes.challengeurl,'/api/auth/challenge?action=register');assert.equal(widget.attributes.workerurl,'/vendor/altcha/2.3.0/worker.js');assert.equal(widget.attributes.workers,'1');assert.equal(widget.attributes.auto,'off');assert.equal(widget.attributes.disablerefetchonexpire,'true');assert.equal(widget.attributes.language,'ru');assert(!('test' in widget.attributes));
  widget.emit('load');assert.equal(host.children[0].hidden,true);assert.equal(widget.verifications,1,'Start only after cancelable fetch is configured');
  await widget.configuration.customfetch('/api/auth/challenge?action=register',{credentials:'same-origin'});const firstSignal=fetchOptions.signal;assert.equal(firstSignal.aborted,false);
  widget.emit('verified',{payload:'proof-one'});assert.equal(control.proof(),'proof-one');assert.equal(changes.at(-1),true);
  widget.emit('statechange',{state:'expired'});assert.equal(control.proof(),'');assert.equal(changes.at(-1),false);
  widget.emit('verified',{payload:'proof-two'});control.reset();assert.equal(control.proof(),'');assert.equal(widget.verifications,2);assert.equal(widget.resets,1);assert.equal(firstSignal.aborted,true,'Retry aborts any older pending challenge fetch');
  await widget.configuration.customfetch('/api/auth/challenge?action=register',{});const secondSignal=fetchOptions.signal;
  control.dispose();assert.equal(secondSignal.aborted,true,'Leaving the form aborts a pending HTTP challenge before it can launch another worker');assert.equal(widget.removed,true);assert.equal(widget.resets,2,'Disposal aborts an active worker');widget.emit('verified',{payload:'late-proof'});assert.equal(control.proof(),'');
  let release;const slowHost=new Element('div'),slow=context.window.ReplayAntibot.mount(slowHost,{action:'login',onChange(){},load:()=>new Promise(resolve=>release=resolve)});await Promise.resolve();slow.dispose();release();await slow.ready;assert.equal(slowHost.children.length,1,'Leaving a route before import finishes never mounts a worker');
  const failedHost=new Element('div'),failed=context.window.ReplayAntibot.mount(failedHost,{action:'recover',onChange(){},load:async()=>{throw new Error('Network unavailable');}});await failed.ready;assert.match(failedHost.children[0].textContent,/не загрузилась/);assert.equal(failed.proof(),'');
  // Exercise actual Fetch cancellation instead of a mock promise: a data URL
  // keeps the test deterministic and makes no request to any external service.
  context.fetch=(url,options)=>{fetchOptions=options;return fetch('data:text/plain,unused',options);};
  const nativeHost=new Element('div'),native=context.window.ReplayAntibot.mount(nativeHost,{action:'login',onChange(){},load:async()=>{}});await native.ready;
  const nativeWidget=nativeHost.children.find(node=>node.tag==='altcha-widget');nativeWidget.emit('load');
  const beforeReset=nativeWidget.configuration.customfetch('/api/auth/challenge?action=login',{}),resetSignal=fetchOptions.signal;native.reset();
  await assert.rejects(beforeReset,error=>error===resetSignal.reason&&error.name==='AbortError'&&error.expected===true,'Reset really aborts Fetch with its explicit lifecycle reason');assert(!(resetSignal.reason instanceof Error));
  const beforeDispose=nativeWidget.configuration.customfetch('/api/auth/challenge?action=login',{}),disposeSignal=fetchOptions.signal;native.dispose();
  await assert.rejects(beforeDispose,error=>error===disposeSignal.reason,'Disposal really aborts Fetch rather than manufacturing a response or leaving a pending promise');assert.notEqual(resetSignal.reason,disposeSignal.reason,'Each cancellation has its own record that native Fetch may annotate');
  const realError=new TypeError('Failed to fetch');context.fetch=async()=>{throw realError;};
  const errorHost=new Element('div'),errorControl=context.window.ReplayAntibot.mount(errorHost,{action:'login',onChange(){},load:async()=>{}});await errorControl.ready;
  const errorWidget=errorHost.children.find(node=>node.tag==='altcha-widget');errorWidget.emit('load');
  await assert.rejects(errorWidget.configuration.customfetch('/api/auth/challenge?action=login',{}),error=>error===realError,'Genuine fetch errors are forwarded unchanged');errorControl.dispose();
  // Check the logging distinction against the actual pinned vendor function.
  const vendor=fs.readFileSync('frontend/vendor/altcha/2.3.0/altcha.js','utf8'),loggerSource=vendor.match(/function x\(\.\.\.r\) \{[\s\S]*?\n  \}/)?.[0];assert(loggerSource);
  const operationalErrors=[];const vendorLogger=vm.runInNewContext('('+loggerSource+')',{Error,h:()=>false,Ye:()=> 'altcha',console:{error:(...args)=>operationalErrors.push(args),log(){}}});
  vendorLogger(disposeSignal.reason);assert.equal(operationalErrors.length,0,'An expected lifecycle cancellation is not an operational error in ALTCHA');vendorLogger(realError);assert.equal(operationalErrors.length,1,'Actual operational errors keep their original vendor console logging');
  assert.throws(()=>context.window.ReplayAntibot.mount(new Element('div'),{action:'arbitrary',onChange(){}}),/Unknown/);
  const root='frontend/vendor/altcha/2.3.0/',manifest=JSON.parse(fs.readFileSync(root+'manifest.json','utf8'));assert.equal(manifest.version,'2.3.0');assert.equal(manifest.license,'MIT');
  for(const [name,hash] of Object.entries(manifest.files))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(root+name)).digest('hex'),hash, name+' must match the verified official package');
  assert.match(fs.readFileSync(root+'LICENSE.txt','utf8'),/MIT License/);
  assert(!fs.readFileSync('frontend/index.html','utf8').includes('cdn.jsdelivr.net'));
  console.log('ALTCHA frontend PASS: lifecycle, mandatory proof, expiry, one worker, abort, failed loading, pinned assets and local-only loading');
})().catch(error=>{console.error(error);process.exitCode=1;});
