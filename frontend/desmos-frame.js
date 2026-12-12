(() => {
  'use strict';

  const parentOrigin = new URL(location.href).origin;
  const host = document.getElementById('calculator');
  const MAX_STATE_BYTES = 128 * 1024;
  const MAX_MESSAGE_BYTES = 192 * 1024;
  const byteLength = value => new TextEncoder().encode(value).byteLength;
  let loading = false;
  let disposed = false;
  let calculator = null;
  let methods = null;
  let script = null;
  let timer = null;
  let specification = null;
  let initialDraft = null;
  let credential = '';
  let revision = 0;
  let changed = false;
  let lastSaved = null;
  let persistenceFailed = false;

  function send(type, details = {}) {
    if (!disposed) window.parent.postMessage({type, revision, ...details}, parentOrigin);
  }

  function object(value) { return value !== null && typeof value === 'object' && !Array.isArray(value); }
  function validRevision(value) { return Number.isInteger(value) && value >= 0 && value <= 1000000; }
  function boundedString(value, limit) { return typeof value === 'string' && value.length <= limit; }

  function readSpec(value) {
    if (value === undefined || value === null) return null;
    if (!object(value) || !boundedString(value.id, 100) || !value.id ||
        !boundedString(value.title, 200) || !boundedString(value.instructions, 2000) ||
        typeof value.degreeMode !== 'boolean' || !Array.isArray(value.expressions) || value.expressions.length > 20 ||
        !object(value.bounds)) throw new Error();
    const expressions = value.expressions.map(item => {
      if (!object(item) || !boundedString(item.id, 100) || !item.id || !boundedString(item.latex, 1000)) throw new Error();
      return {id:item.id, latex:item.latex};
    });
    if (new Set(expressions.map(item => item.id)).size !== expressions.length) throw new Error();
    const bounds = Object.fromEntries(['left', 'right', 'bottom', 'top'].map(key => {
      const number = value.bounds[key];
      if (typeof number !== 'number' || !Number.isFinite(number) || Math.abs(number) > 1000000) throw new Error();
      return [key, number];
    }));
    if (bounds.left >= bounds.right || bounds.bottom >= bounds.top) throw new Error();
    return {id:value.id, title:value.title, instructions:value.instructions, expressions, bounds, degreeMode:value.degreeMode};
  }

  function stateSnapshot(value) {
    if (!object(value)) return null;
    try {
      const serialized = JSON.stringify(value);
      if (serialized.length > MAX_STATE_BYTES || byteLength(serialized) > MAX_STATE_BYTES ||
          /"apiKey"\s*:/.test(serialized) || credential && serialized.includes(credential)) return null;
      // State remains opaque: make only a transport clone, without editing fields.
      return {serialized, value:JSON.parse(serialized)};
    } catch { return null; }
  }

  function capture() {
    if (!calculator || !methods || !changed) return;
    function unavailable() {
      if (!persistenceFailed) send('replay-desmos-draft-unavailable');
      persistenceFailed = true;
    }
    try {
      const snapshot = stateSnapshot(methods.getState());
      if (!snapshot) { unavailable(); return; }
      persistenceFailed = false;
      if (snapshot.serialized === lastSaved) return;
      lastSaved = snapshot.serialized;
      send('replay-desmos-draft', {state:snapshot.value});
    } catch { unavailable(); }
  }

  function destroy() {
    const prior = calculator;
    const priorMethods = methods;
    calculator = null;
    methods = null;
    changed = false;
    lastSaved = null;
    persistenceFailed = false;
    try { priorMethods?.unobserveEvent('change.replay'); } catch { /* Still destroy below. */ }
    try { prior?.destroy(); } catch { /* Unload must still release the frame. */ }
    host.replaceChildren();
  }

  function error() {
    clearTimeout(timer);
    if (script) { script.onload = null; script.onerror = null; script.remove(); }
    destroy();
    send('replay-desmos-error');
  }

  function capabilities(instance) {
    try {
      const result = {};
      for (const name of ['setExpressions', 'setMathBounds', 'getState', 'setState', 'observeEvent', 'unobserveEvent']) {
        if (typeof instance[name] !== 'function') return null;
        result[name] = instance[name].bind(instance);
      }
      return result;
    } catch { return null; }
  }

  function instantiate() {
    if (typeof window.Desmos?.GraphingCalculator !== 'function' ||
        window.Desmos.enabledFeatures?.GraphingCalculator === false) throw new Error();
    calculator = window.Desmos.GraphingCalculator(host, {
      language:'ru', images:false, pasteGraphLink:false, links:false,
      capExpressionSize:true, autosize:true, degreeMode:specification?.degreeMode || false,
      lockViewport:false, zoomButtons:true, settingsMenu:true,
      expressionsCollapsed:!!window.matchMedia?.('(max-width: 600px)').matches,
    });
    if (!calculator || typeof calculator.destroy !== 'function') throw new Error();
  }

  function seed() {
    if (!specification) return;
    methods.setExpressions(specification.expressions.map(item => ({...item})));
    methods.setMathBounds({...specification.bounds});
  }

  function create() {
    if (disposed) return;
    try {
      destroy();
      instantiate();
      methods = capabilities(calculator);
      let restored = false;
      if (methods) {
        try {
          seed();
          if (initialDraft) {
            try {
              methods.setState(initialDraft);
              restored = true;
            } catch {
              // A rejected state may have partly changed the vendor instance.
              // Rebuild and seed a clean instance rather than patching opaque state.
              destroy(); instantiate(); methods = capabilities(calculator);
              if (!methods) throw new Error();
              seed();
              initialDraft = null;
            }
          }
          const active = calculator;
          const activeRevision = revision;
          methods.observeEvent('change.replay', (eventName, event) => {
            if (disposed || calculator !== active || revision !== activeRevision || !event?.isUserInitiated) return;
            changed = true;
            // Immediate snapshots preserve the last edit even when the parent
            // removes the frame immediately after a route change.
            capture();
          });
        } catch {
          // Basic integrations can expose properties whose methods are denied.
          // Keep a genuinely blank calculator instead of claiming seeded content.
          destroy(); instantiate(); methods = null; restored = false;
        }
      }
      send('replay-desmos-mounted', {advanced:!!methods, restored});
    } catch { error(); }
  }

  function receive(event) {
    if (disposed || event.source !== window.parent || event.origin !== parentOrigin) return;
    const data = event.data;
    if (!object(data)) return;
    try {
      const serialized = JSON.stringify(data);
      if (serialized.length > MAX_MESSAGE_BYTES || byteLength(serialized) > MAX_MESSAGE_BYTES) { error(); return; }
      if (data.type === 'replay-desmos-init' && !loading) {
        const nextRevision = data.revision === undefined ? 0 : data.revision;
        if (!validRevision(nextRevision) || data.version !== 'v1.12' || typeof data.apiKey !== 'string' ||
            !/^[A-Za-z0-9_-]{1,256}$/.test(data.apiKey)) { error(); return; }
        specification = readSpec(data.spec);
        credential = data.apiKey;
        revision = nextRevision;
        initialDraft = stateSnapshot(data.draft)?.value || null;
        loading = true;
        script = document.createElement('script');
        script.src = 'https://www.desmos.com/api/v1.12/calculator.js?apiKey=' + encodeURIComponent(credential);
        script.async = true;
        script.referrerPolicy = 'no-referrer';
        timer = setTimeout(error, 12000);
        script.onload = () => {
          clearTimeout(timer);
          script.onload = null;
          script.onerror = null;
          create();
        };
        script.onerror = error;
        document.head.append(script);
      } else if (data.type === 'replay-desmos-reset') {
        const nextRevision = data.revision === undefined ? revision : data.revision;
        if (!validRevision(nextRevision) || nextRevision < revision) return;
        revision = nextRevision;
        initialDraft = null;
        changed = false;
        lastSaved = null;
        if (calculator) create();
      } else if (data.type === 'replay-desmos-save') {
        if (data.revision === undefined || data.revision === revision) capture();
      } else if (data.type === 'replay-desmos-view' && data.revision === revision && calculator && methods) {
        if (!['wide','lesson','left','right','up','down'].includes(data.mode)) return;
        let bounds = data.mode === 'wide' ? {left:-50,right:50,bottom:-50,top:50} : specification?.bounds;
        if(['left','right','up','down'].includes(data.mode)) {
          try {
            const current=calculator.graphpaperBounds?.mathCoordinates;
            if(!current||!['left','right','top','bottom'].every(key=>Number.isFinite(current[key]))||current.right<=current.left||current.top<=current.bottom)throw new Error();
            const dx=(current.right-current.left)*({left:-.25,right:.25}[data.mode]||0);
            const dy=(current.top-current.bottom)*({down:-.25,up:.25}[data.mode]||0);
            bounds={left:current.left+dx,right:current.right+dx,bottom:current.bottom+dy,top:current.top+dy};
            if(Object.values(bounds).some(value=>!Number.isFinite(value)||Math.abs(value)>1000000))return;
          }catch{send('replay-desmos-pan-unavailable');return;}
        }
        if (!bounds) return;
        try {
          methods.setMathBounds({...bounds});
          changed = true;
          capture();
        } catch { send('replay-desmos-view-unavailable'); }
      }
    } catch { error(); }
  }

  function dispose() {
    capture();
    disposed = true;
    clearTimeout(timer);
    if (script) { script.onload = null; script.onerror = null; script.remove(); }
    window.removeEventListener('message', receive);
    destroy();
    initialDraft = null;
    credential = '';
  }

  window.addEventListener('message', receive);
  window.addEventListener('pagehide', dispose, {once:true});
  if (window.parent !== window) send('replay-desmos-ready');
})();
