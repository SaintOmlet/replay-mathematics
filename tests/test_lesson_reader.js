'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const {readFileSync} = require('node:fs');

class UIEvent {
  constructor(type, options = {}) { Object.assign(this, {type, bubbles: false, defaultPrevented: false}, options); }
  preventDefault() { this.defaultPrevented = true; }
}
class Element {
  constructor(tag, ownerDocument) {
    this.tagName = tag.toUpperCase(); this.ownerDocument = ownerDocument; this.children = [];
    this.attributes = new Map(); this.events = new Map(); this.hidden = false; this.disabled = false;
    this._text = ''; this._classes = new Set(); this.scrollWidth = this.clientWidth = 100;
    this.classList = {contains: name => this._classes.has(name), add: name => this._classes.add(name), remove: name => this._classes.delete(name)};
  }
  get parentElement() { return this.parentNode; }
  set className(value) { this._classes = new Set(value.split(/\s+/).filter(Boolean)); }
  get className() { return [...this._classes].join(' '); }
  set textContent(value) { this._text = String(value); this.children.forEach(child => { child.parentNode = null; }); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(' '); }
  append(...nodes) { nodes.forEach(node => { node.remove(); node.parentNode = this; this.children.push(node); }); }
  prepend(...nodes) { nodes.reverse().forEach(node => { node.remove(); node.parentNode = this; this.children.unshift(node); }); }
  remove() { if (this.parentNode) this.parentNode.children.splice(this.parentNode.children.indexOf(this), 1); this.parentNode = null; }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  hasAttribute(name) { return this.attributes.has(name); }
  removeAttribute(name) { this.attributes.delete(name); }
  matches(selector) {
    return selector.split(',').some(part => {
      let rule = part.trim();
      if (rule.startsWith('.')) return this.classList.contains(rule.slice(1));
      if (rule.startsWith('#')) return this.getAttribute('id') === rule.slice(1);
      if (rule.includes(':not([contenteditable="false"])')) {
        if (this.getAttribute('contenteditable') === 'false') return false;
        rule = rule.replace(':not([contenteditable="false"])', '');
      }
      const attribute = rule.match(/^\[([^=\]]+)(?:="([^"]*)")?\]$/);
      if (attribute) return this.hasAttribute(attribute[1]) && (attribute[2] === undefined || this.getAttribute(attribute[1]) === attribute[2]);
      return this.tagName.toLowerCase() === rule;
    });
  }
  querySelectorAll(selector) { return this.children.flatMap(child => [...(child.matches(selector) ? [child] : []), ...child.querySelectorAll(selector)]); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
  closest(selector) { return this.matches(selector) ? this : this.parentElement?.closest(selector) ?? null; }
  addEventListener(type, fn) { if (!this.events.has(type)) this.events.set(type, new Set()); this.events.get(type).add(fn); }
  removeEventListener(type, fn) { this.events.get(type)?.delete(fn); }
  dispatchEvent(event) { event.target ??= this; event.currentTarget = this; [...(this.events.get(event.type) || [])].forEach(fn => fn(event)); if (event.bubbles) this.parentNode?.dispatchEvent(event); return !event.defaultPrevented; }
  focus(options) { this.ownerDocument.activeElement = this; this.focusOptions = options; }
}
const document = {activeElement: null, createElement(tag) { return new Element(tag, this); }};
const saved = new Map(); let denyStorage = false, selection = '';
const localStorage = {
  getItem(key) { if (denyStorage) throw Error('blocked'); return saved.get(key) ?? null; },
  setItem(key, value) { if (denyStorage) throw Error('blocked'); saved.set(key, value); },
};
const context = {document, localStorage, window: {getSelection: () => ({toString: () => selection})}, CustomEvent: UIEvent};
vm.createContext(context);
vm.runInContext(readFileSync('frontend/lesson-reader.js', 'utf8'), context);
const Reader = context.window.ReplayLessonReader;
const create = (tag, text) => { const node = document.createElement(tag); if (text) node.textContent = text; return node; };
function fixture(lessonId = 'linear', options = {}) {
  const host = create('article'), pages = [], headings = [];
  for (let i = 0; i < 3; i++) {
    const page = create('section'), heading = create('h2', ['Правило', 'Пример', 'Самопроверка'][i]), paragraph = create('p', 'Текст');
    page.setAttribute('data-lesson-page', ''); page.append(heading, paragraph); host.append(page); pages.push(page); headings.push(heading);
  }
  const formula = create('math'), input = create('input'); input.value = 'сохранённый черновик'; pages[1].append(formula, input);
  const complete = create('button', 'Отметить урок завершённым'); pages[2].append(complete);
  let completed = 0; complete.addEventListener('click', () => { completed++; });
  const changes = []; host.addEventListener('replay:lesson-pagechange', event => changes.push(event.detail));
  const api = Reader.mount(host, {lessonId, ...options});
  const controls = () => host.children.find(node => node.tagName === 'NAV');
  const button = name => host.querySelectorAll('button').find(node => node.textContent === name);
  return {host, pages, headings, formula, input, complete, api, changes, controls, button, completed: () => completed};
}
function visible(widget) { return widget.pages.map(page => !page.hidden); }
function key(target, key, options = {}) { const event = new UIEvent('keydown', {key, bubbles: true, ...options}); target.dispatchEvent(event); return event; }
function click(node) { assert(node); if (!node.disabled) node.dispatchEvent(new UIEvent('click', {bubbles: true})); }
function swipe(target, dx, dy = 0) {
  target.dispatchEvent(new UIEvent('touchstart', {bubbles: true, touches: [{clientX: 200, clientY: 200}]}));
  target.dispatchEvent(new UIEvent('touchend', {bubbles: true, touches: [], changedTouches: [{clientX: 200 + dx, clientY: 200 + dy}]}));
}

const initialFocus = create('button'); document.activeElement = initialFocus;
const widget = fixture();
assert.deepEqual(visible(widget), [true, false, false]);
assert.equal(document.activeElement, initialFocus, 'Initial render does not steal focus');
assert.equal(widget.controls().getAttribute('aria-label'), 'Шаги урока');
assert.equal(widget.button('← Назад').disabled, true);
assert.equal(widget.completed(), 0);
assert.equal(widget.changes.length, 1);
click(widget.button('Далее →'));
assert.deepEqual(visible(widget), [false, true, false]);
assert.equal(document.activeElement, widget.headings[1]);
assert.equal(widget.pages[1].querySelector('math'), widget.formula, 'Native MathML keeps node identity');
assert.equal(widget.input.value, 'сохранённый черновик');
assert.equal(saved.get('replay-lesson-page-v1:linear'), '1');
assert.equal(widget.changes.at(-1).pageIndex, 1);
assert.equal(widget.host.querySelectorAll('button').filter(node => node.getAttribute('aria-current') === 'step').length, 1);
assert.equal(key(widget.input, 'ArrowRight').defaultPrevented, false);
assert.equal(widget.api.getPageIndex(), 1);
const editable = create('div'); editable.setAttribute('contenteditable', ''); widget.pages[1].append(editable);
key(editable, 'ArrowRight'); assert.equal(widget.api.getPageIndex(), 1);
const graph = create('svg'); widget.pages[1].append(graph);
key(graph, 'ArrowLeft'); swipe(graph, -100); assert.equal(widget.api.getPageIndex(), 1);
key(widget.headings[1], 'ArrowRight', {ctrlKey: true}); assert.equal(widget.api.getPageIndex(), 1);
assert.equal(key(widget.headings[1], 'ArrowRight').defaultPrevented, true);
assert.equal(widget.api.getPageIndex(), 2);
assert.equal(widget.button('Далее →').disabled, true);
assert.equal(widget.complete.parentNode.hidden, false);
assert.equal(widget.completed(), 0, 'Viewing the final page never completes a lesson');
assert.equal(key(widget.headings[2], 'ArrowRight').defaultPrevented, false);
click(widget.button('1')); assert.equal(widget.api.getPageIndex(), 0);
swipe(widget.headings[0], -100, 90); assert.equal(widget.api.getPageIndex(), 0, 'Vertical scrolling is not navigation');
swipe(widget.headings[0], -40); assert.equal(widget.api.getPageIndex(), 0);
selection = 'выделение'; swipe(widget.headings[0], -110); assert.equal(widget.api.getPageIndex(), 0); selection = '';
swipe(widget.headings[0], -110); assert.equal(widget.api.getPageIndex(), 1);
swipe(widget.input, -110); assert.equal(widget.api.getPageIndex(), 1);
widget.headings[1].scrollWidth = 300; swipe(widget.headings[1], -110); assert.equal(widget.api.getPageIndex(), 1); widget.headings[1].scrollWidth = 100;
swipe(widget.headings[1], 110); assert.equal(widget.api.getPageIndex(), 0);
widget.headings[0].dispatchEvent(new UIEvent('touchstart', {bubbles: true, touches: [{clientX: 200, clientY: 200}]}));
widget.headings[0].dispatchEvent(new UIEvent('touchcancel', {bubbles: true}));
widget.headings[0].dispatchEvent(new UIEvent('touchend', {bubbles: true, touches: [], changedTouches: [{clientX: 0, clientY: 200}]}));
assert.equal(widget.api.getPageIndex(), 0, 'Cancelled gestures are discarded');
widget.headings[0].dispatchEvent(new UIEvent('touchstart', {bubbles: true, touches: [{clientX: 200, clientY: 200}]}));
widget.headings[0].dispatchEvent(new UIEvent('touchmove', {bubbles: true, touches: [{}, {}]}));
widget.headings[0].dispatchEvent(new UIEvent('touchend', {bubbles: true, touches: [], changedTouches: [{clientX: 0, clientY: 200}]}));
assert.equal(widget.api.getPageIndex(), 0, 'Pinch and multiple fingers never change pages');
click(widget.button('Весь урок'));
assert.deepEqual(visible(widget), [true, true, true]); assert.equal(widget.controls().hidden, true);
assert.equal(widget.button('По шагам').getAttribute('aria-pressed'), 'true');
key(widget.headings[0], 'ArrowRight'); swipe(widget.headings[0], -110); assert.equal(widget.api.getPageIndex(), 0);
click(widget.button('По шагам')); assert.deepEqual(visible(widget), [true, false, false]);
assert.equal(widget.completed(), 0);
widget.api.goTo(99); widget.api.goTo(-1); widget.api.goTo(NaN); widget.api.goTo(0.5); assert.equal(widget.api.getPageIndex(), 0);
widget.api.goTo(1);
const restored = fixture(); assert.equal(restored.api.getPageIndex(), 1); assert.deepEqual(visible(restored), [false, true, false]);
const other = fixture('quadratic'); assert.equal(other.api.getPageIndex(), 0, 'Position is isolated per lesson');
saved.set('custom:one', '2'); const custom = fixture('one', {storageKey: 'custom'}); assert.equal(custom.api.getPageIndex(), 2);
for (const invalid of ['{"page":2}', '-1', '1.5', 'NaN', '<img src=x>', '9999999999999999999999999999']) {
  saved.set('replay-lesson-page-v1:invalid', invalid);
  const bad = fixture('invalid'); assert.equal(bad.api.getPageIndex(), 0); bad.api.destroy();
}
saved.set('replay-lesson-page-v1:shortened', '99'); const shortened = fixture('shortened'); assert.equal(shortened.api.getPageIndex(), 2);
denyStorage = true; const privateMode = fixture('private'); privateMode.api.goTo(2); assert.equal(privateMode.api.getPageIndex(), 2); denyStorage = false;
const oldHeadings = [...widget.headings], changesBeforeDestroy = widget.changes.length;
widget.api.destroy(); widget.api.destroy();
assert.deepEqual(visible(widget), [true, true, true]);
assert.equal(widget.controls(), undefined); assert.equal(widget.host.classList.contains('lesson-reader'), false);
assert(oldHeadings.every(heading => !heading.hasAttribute('tabindex')));
key(widget.headings[0], 'ArrowRight'); swipe(widget.headings[0], -110); widget.api.goTo(2);
assert.equal(widget.changes.length, changesBeforeDestroy, 'Destroy detaches key and touch handlers and disables API navigation');
assert.equal(widget.input.value, 'сохранённый черновик');
const remounted = Reader.mount(restored.host, {lessonId: 'linear'});
assert.equal(restored.host.querySelectorAll('nav').length, 1, 'Remount cleans up previous controls');
restored.api.goTo(2); assert.equal(remounted.getPageIndex(), 1, 'Old controller is inert after remount');
const empty = create('div'); assert.doesNotThrow(() => Reader.mount(empty, {lessonId: 'empty'}).destroy());
const original = create('div'), originalPage = create('section'), originalHeading = create('h2', 'Заголовок');
originalPage.setAttribute('data-lesson-page', ''); originalPage.hidden = true; originalHeading.setAttribute('tabindex', '0');
originalPage.append(originalHeading); original.append(originalPage); original.classList.add('lesson-reader');
Reader.mount(original, {lessonId: 'single'}).destroy();
assert.equal(originalPage.hidden, true); assert.equal(originalHeading.getAttribute('tabindex'), '0'); assert.equal(original.classList.contains('lesson-reader'), true);
[other, custom, shortened, privateMode].forEach(item => item.api.destroy()); remounted.destroy();

// Execute the real lesson renderer and reader together, including graph mounts and completion binding.
function parseMarkup(host, markup) {
  host.children.forEach(child => { child.parentNode = null; }); host.children = [];
  const stack = [host];
  for (const token of markup.match(/<[^>]+>|[^<]+/g) || []) {
    if (token.startsWith('</')) { stack.pop(); continue; }
    if (!token.startsWith('<')) { stack.at(-1)._text += token; continue; }
    const parts = token.slice(1, -1).match(/[^\s=]+(?:="[^"]*")?/g), tag = parts.shift();
    const node = create(tag);
    for (const part of parts) {
      const [, name, value] = part.match(/^([^=]+)(?:="([^"]*)")?$/);
      if (name === 'class') node.className = value;
      else node.setAttribute(name, value ?? '');
    }
    stack.at(-1).append(node);
    if (!['input', 'br', 'hr', 'img'].includes(tag)) stack.push(node);
  }
}
const lessonRoot = create('main'), mountOrder = [], cleanup = [], requests = [], practiceCalls = [];
const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char]));
let controller;
const integration = {
  page: lessonRoot, graphCleanup: cleanup, demos: {}, links: {skills: 'https://example.com'},
  topicById: id => id === 'integration' ? {id, title: 'Уравнения', grade: 7} : undefined,
  missing() { throw Error('Unexpected missing topic'); }, esc: escape, fmt: String,
  mathText: value => '<math><mtext>' + escape(value) + '</mtext></math>',
  solution: items => '<ol class="steps">' + (items || []).map(item => '<li>' + escape(item) + '</li>').join('') + '</ol>',
  heading: title => '<header><h1>' + escape(title) + '</h1></header>',
  routeLink: (href, label) => '<a href="#' + href + '">' + escape(label) + '</a>',
  external: () => '', setView: markup => parseMarkup(lessonRoot, markup),
  mountGraph: selector => { assert(lessonRoot.querySelector(selector)); mountOrder.push('graph'); cleanup.push(() => mountOrder.push('graph destroyed')); },
  startPractice: id => practiceCalls.push(id), activePath: () => 'lesson/integration',
  request: async (url, body) => { requests.push({url, body}); },
  action: work => { integration.pendingAction = work(); },
  window: {
    ReplayDesmosLessons: {get: () => ({id: 'integration'})},
    ReplayDesmos: {mount(host) { assert(host); mountOrder.push('desmos'); return () => mountOrder.push('desmos destroyed'); }},
    ReplayGeometry: {has: () => true, mount(host) { assert(host); mountOrder.push('geometry'); return () => mountOrder.push('geometry destroyed'); }},
    ReplayLessonReader: {mount(host, options) {
      assert(host.querySelectorAll('[data-lesson-page]').every(page => !page.hidden), 'All widgets initially mount at visible dimensions');
      mountOrder.push('reader'); controller = Reader.mount(host, options); return controller;
    }},
  },
};
vm.createContext(integration);
const app = readFileSync('frontend/app.js', 'utf8');
vm.runInContext(app.slice(app.indexOf('function lesson(id, body) {'), app.indexOf('\nfunction construct(')), integration);
const body = {
  intro: 'Зачем нужно уравнение', formula: 'x+2=5', theory: ['Пункт A', 'Пункт B', 'Пункт C', 'Пункт D', 'Пункт E'],
  graph: {type: 'lines'}, examples: [{prompt: 'Пример A', steps: ['Первый шаг', 'Второй шаг']}, {prompt: 'Пример B', steps: ['Третий шаг']}],
  mistakes: [{error: 'Ошибка A', explanation: 'Причина A'}], checks: [{prompt: 'Вопрос A', answer: 'Ответ A'}, {prompt: 'Вопрос B', answer: 'Ответ B'}],
};
integration.lesson('integration', body);
assert.deepEqual(mountOrder, ['graph', 'desmos', 'geometry', 'reader']);
const actualPages = lessonRoot.querySelectorAll('[data-lesson-page]');
assert.equal(actualPages.length, 10);
assert.deepEqual(actualPages.slice(0, 3).map(page => page.querySelectorAll('li').length), [2, 2, 1], 'Theory is delivered in short cards');
assert.deepEqual(actualPages.slice(0, 3).map(page => page.querySelector('ol').getAttribute('start')), ['1', '3', '5']);
assert.equal(actualPages.filter(page => page.textContent.includes('Зачем нужно уравнение')).length, 1);
for (const expected of [...body.theory, body.formula, ...body.examples.flatMap(example => [example.prompt, ...example.steps]), ...body.mistakes.flatMap(item => [item.error, item.explanation]), ...body.checks.flatMap(item => [item.prompt, item.answer])])
  assert(lessonRoot.textContent.includes(expected), 'Renderer retains ' + expected);
