"use strict";
const assert = require("node:assert/strict");
const { environment, flush, config } = require("./test_desmos_widget.js");
const clone = value => JSON.parse(JSON.stringify(value));
const spec = {
  id:"lesson-lines", title:"Прямые", instructions:"Измени наклон прямой.",
  expressions:[{id:"line", latex:"y=2x+1"}],
  bounds:{left:-5,right:5,bottom:-5,top:5}, degreeMode:false,
};

function frameEnvironment({ narrow = false } = {}) {
  const env = environment({ source:"frontend/desmos-frame.js" });
  env.context.TextEncoder = TextEncoder;
  env.window.matchMedia = () => ({matches:narrow});
  const instances = [];
  env.instances = instances;
  env.installVendor = ({ enabled = true, constructorThrows = false, destructorThrows = false, invalidInstance = false,
    advanced = false, getterThrows = false, seedThrows = false, restoreThrows = false, observeThrows = false, missingMethod = null } = {}) => {
    env.window.Desmos = {
      enabledFeatures:{GraphingCalculator:enabled},
      GraphingCalculator(element, options) {
        if (constructorThrows) throw new Error("constructor failure");
        if (invalidInstance) return {};
        const instance = {element, options, destroyed:0, calls:[], observers:new Map(), state:{version:1,expressions:{list:[]}},
          get graphpaperBounds() {return {mathCoordinates:this.state.graph};},
          destroy() { this.destroyed++; if (destructorThrows) throw new Error("destructor failure"); },
          change(value, isUserInitiated = true) {
            this.state = clone(value);
            [...this.observers.values()].forEach(callback => callback("change", {isUserInitiated}));
          },
        };
        if (advanced) Object.assign(instance, {
          setExpressions(expressions) {
            this.calls.push(["setExpressions", clone(expressions)]);
            if (seedThrows) throw new Error("method denied");
            this.state.expressions.list = clone(expressions);
          },
          setMathBounds(bounds) { if(this.boundsThrows)throw new Error("bounds unavailable");this.calls.push(["setMathBounds",clone(bounds)]); this.state.graph = clone(bounds); },
          getState() { this.calls.push(["getState"]); if (this.getStateThrows) throw new Error("snapshot failure"); return this.state; },
          setState(value) {
            this.calls.push(["setState",clone(value)]);
            if (restoreThrows) { this.state = {partlyChanged:true}; throw new Error("invalid saved state"); }
            this.state = clone(value);
          },
          observeEvent(name, callback) {
            this.calls.push(["observeEvent",name]);
            if (observeThrows) throw new Error("observer denied");
            this.observers.set(name,callback);
          },
          unobserveEvent(name) { this.calls.push(["unobserveEvent",name]); this.observers.delete(name); },
        });
        if (missingMethod) delete instance[missingMethod];
        instances.push(instance);
        return getterThrows ? new Proxy(instance, {get(target,name) {
          if (name === "setExpressions") throw new Error("unsupported property access");
          return target[name];
        }}) : instance;
      },
    };
  };
  env.send = data => env.message(data,env.frameParent,"https://replay.example");
  env.init = (override = {}) => env.send({type:"replay-desmos-init", version:config.version, apiKey:config.apiKey, revision:0, spec:clone(spec), draft:null, ...override});
  env.types = () => env.frameParent.sent.map(message => message.data.type);
  env.messages = type => env.frameParent.sent.filter(message => message.data.type === type).map(message => message.data);
  env.start = (vendor = {}, init = {}) => { env.init(init); env.installVendor(vendor); env.scripts()[0].emit("load"); return env.instances.at(-1); };
  return env;
}

