"use strict";
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase(); this.children = []; this.attributes = new Map();
    this.listeners = new Map(); this.hidden = false; this.disabled = false; this._text = "";
    if (this.tagName === "IFRAME") this.contentWindow = messenger();
  }
  append(...nodes) { nodes.forEach(node => { node.remove(); node.parentNode = this; this.children.push(node); }); }
  appendChild(node) { this.append(node); return node; }
  replaceChildren(...nodes) { this.children.forEach(node => { node.parentNode = null; }); this.children = []; this.append(...nodes); }
  remove() { if (this.parentNode) { this.parentNode.children = this.parentNode.children.filter(node => node !== this); this.parentNode = null; } }
  set textContent(value) { this._text = String(value); this.replaceChildren(); }
  get textContent() { return this._text + this.children.map(node => node.textContent).join(" "); }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  addEventListener(type, callback) { if (!this.listeners.has(type)) this.listeners.set(type, new Set()); this.listeners.get(type).add(callback); }
  removeEventListener(type, callback) { this.listeners.get(type)?.delete(callback); }
  emit(type, details = {}) {
    const event = { type, target: this, preventDefault() {}, ...details };
    this[`on${type}`]?.(event); [...(this.listeners.get(type) || [])].forEach(callback => callback(event));
  }
  click() { if (!this.disabled && !this.hidden) this.emit("click"); }
}
function messenger() { return { sent: [], postMessage(data, origin) { this.sent.push({ data, origin }); } }; }
const descendants = node => node.children.flatMap(child => [child, ...descendants(child)]);
const flush = async () => { for (let n = 0; n < 12; n++) await Promise.resolve(); };
const config = { available: true, version: "v1.12", apiKey: "fake_test_key" };

function environment({ ignoreAbort = false, source = "frontend/desmos.js", storage = new Map(), storageThrows = false } = {}) {
  const head = new Element("head"), body = new Element("body"), window = new Element("window");
  const fetches = [], timers = new Map(); let now = 0, nextTimer = 1;
  const byId = new Map();
  const frameParent = messenger();
  const location = { href: "https://replay.example/desmos-frame.html", origin: "https://replay.example" };
  window.parent = frameParent; window.location = location;
  const context = {
    window, parent: frameParent, location, AbortController, URL, console, TextEncoder,
    localStorage:{
      getItem:key=>storage.get(key)??null,
      setItem(key,value){if(storageThrows) throw new Error('quota'); storage.set(key,value);},
      removeItem:key=>storage.delete(key),
    },
    addEventListener: window.addEventListener.bind(window), removeEventListener: window.removeEventListener.bind(window),
    document: { head, body, createElement: tag => new Element(tag),
      getElementById(id) { if (!byId.has(id)) { const node = new Element("div"); body.append(node); byId.set(id, node); } return byId.get(id); },
      querySelector(selector) { return selector.startsWith("#") ? this.getElementById(selector.slice(1)) : null; } },
    setTimeout(callback, delay) { const id = nextTimer++; timers.set(id, { at: now + delay, callback }); return id; },
    clearTimeout(id) { timers.delete(id); },
    fetch(url, options) {
      return new Promise((resolve, reject) => {
        const call = { url, options, settled: false };
        call.resolve = (value = config, ok = true) => { call.settled = true; resolve({ ok, json: async () => value }); };
        call.reject = () => { call.settled = true; reject(new Error("network unavailable")); };
        call.invalidJson = () => { call.settled = true; resolve({ ok: true, json: async () => { throw new SyntaxError("invalid JSON"); } }); };
        if (!ignoreAbort) options.signal.addEventListener("abort", call.reject, { once: true });
        fetches.push(call);
      });
    },
  };
  vm.createContext(context); vm.runInContext(readFileSync(source, "utf8"), context);
  return {
    api: window.ReplayDesmos, context, window, frameParent, head, body, fetches, timers, storage,
    scripts: () => head.children.filter(node => node.tagName === "SCRIPT"),
    frames: () => descendants(body).filter(node => node.tagName === "IFRAME"),
    message(data, source, origin) { window.emit("message", { data, source, origin }); },
    async advance(ms) {
      const until = now + ms;
      for (;;) {
        const next = [...timers.entries()].filter(([, timer]) => timer.at <= until).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        now = next[1].at; timers.delete(next[0]); next[1].callback(); await flush();
      }
      now = until; await flush();
    },
  };
}
function mount(env, spec, onActive) {
  const host = new Element("div"); env.body.append(host);
  const dispose = env.api.mount(host, spec, onActive); assert.equal(typeof dispose, "function");
  const all = descendants(host), button = label => all.find(node => node.tagName === "BUTTON" && node.textContent === label);
  const open = button("Открыть Desmos"), reset = button("Сбросить график"), status = all.find(node => node.getAttribute("role") === "status");
  const link = all.find(node => node.tagName === "A");
  assert.ok(open && reset && status && link);
  assert.equal(link.target, "_blank"); assert.match(link.rel, /noopener/);
  assert.match(link.href, /^https:\/\/www\.desmos\.com\/calculator/);
  return { host, open, reset, status, link, dispose,
    close:button('Закрыть Desmos'),
    wide:button('Вид −50…50'), homeView:button('Исходный вид'),
  };
}
async function begin(env, widget) {
  widget.open.click(); await flush();
  const call = env.fetches.at(-1); assert.equal(call.url, "/api/integrations/desmos");
  assert.equal(call.options.cache, "no-store"); assert.equal(call.options.credentials, "same-origin"); assert.ok(call.options.signal);
  call.resolve(); await flush();
  return env.frames().at(-1);
}
function frameMessage(env, frame, type, extra={}) { env.message({ type,...extra }, frame.contentWindow, "null"); }

