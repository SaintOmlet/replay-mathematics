'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
(async()=>{
  const salt='official-worker-interop?expires=2000000000&action=login&',number=37;
  const challenge={algorithm:'SHA-256',challenge:crypto.createHash('sha256').update(salt+number).digest('hex'),salt,signature:'0'.repeat(64),maxNumber:64};
  let received;
  const result=new Promise(resolve=>{received=resolve;});
  const context={crypto:crypto.webcrypto,TextEncoder,TextDecoder,Uint8Array,AbortController,Date,atob,onmessage:null,self:{postMessage:received}};
  vm.createContext(context);vm.runInContext(fs.readFileSync('frontend/vendor/altcha/2.3.0/worker.js','utf8'),context);
  await context.onmessage({data:{type:'work',payload:challenge,start:0,max:challenge.maxNumber}});
  const solved=await result;assert.equal(solved.number,number);assert.equal(solved.worker,true);assert.equal(typeof solved.took,'number');
  assert.equal(crypto.createHash('sha256').update(challenge.salt+solved.number).digest('hex'),challenge.challenge);
  console.log('Official ALTCHA 2.3.0 worker PASS: SHA-256 v1 challenge interoperability with maxNumber bound');
})().catch(error=>{console.error(error);process.exitCode=1;});