async function run() {
  {
    const env=frameEnvironment(),instance=env.start({advanced:true},{spec});
    assert.equal(instance.options.lockViewport,false);assert.equal(instance.options.zoomButtons,true);
    const expressions=clone(instance.state.expressions),seeds=instance.calls.filter(call=>call[0]==='setExpressions').length;
    env.send({type:'replay-desmos-view',revision:0,mode:'wide'});
    assert.deepEqual(instance.state.graph,{left:-50,right:50,bottom:-50,top:50});
    assert.deepEqual(instance.state.expressions,expressions,'Camera must preserve the learner expressions');
    assert.equal(instance.calls.filter(call=>call[0]==='setExpressions').length,seeds);
    assert.deepEqual(clone(env.messages('replay-desmos-draft').at(-1).state.graph),instance.state.graph,'Camera is included in the saved graph');
    for(const [mode,expected] of [['right',{left:-25,right:75,bottom:-50,top:50}],['up',{left:-25,right:75,bottom:-25,top:75}],['left',{left:-50,right:50,bottom:-25,top:75}],['down',{left:-50,right:50,bottom:-50,top:50}]]) {
      env.send({type:'replay-desmos-view',revision:0,mode});assert.deepEqual(instance.state.graph,expected);
      assert.deepEqual(instance.state.expressions,expressions,'Panning preserves expressions');
    }
    const beforeForged=instance.calls.length;
    env.message({type:'replay-desmos-view',revision:0,mode:'right'},{},'https://replay.example');
    env.send({type:'replay-desmos-view',revision:9,mode:'up'});
    assert.equal(instance.calls.length,beforeForged,'Forged or stale panning is ignored');
    const camera=clone(instance.state.graph);instance.state.graph={left:0,right:0,bottom:0,top:1};
    env.send({type:'replay-desmos-view',revision:0,mode:'right'});
    assert.equal(env.messages('replay-desmos-pan-unavailable').length,1);
    instance.state.graph=camera;
    const calls=instance.calls.length;
    for(const data of [{mode:'arbitrary'},{mode:'wide',revision:1},{mode:'wide',revision:'0'}])
      env.send({type:'replay-desmos-view',revision:0,...data});
    assert.equal(instance.calls.length,calls);
    env.send({type:'replay-desmos-view',revision:0,mode:'lesson'});
    assert.deepEqual(instance.state.graph,spec.bounds);
    instance.boundsThrows=true;
    env.send({type:'replay-desmos-view',revision:0,mode:'wide'});
    assert.equal(env.messages('replay-desmos-view-unavailable').length,1);
    assert.equal(instance.destroyed,0,'A camera capability failure must leave the calculator usable');
    env.window.emit('pagehide');
  }
  {
    const env = frameEnvironment();
    assert.deepEqual(env.types(),["replay-desmos-ready"]);
    assert.equal(env.frameParent.sent[0].origin,"https://replay.example");
    assert.equal(env.scripts().length,0);
    const valid = {type:"replay-desmos-init",version:config.version,apiKey:config.apiKey,spec};
    env.message(valid,{},"https://replay.example");
    env.message(valid,env.frameParent,"null");
    env.message(valid,env.frameParent,"https://evil.example");
    for (const malformed of [null,"init",123,{}, {type:"unknown"}]) env.send(malformed);
    assert.equal(env.scripts().length,0);
    env.init(); const script = env.scripts()[0]; assert.ok(script);
    assert.equal(script.src,"https://www.desmos.com/api/v1.12/calculator.js?apiKey=fake_test_key");
    assert.equal(script.referrerPolicy,"no-referrer");
    env.init(); assert.equal(env.scripts().length,1);
    env.send({type:"replay-desmos-reset"}); assert.equal(env.instances.length,0);
    env.installVendor(); script.emit("load"); await flush();
    assert.equal(env.instances.length,1);
    assert.deepEqual(clone(env.messages("replay-desmos-mounted").at(-1)), {type:"replay-desmos-mounted",revision:0,advanced:false,restored:false});
    const first = env.instances[0]; assert.equal(first.options.language,"ru");
    for (const option of ["images","pasteGraphLink","links"]) assert.equal(first.options[option],false);
    assert.equal(first.options.capExpressionSize,true);
    assert.equal(first.options.expressionsCollapsed,false);
    assert.deepEqual(first.calls,[],"Basic API must not pretend to seed or persist state");
    env.message({type:"replay-desmos-reset"},{},"https://replay.example");
    env.message({type:"replay-desmos-reset"},env.frameParent,"https://evil.example");
    assert.equal(first.destroyed,0);
    env.send({type:"replay-desmos-reset",revision:1});
    assert.equal(first.destroyed,1); assert.equal(env.instances.length,2);
    assert.equal(env.messages("replay-desmos-mounted").at(-1).revision,1);
    env.window.emit("pagehide");
    assert.equal(env.instances[1].destroyed,1); assert.equal(env.scripts().length,0); assert.equal(env.timers.size,0);
    assert.equal(env.window.listeners.get("message")?.size || 0,0);
    env.init(); env.send({type:"replay-desmos-reset"}); script.emit("load");
    assert.equal(env.instances.length,2);
  }
  for (const invalid of [{apiKey:""},{apiKey:"bad&query=value"},{apiKey:"x".repeat(257)},{apiKey:null},{version:"v0.0"},
      {revision:-1},{revision:1.5},{revision:1000001},{revision:"1"},
      {spec:[]},{spec:{}},{spec:{...spec,degreeMode:"false"}},
      {spec:{...spec,expressions:Array(21).fill(spec.expressions[0])}},
      {spec:{...spec,expressions:[{id:"a",latex:"x".repeat(1001)}]}},
      {spec:{...spec,expressions:[{id:"a",latex:"x"},{id:"a",latex:"y"}]}},
      {spec:{...spec,bounds:{left:1,right:1,bottom:-1,top:1}}},
      {spec:{...spec,bounds:{left:-Infinity,right:1,bottom:-1,top:1}}},
      {spec:{...spec,bounds:{left:-1,right:1000001,bottom:-1,top:1}}},
      {spec:{...spec,title:"x".repeat(201)}}, {spec:{...spec,instructions:"x".repeat(2001)}}]) {
    const env = frameEnvironment(); env.init(invalid);
    assert.equal(env.scripts().length,0); assert.equal(env.types().at(-1),"replay-desmos-error");
    assert.equal(env.frameParent.sent.some(message => JSON.stringify(message.data).includes(config.apiKey)),false);
    env.window.emit("pagehide");
  }
  for (const failure of ["error","timeout","missing API","disabled feature","constructor","invalid instance"]) {
    const env = frameEnvironment(); env.init(); const script = env.scripts()[0];
    if (failure === "error") script.emit("error");
    else if (failure === "timeout") {
      await env.advance(11999); assert.equal(env.types().at(-1),"replay-desmos-ready"); await env.advance(1);
    } else {
      if (failure !== "missing API") env.installVendor({enabled:failure !== "disabled feature",constructorThrows:failure === "constructor",invalidInstance:failure === "invalid instance"});
      script.emit("load");
    }
    assert.equal(env.types().at(-1),"replay-desmos-error",failure);
    assert.equal(env.scripts().length,0); assert.equal(env.timers.size,0);
    const before = env.instances.length; env.installVendor(); script.emit("load");
    assert.equal(env.instances.length,before);
    env.window.emit("pagehide");
  }
  {
    const env = frameEnvironment(); env.init(); const script = env.scripts()[0];
    env.window.emit("pagehide"); env.installVendor(); script.emit("load"); await env.advance(12000);
    assert.equal(env.instances.length,0); assert.deepEqual(env.types(),["replay-desmos-ready"]);
  }
  {
    const env = frameEnvironment({narrow:true});
    const draft = {version:12,expressions:{list:[{id:"user",latex:"y=x^2"}]},graph:{viewport:{xmin:-3,xmax:3,ymin:-4,ymax:4}}};
    const initial = clone(draft);
    const first = env.start({advanced:true},{spec:{...spec,degreeMode:true,alternative:"Extra parent UI metadata"},draft});
    const mounted = env.messages("replay-desmos-mounted").at(-1);
    assert.equal(mounted.advanced,true); assert.equal(mounted.restored,true);
    assert.equal(first.options.degreeMode,true); assert.equal(first.options.expressionsCollapsed,true);
    assert.deepEqual(first.calls[0],["setExpressions",spec.expressions]);
    assert.deepEqual(first.calls[1],["setMathBounds",spec.bounds]);
    assert.deepEqual(first.calls[2],["setState",initial]);
    assert.deepEqual(draft,initial,"Opaque input state must not be edited");
    assert.equal(env.messages("replay-desmos-draft").length,0,"Preload is not a user edit");
    const userState = {version:12,expressions:{list:[{id:"user",latex:"y=3x+2"}]}};
    first.change(userState,false);
    assert.equal(env.messages("replay-desmos-draft").length,0,"API changes are not student drafts");
    first.change(userState);
    assert.deepEqual(clone(env.messages("replay-desmos-draft").at(-1).state),userState,"Save last keystroke synchronously");
    const count = env.messages("replay-desmos-draft").length;
    env.send({type:"replay-desmos-save",revision:0});
    assert.equal(env.messages("replay-desmos-draft").length,count,"Unchanged state is not retransmitted");
    const stale = [...first.observers.values()][0];
    env.send({type:"replay-desmos-reset",revision:1});
    const second = env.instances.at(-1);
    assert.equal(first.destroyed,1); assert.equal(first.observers.size,0);
    assert.ok(first.calls.some(call => call[0] === "unobserveEvent"));
    assert.equal(second.calls.some(call => call[0] === "setState"),false,"Reset drops previous draft and seeds lesson");
    assert.equal(env.messages("replay-desmos-mounted").at(-1).revision,1);
    stale("change",{isUserInitiated:true});
    assert.equal(env.messages("replay-desmos-draft").length,count,"Stale instance cannot restore a reset draft");
    env.send({type:"replay-desmos-reset",revision:0});
    assert.equal(env.instances.at(-1),second,"Regressive revision is ignored");
    for (const revision of [-1,1000001,1.5,"2"]) env.send({type:"replay-desmos-reset",revision});
    assert.equal(env.instances.at(-1),second);
    second.change({expressions:{list:[{id:"new",latex:"x=1"}]}});
    assert.equal(env.messages("replay-desmos-draft").at(-1).revision,1);
    env.window.emit("pagehide"); assert.equal(second.destroyed,1); assert.equal(second.observers.size,0);
  }
  for (const draft of [[],"json string",null,{payload:"x".repeat(128*1024)},{payload:"Ж".repeat(70000)},
      {apiKey:"anything"},{payload:config.apiKey}]) {
    const env = frameEnvironment(); const instance = env.start({advanced:true},{draft});
    assert.equal(env.messages("replay-desmos-mounted").at(-1).restored,false);
    assert.equal(instance.calls.some(call => call[0] === "setState"),false);
    assert.deepEqual(clone(instance.state.expressions.list),spec.expressions);
    env.window.emit("pagehide");
  }
  for (const vendor of [{getterThrows:true},{advanced:true,missingMethod:"setMathBounds"},
      {advanced:true,seedThrows:true},{advanced:true,observeThrows:true}]) {
    const env = frameEnvironment(); const instance = env.start(vendor);
    assert.equal(env.messages("replay-desmos-mounted").at(-1).advanced,false);
    assert.deepEqual(clone(instance.state),{version:1,expressions:{list:[]}},"Denied full capability leaves a blank Basic calculator");
    env.window.emit("pagehide");
  }
  {
    const env = frameEnvironment();
    const instance = env.start({advanced:true,restoreThrows:true},{draft:{untrustedSavedState:true}});
    assert.equal(env.instances.length,2,"Partly applied rejected state needs a clean instance");
    assert.equal(env.instances[0].destroyed,1);
    assert.equal(env.messages("replay-desmos-mounted").at(-1).advanced,true);
    assert.equal(env.messages("replay-desmos-mounted").at(-1).restored,false);
    assert.deepEqual(clone(instance.state.expressions.list),spec.expressions);
    env.window.emit("pagehide");
  }
  {
    const env = frameEnvironment(); const instance = env.start({advanced:true});
    for (const bad of [{payload:"x".repeat(128*1024)},{payload:"Ж".repeat(70000)},
        {apiKey:"other"},{credential:config.apiKey},null,[]]) {
      instance.change(bad); assert.equal(env.messages("replay-desmos-draft").length,0);
    }
    assert.equal(env.messages("replay-desmos-draft-unavailable").length,1,"Repeated bad snapshots produce one visible failure signal");
    assert.equal(env.messages("replay-desmos-draft-unavailable")[0].revision,0);
    instance.getStateThrows = true;
    assert.doesNotThrow(() => instance.change({safe:true}));
    assert.equal(env.messages("replay-desmos-draft").length,0);
    instance.getStateThrows = false;
    instance.change({safe:true}); assert.equal(env.messages("replay-desmos-draft").length,1);
    instance.getStateThrows = true;
    instance.change({safe:true});
    assert.equal(env.messages("replay-desmos-draft-unavailable").length,2,"A failure after recovery must be reported again");
    instance.getStateThrows = false;
    instance.state = {lastEditBeforeUnload:true};
    env.window.emit("pagehide");
    assert.deepEqual(clone(env.messages("replay-desmos-draft").at(-1).state),{lastEditBeforeUnload:true});
    assert.equal(env.frameParent.sent.some(message => JSON.stringify(message.data).includes(config.apiKey)),false);
  }
  {
    const env = frameEnvironment(); env.start({advanced:true});
    env.send({type:"replay-desmos-save",padding:"x".repeat(193*1024)});
    assert.equal(env.types().at(-1),"replay-desmos-error");
    assert.equal(env.instances[0].destroyed,1); env.window.emit("pagehide");
  }
  {
    const env = frameEnvironment(); env.start({advanced:true,destructorThrows:true});
    assert.doesNotThrow(() => env.send({type:"replay-desmos-reset",revision:1}));
    assert.equal(env.instances.length,2); assert.equal(env.instances[0].destroyed,1);
    assert.doesNotThrow(() => env.window.emit("pagehide")); assert.equal(env.instances[1].destroyed,1);
  }
  console.log("Desmos child frame checks passed: validated lesson specs, trial/full capability fallback, opaque drafts, immediate persistence, reset revisions, origin checks, load failures and cleanup.");
}
run().catch(error => { console.error(error); process.exitCode = 1; });