async function run() {
  {
    const env=environment(), widget=mount(env);
    assert(widget.wide.hidden&&widget.homeView.hidden);
    const frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready');
    frameMessage(env,frame,'replay-desmos-mounted',{advanced:true});
    assert(!widget.wide.hidden&&!widget.homeView.hidden);
    const pan=descendants(widget.host).find(node=>node.attributes.get('aria-label')==='Сдвинуть Desmos вправо');
    assert(pan&&!pan.hidden);pan.click();
    assert.equal(frame.contentWindow.sent.at(-1).data.mode,'right');
    frameMessage(env,frame,'replay-desmos-draft',{state:{expressions:{list:[{id:'own',latex:'y=x^2+10'}]}}});
    const saved=[...env.storage.values()][0];
    widget.wide.click();
    assert.deepEqual(JSON.parse(JSON.stringify(frame.contentWindow.sent.at(-1).data)),{type:'replay-desmos-view',revision:0,mode:'wide'});
    widget.homeView.click();
    assert.equal(frame.contentWindow.sent.at(-1).data.mode,'lesson');
    assert.equal([...env.storage.values()][0],saved,'Changing camera must not reset expression drafts');
    frameMessage(env,frame,'replay-desmos-view-unavailable',{revision:0});
    assert(widget.wide.hidden&&widget.homeView.hidden);
    assert.match(widget.status.textContent,/выражения сохранены/);
    widget.dispose();const count=frame.contentWindow.sent.length;widget.wide.click();assert.equal(frame.contentWindow.sent.length,count);
  }
  {
    const env=environment(),widget=mount(env),frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready');frameMessage(env,frame,'replay-desmos-mounted',{advanced:false});
    assert(widget.wide.hidden&&widget.homeView.hidden);const before=frame.contentWindow.sent.length;
    widget.wide.click();assert.equal(frame.contentWindow.sent.length,before);widget.dispose();
  }
  {
    const env = environment(), widget = mount(env);
    assert.equal(env.fetches.length, 0); assert.equal(env.scripts().length, 0); assert.equal(env.frames().length, 0);
    assert.equal(widget.reset.hidden, true); assert.match(widget.host.textContent, /y=2x\+1/);
    assert.equal(typeof env.api.mount(null), "function");
    const frame = await begin(env, widget);
    assert.equal(frame.src, "/desmos-frame.html");
    assert.equal(frame.getAttribute("sandbox") ?? frame.sandbox, "allow-scripts", "Sandbox must not allow same-origin");
    assert.equal(frame.referrerPolicy, "no-referrer");
    assert.equal(env.scripts().length, 0, "Vendor script must never execute in the parent document");
    assert.equal(frame.contentWindow.sent.length, 0, "Key must wait for authenticated ready message");
    env.message({ type: "replay-desmos-ready" }, {}, "null");
    env.message({ type: "replay-desmos-ready" }, frame.contentWindow, "https://replay.example");
    assert.equal(frame.contentWindow.sent.length, 0, "Forged source or nonopaque origin cannot receive the key");
    frameMessage(env, frame, "replay-desmos-ready");
    assert.equal(frame.contentWindow.sent.length, 1);
    const init = frame.contentWindow.sent[0];
    assert.equal(init.origin, "*");
    assert.equal(init.data.type,'replay-desmos-init'); assert.equal(init.data.version,'v1.12'); assert.equal(init.data.apiKey,config.apiKey);
    assert.equal(init.data.spec.id,'lines'); assert.equal(init.data.spec.expressions[0].latex,'y=2x+1');
    assert.equal(init.data.draft,null); assert.equal(init.data.revision,0);
    assert.equal(frame.src.includes(config.apiKey), false, "Key cannot be placed in iframe URL");
    env.message({ type: "replay-desmos-mounted" }, {}, "null"); assert.equal(widget.reset.hidden, true);
    frameMessage(env, frame, "replay-desmos-mounted"); await flush();
    assert.equal(widget.open.hidden, true); assert.equal(widget.reset.hidden, false); assert.match(widget.status.textContent, /не оценивается/);
    widget.reset.click();
    assert.equal(frame.contentWindow.sent.at(-1).data.type, "replay-desmos-reset");
    assert.equal(env.frames().length, 1); assert.equal(env.fetches.length, 1);
    const sent = frame.contentWindow.sent.length;
    widget.dispose(); widget.dispose();
    assert.equal(env.frames().length, 0); assert.equal(widget.host.children.length, 0);
    frameMessage(env, frame, "replay-desmos-ready"); assert.equal(frame.contentWindow.sent.length, sent);
    assert.equal(env.window.listeners.get("message")?.size || 0, 0); assert.equal(env.timers.size, 0);
  }
  for (const bad of [{ available: false }, { ...config, apiKey: "" }, { ...config, version: "v0.0" }, { ...config, apiKey: "bad&query=value" }, null]) {
    const env = environment(), widget = mount(env); widget.open.click(); env.fetches[0].resolve(bad); await flush();
    assert.equal(env.frames().length, 0); assert.equal(widget.open.disabled, false); assert.match(widget.status.textContent, /недоступен/);
    assert.equal(widget.link.hidden, false); widget.dispose();
  }
  for (const failure of ["network", "http", "json"]) {
    const env = environment(), widget = mount(env); widget.open.click(); widget.open.click(); assert.equal(env.fetches.length, 1);
    if (failure === "network") env.fetches[0].reject();
    if (failure === "http") env.fetches[0].resolve(config, false);
    if (failure === "json") env.fetches[0].invalidJson();
    await flush(); assert.equal(widget.open.disabled, false);
    const frame = await begin(env, widget); frameMessage(env, frame, "replay-desmos-ready"); frameMessage(env, frame, "replay-desmos-mounted");
    await flush(); assert.equal(widget.reset.hidden, false); widget.dispose();
  }
  for (const failure of ["frame-error", "timeout"]) {
    const env = environment(), widget = mount(env), frame = await begin(env, widget);
    if (failure === "frame-error") { frameMessage(env, frame, "replay-desmos-ready"); frameMessage(env, frame, "replay-desmos-error"); }
    else { await env.advance(14999); assert.equal(widget.open.disabled, true); await env.advance(1); }
    await flush(); assert.equal(env.frames().length, 0); assert.equal(widget.open.disabled, false); assert.match(widget.status.textContent, /недоступен/);
    frameMessage(env, frame, "replay-desmos-mounted"); assert.equal(widget.reset.hidden, true, "Removed frame messages cannot revive failed widget");
    const retry = await begin(env, widget); frameMessage(env, retry, "replay-desmos-ready"); frameMessage(env, retry, "replay-desmos-mounted");
    await flush(); assert.equal(widget.reset.hidden, false); widget.dispose();
  }
  {
    const env = environment(), widget = mount(env); widget.open.click();
    await env.advance(7999); assert.equal(env.fetches[0].options.signal.aborted, false);
    await env.advance(1); assert.equal(env.fetches[0].options.signal.aborted, true); assert.equal(widget.open.disabled, false); widget.dispose();
  }
  {
    const env = environment({ ignoreAbort: true }), widget = mount(env); widget.open.click(); widget.dispose();
    assert.equal(env.fetches[0].options.signal.aborted, true); env.fetches[0].resolve(); await flush(); assert.equal(env.frames().length, 0);
  }
  {
    const env = environment(), a = mount(env), b = mount(env), first = await begin(env, a), second = await begin(env, b);
    a.dispose(); frameMessage(env, first, "replay-desmos-ready"); assert.equal(first.contentWindow.sent.length, 0);
    frameMessage(env, second, "replay-desmos-ready"); frameMessage(env, second, "replay-desmos-mounted"); await flush();
    assert.equal(b.reset.hidden, false); b.dispose(); assert.equal(env.timers.size, 0);
  }
  {
    const storage=new Map(), active=[];
    const env=environment({storage}), widget=mount(env,undefined,value=>active.push(value));
    const frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready');
    frameMessage(env,frame,'replay-desmos-mounted',{advanced:true});
    const state={version:12,expressions:{list:[{type:'expression',id:'line',latex:'y=-3x+5'}]}};
    frameMessage(env,frame,'replay-desmos-draft',{state});
    assert.equal(storage.size,1); assert.ok([...storage.values()][0].includes('y=-3x+5'));
    assert.ok(![...storage.values()][0].includes(config.apiKey));
    assert.equal(active.at(-1),true);
    widget.close.click(); assert.equal(env.frames().length,0); assert.equal(active.at(-1),false);
    const reopened=await begin(env,widget); frameMessage(env,reopened,'replay-desmos-ready');
    assert.deepEqual(JSON.parse(JSON.stringify(reopened.contentWindow.sent[0].data.draft)),state);
    frameMessage(env,reopened,'replay-desmos-mounted',{advanced:true,restored:true});
    widget.reset.click(); assert.equal(storage.size,0);
    frameMessage(env,reopened,'replay-desmos-draft',{state,revision:0});
    assert.equal(storage.size,0,'Old state must not resurrect a reset draft');
    frameMessage(env,reopened,'replay-desmos-mounted',{advanced:true,revision:1});
    frameMessage(env,reopened,'replay-desmos-draft',{state,revision:1}); assert.equal(storage.size,1);
    widget.dispose();
    const other=environment({storage}), otherWidget=mount(other,{id:'other',title:'Other',instructions:'other',expressions:[],bounds:{left:-5,right:5,bottom:-5,top:5},degreeMode:false,alternative:{summary:'none',columns:['x'],rows:[[0]]}});
    const otherFrame=await begin(other,otherWidget); frameMessage(other,otherFrame,'replay-desmos-ready');
    assert.equal(otherFrame.contentWindow.sent[0].data.draft,null,'Drafts belong to one lesson'); otherWidget.dispose();
    const reload=environment({storage}), reloadWidget=mount(reload), reloadFrame=await begin(reload,reloadWidget);
    frameMessage(reload,reloadFrame,'replay-desmos-ready'); assert.deepEqual(JSON.parse(JSON.stringify(reloadFrame.contentWindow.sent[0].data.draft)),state);
    reloadWidget.dispose();
  }
  {
    const env=environment(), widget=mount(env), frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready'); frameMessage(env,frame,'replay-desmos-mounted',{advanced:true});
    for(const state of [null,[],{payload:'x'.repeat(129*1024)},{credential:config.apiKey}]) {
      frameMessage(env,frame,'replay-desmos-draft',{state}); assert.equal(env.storage.size,0);
    }
    env.message({type:'replay-desmos-draft',state:{latex:'bad'}},{},'null'); assert.equal(env.storage.size,0); widget.dispose();
  }
  {
    const storage=new Map([['replay-desmos-v1:lines','{broken']]);
    const env=environment({storage}), widget=mount(env), frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready'); assert.equal(frame.contentWindow.sent[0].data.draft,null); widget.dispose();
  }
  {
    const env=environment({storageThrows:true}), widget=mount(env), frame=await begin(env,widget);
    frameMessage(env,frame,'replay-desmos-ready'); frameMessage(env,frame,'replay-desmos-mounted',{advanced:true});
    frameMessage(env,frame,'replay-desmos-draft',{state:{latex:'y=3x'}});
    assert.match(widget.host.textContent,/Не удалось сохранить/);
    assert.equal(widget.close.hidden,false); widget.close.click(); const reopened=await begin(env,widget);
    frameMessage(env,reopened,'replay-desmos-ready'); assert.equal(reopened.contentWindow.sent[0].data.draft.latex,'y=3x'); widget.dispose();
  }
  console.log("Desmos parent widget checks passed: lazy sandboxed frames, source/origin filtering, no key in URL, errors, timeout, retry, reset and cleanup.");
}
if (require.main === module) run().catch(error => { console.error(error); process.exitCode = 1; });
module.exports = { Element, environment, descendants, flush, config };