const graphPage = actualPages.find(page => page.querySelector('#lesson-graph'));
assert(graphPage.querySelector('#lesson-desmos')); assert(graphPage.querySelector('#lesson-diagram'));
assert.equal(actualPages.filter(page => page.querySelector('.lesson-example')).length, 2);
assert.equal(actualPages.filter(page => page.querySelector('.lesson-check')).length, 2);
const completeAction = lessonRoot.querySelector('#complete-lesson');
assert.equal(completeAction.parentNode, actualPages.at(-1)); assert.equal(completeAction.parentNode.hidden, true);
assert.equal(lessonRoot.querySelector('#practice-start').closest('[data-lesson-page]'), null, 'Practice remains available beside every step');
click(lessonRoot.querySelector('#practice-start')); assert.deepEqual(practiceCalls, ['integration']);
controller.goTo(actualPages.length - 1); assert.equal(requests.length, 0, 'Paging never persists lesson completion');
click(completeAction);
integration.pendingAction.then(() => {
  assert.equal(requests.length, 1); assert.equal(requests[0].url, 'lessons/integration/complete');
  assert.equal(completeAction.getAttribute('aria-disabled'), 'true');
  assert.equal(lessonRoot.querySelector('#lesson-confirmation').textContent, 'Прохождение сохранено в прогрессе.');
  click(completeAction); assert.equal(requests.length, 1, 'Completion remains an explicit idempotent action');
  cleanup.splice(0).forEach(dispose => dispose());
  assert.equal(lessonRoot.querySelector('.lesson-reader-navigation'), null);
  assert.deepEqual(mountOrder.slice(-3), ['graph destroyed', 'desmos destroyed', 'geometry destroyed']);
  console.log('Lesson reader: navigation, swipe/input guards, accessible focus, native MathML/drafts, safe restore, cleanup, real lesson pagination, widget mounting and explicit completion passed');
}).catch(error => { console.error(error); process.exitCode = 1; });
