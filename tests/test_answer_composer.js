'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {spawnSync} = require('node:child_process');
const vm = require('node:vm');

class UIEvent { constructor(type, options = {}) {Object.assign(this, {type, bubbles: false}, options);} }
class Element {
  constructor(tag) {this.tagName = tag.toUpperCase(); this.children = []; this.attributes = new Map(); this.events = new Map(); this.value = ''; this.disabled = false; this._text = '';}
  append(...children) {children.forEach(child => {child.parentNode = this; this.children.push(child);});}
  replaceChildren(...children) {this.children.forEach(child => {child.parentNode = null;}); this.children = []; this.append(...children);}
  insertBefore(child, next) {const index = next ? this.children.indexOf(next) : -1; child.parentNode = this; if (index < 0) this.children.push(child); else this.children.splice(index, 0, child);}
  removeChild(child) {const index = this.children.indexOf(child); if (index >= 0) {this.children.splice(index, 1); child.parentNode = null;}}
  get nextSibling() {const siblings = this.parentNode?.children || []; return siblings[siblings.indexOf(this) + 1] || null;}
  focus() {}
  setSelectionRange(start, end) {this.selectionStart = start; this.selectionEnd = end;}
  set textContent(value) {this._text = String(value); this.replaceChildren();}
  get textContent() {return this._text + this.children.map(child => child.textContent).join(' ');}
  setAttribute(name, value) {this.attributes.set(name, String(value));}
  addEventListener(type, fn) {if (!this.events.has(type)) this.events.set(type, new Set()); this.events.get(type).add(fn);}
  removeEventListener(type, fn) {this.events.get(type)?.delete(fn);}
  dispatchEvent(event) {event.target ??= this; [...(this.events.get(event.type) || [])].forEach(fn => fn(event)); if (event.bubbles) this.parentNode?.dispatchEvent(event);}
}
const descendants = node => node.children.flatMap(child => [child, ...descendants(child)]);
const attr = (node, key) => node.attributes.get(key);
const context = {window: {}, document: {createElement: tag => new Element(tag)}, Event: UIEvent};
vm.createContext(context); vm.runInContext(readFileSync('frontend/input-help.js', 'utf8'), context); vm.runInContext(readFileSync('frontend/answer-composer.js', 'utf8'), context);
const api = context.window.ReplayAnswerComposer;
function mount(kind, raw = '', extra = {}) {
  const form = new Element('form'), host = new Element('div'), answer = new Element('input'); answer.value = raw;
  form.append(host, answer); const changes = [];
  form.addEventListener('input', event => {if (event.target === answer) changes.push(answer.value);});
  const cleanup = api.mount(host, {kind, ...extra}, answer);
  const find = (name, value) => descendants(host).find(node => attr(node, name) === value);
  return {form, host, answer, cleanup, changes, fieldset: host.children[0],
    input(key, value) {const node = find('data-composer-field', key); assert.ok(node, key); node.value = value; node.dispatchEvent(new UIEvent('input', {bubbles: true}));},
    click(key) {const node = find('data-composer-action', key); assert.ok(node, key); if (!node.disabled) node.dispatchEvent(new UIEvent('click'));},
    field(key) {return find('data-composer-field', key);},
    preview() {return descendants(host).find(node => node.tagName === 'OUTPUT').textContent;}};
}
const fractionHelp = mount('fraction');
const fractionRules = descendants(fractionHelp.host).find(node=>node.tagName==='DETAILS');
assert(fractionRules&&!fractionRules.open);assert.match(fractionRules.textContent,/Правила ввода/);assert.match(fractionRules.textContent,/сокращённую дробь/);
assert(fractionHelp.host.textContent.includes('Заполни числитель и знаменатель.'));assert.equal(fractionHelp.changes.length,0);fractionHelp.cleanup();
const englishHost=new Element('div'),englishAnswer=new Element('input');
const englishCleanup=api.mount(englishHost,{kind:'fraction'},englishAnswer,{lang:'en'});
assert(descendants(englishHost).some(node=>node.tagName==='SUMMARY'&&node.textContent==='Input rules'));englishCleanup();
for (const kind of ['pair', 'fraction', 'roots', 'algebraic_roots', 'interval', 'interval_set', 'algebraic_intervals', 'sequence', 'algebraic_pairs']) {
  assert.equal(api.supports({kind}), true); const fresh = mount(kind); assert.equal(fresh.answer.value, ''); assert.equal(fresh.changes.length, 0);
  assert.ok(descendants(fresh.host).filter(node => node.tagName === 'INPUT').every(node => node.value === ''), 'No answer-key defaults'); fresh.cleanup();
}
for (const kind of ['number', 'expression', 'function', 'geometry_proof', 'unknown']) assert.equal(api.supports({kind}), false);
const pair = mount('pair', '', {parts: ['Абсцисса', 'Ордината']});
assert.equal(attr(pair.field('0'), 'aria-label'), 'Абсцисса');
pair.input('0', '−3/2'); pair.input('1', '0'); assert.equal(pair.answer.value, '-3/2;0'); assert.equal(pair.preview(), '(-3/2;0)');
const fraction = mount('fraction'); fraction.input('0', '-3'); fraction.input('1', '11'); assert.equal(fraction.answer.value, '-3/11');
fraction.input('1', ''); assert.equal(fraction.answer.value, '-3');
const roots = mount('roots'); roots.input('0', '-2'); roots.click('add'); roots.input('1', '0'); roots.click('add'); roots.input('2', '3/2');
assert.equal(roots.answer.value, '-2;0;3/2'); assert.equal(roots.preview(), '{-2;0;3/2}');
roots.input('1', '-2'); assert.equal(roots.answer.value, '-2;-2;3/2', 'Duplicates remain incorrect, never silently deduplicated');
roots.click('empty'); assert.equal(roots.answer.value, '∅'); roots.click('normal'); assert.equal(roots.answer.value, '-2;-2;3/2');
roots.click('remove-1'); assert.equal(roots.answer.value, '-2;3/2');
const interval = mount('interval'); interval.input('0-left', '-3'); interval.input('0-right', '2'); interval.click('0-left-closed');
assert.equal(interval.answer.value, '[-3;2)'); interval.click('0-left-infinity'); assert.equal(interval.answer.value, '(-inf;2)');
interval.click('0-left-closed'); assert.equal(interval.answer.value, '(-inf;2)', 'Infinity cannot be included'); interval.click('0-right-closed');
assert.equal(interval.answer.value, '(-inf;2]');
const union = mount('interval_set'); union.click('0-left-infinity'); union.input('0-right', '2'); union.click('0-right-closed');
union.click('add'); union.input('1-left', '5'); union.click('1-left-closed'); union.click('1-right-infinity');
assert.equal(union.answer.value, '(-inf;2] U [5;+inf)'); assert.equal(union.preview(), '(−∞;2] ∪ [5;+∞)');
union.click('add-point'); union.input('2-point', '-1/2'); assert.equal(union.answer.value, '(-inf;2] U [5;+inf) U {-1/2}');
union.click('all'); assert.equal(union.answer.value, 'R'); union.click('empty'); assert.equal(union.answer.value, '∅'); union.cleanup.reset(); assert.equal(union.answer.value, '');
const algebraic = mount('algebraic_intervals'); algebraic.input('0-left', '1-√(3)'); algebraic.input('0-right', '1+sqrt(3)'); algebraic.click('0-right-closed');
assert.equal(algebraic.answer.value, '(1-√(3);1+sqrt(3)]');
const singlePoint = mount('interval_set'); singlePoint.click('add-point'); singlePoint.input('0-point', '-3/2');
assert.equal(singlePoint.answer.value, '{-3/2}', 'An initial point never leaves an unwanted blank interval in the answer');
const radical = mount('algebraic_roots'); radical.click('sqrt-0'); radical.input('0', '-√(8)/2'); radical.click('add'); radical.input('1', '√(2)');
assert.equal(radical.answer.value, '-√(8)/2;√(2)');
for (const [kind, raw] of [
  ['pair', '-3/2;0'], ['fraction', '-3/11'], ['roots', '-2;0;3/2'], ['roots', '∅'],
  ['interval', '(-inf;2]'], ['interval_set', '(-inf;2] U [5;+inf)'], ['interval_set', '{-1/2;2} U (3;+inf)'],
  ['interval_set', 'R'], ['interval_set', '∅'], ['algebraic_intervals', '(1-√(3);1+sqrt(3)]'],
  ['roots', '2;'], ['interval_set', '(;2]'],
]) {
  const restored = mount(kind, raw); assert.equal(restored.changes.length, 0); assert.ok(!restored.host.textContent.includes('не удалось'), raw);
  const roundtrip = restored.answer.value; restored.cleanup.refresh(); assert.equal(restored.answer.value, roundtrip); restored.cleanup();
}
const external = mount('roots', '2'); external.answer.value = '-3;0'; external.cleanup.refresh(); assert.equal(external.field('0').value, '-3'); assert.equal(external.field('1').value, '0'); assert.equal(external.changes.length, 0);
external.answer.value = ''; external.cleanup.refresh(); assert.equal(external.field('0').value, ''); assert.equal(external.answer.value, '');
const bad = mount('interval_set', 'not a set'); assert.equal(bad.answer.value, 'not a set'); assert.ok(bad.host.textContent.includes('не удалось')); bad.click('reset'); assert.equal(bad.answer.value, '');
const bounded = mount('roots'); for (let index = 1; index <= 20; index++) bounded.click('add'); assert.equal(descendants(bounded.host).filter(node => node.tagName === 'INPUT').length, 16);
const expiry = mount('roots', '2'); const staleInput = expiry.field('0'); expiry.fieldset.disabled = true; expiry.input('0', '3'); expiry.click('empty'); assert.equal(expiry.answer.value, '2');
expiry.fieldset.disabled = false; expiry.answer.disabled = true; expiry.input('0', '4'); assert.equal(expiry.answer.value, '2'); expiry.answer.disabled = false;
expiry.cleanup(); expiry.cleanup(); staleInput.value = '5'; staleInput.dispatchEvent(new UIEvent('input')); expiry.click('empty'); assert.equal(expiry.answer.value, '2');
const ancestor = mount('roots', '2'); ancestor.form.disabled = true; ancestor.input('0', '4'); assert.equal(ancestor.answer.value, '2');
assert.ok(!union.host.textContent.includes('∩') && !union.host.textContent.includes('∈'), 'Do not advertise syntax backend cannot grade');

const steps = [{value: 'a', label: 'Раскрой скобки'}, {value: 'b', label: 'Приведи подобные'}, {value: 'c', label: 'Вычисли ответ'}];
const order = mount('sequence', '', {options: steps}); order.click('step-b'); order.click('step-a'); order.click('step-c');
assert.equal(order.answer.value, 'b,a,c'); order.click('up-1'); assert.equal(order.answer.value, 'a,b,c');
assert.equal(order.preview(), steps.map(step => step.label).join(' → ')); order.click('step-a'); assert.equal(order.answer.value, 'a,b,c', 'No duplicate steps');
order.click('down-0'); assert.equal(order.answer.value, 'b,a,c'); order.click('remove-0'); assert.equal(order.answer.value, 'a,c');
const restoredOrder = mount('sequence', 'c,a,b', {options: steps}); assert.equal(restoredOrder.answer.value, 'c,a,b'); assert.equal(restoredOrder.changes.length, 0);
restoredOrder.cleanup.reset(); assert.equal(restoredOrder.answer.value, '');
const badOrder = mount('sequence', 'a,a', {options: steps}); assert.equal(badOrder.answer.value, 'a,a'); assert.ok(badOrder.host.textContent.includes('не удалось'));
const pairs = mount('algebraic_pairs'); pairs.input('0-x', 'sqrt(8)/2'); pairs.input('0-y', '-3/2'); pairs.click('add'); pairs.input('1-x', '-sqrt(2)'); pairs.input('1-y', '0');
const finitePairs = pairs.answer.value; assert.equal(finitePairs, 'sqrt(8)/2;-3/2 | -sqrt(2);0');
const restoredPairs = mount('algebraic_pairs', '(sqrt(8)/2;-3/2) | (-sqrt(2);0)'); assert.equal(restoredPairs.answer.value, finitePairs); assert.equal(restoredPairs.changes.length, 0);
pairs.click('empty'); assert.equal(pairs.answer.value, '∅'); pairs.click('normal'); assert.equal(pairs.answer.value, finitePairs);
pairs.click('dependent'); assert.equal(pairs.answer.value, '∞:', 'Dependent curve must be authored, never prefilled');
pairs.input('relation', 'y=x^2+1'); const dependentPairs = pairs.answer.value; assert.equal(dependentPairs, '∞:y=x^2+1');
const restoredCurve = mount('algebraic_pairs', dependentPairs); assert.equal(restoredCurve.field('relation').value, 'y=x^2+1'); assert.equal(restoredCurve.changes.length, 0);
restoredCurve.cleanup.reset(); assert.equal(restoredCurve.answer.value, '');
const boundedPairs = mount('algebraic_pairs'); for (let index = 0; index < 12; index++) boundedPairs.click('add');
assert.equal(descendants(boundedPairs.host).filter(node => node.tagName === 'INPUT').length, 16, 'At most eight coordinate pairs');
function toolbar(kind, value = '', variables) {
  const host = new Element('div'), input = new Element('input'); input.value = value; input.maxLength = 512; host.append(input);
  const cleanup = api.mountToolbar(input, {kind, variables}), node = host.children[1];
  return {host, input, node, cleanup, click(symbol) {const control = descendants(node).find(item => attr(item, 'data-toolbar-symbol') === symbol); assert.ok(control, symbol); control.dispatchEvent(new UIEvent('click'));},
    has(symbol) {return descendants(node).some(item => attr(item, 'data-toolbar-symbol') === symbol);}};
}
const expressionToolbar = toolbar('expression'); assert.equal(expressionToolbar.has('x'), true); assert.equal(expressionToolbar.has('y'), false); assert.equal(expressionToolbar.has('sqrt'), false); assert.equal(expressionToolbar.has('equals'), false);
expressionToolbar.click('x'); expressionToolbar.click('square'); expressionToolbar.click('+'); assert.equal(expressionToolbar.input.value, 'x^2+');
const twoVariables = toolbar('expression', '', ['x', 'y']); assert.equal(twoVariables.has('y'), true);
const radicalToolbar = toolbar('radical', '8'); radicalToolbar.input.setSelectionRange(0, 1); radicalToolbar.click('sqrt'); assert.equal(radicalToolbar.input.value, 'sqrt(8)');
assert.equal(radicalToolbar.has('x'), false); radicalToolbar.input.setSelectionRange(0, 7); radicalToolbar.click('fraction'); assert.equal(radicalToolbar.input.value, '(sqrt(8))/()'); assert.equal(radicalToolbar.input.selectionStart, 11);
radicalToolbar.input.value = 'sqrt(8)'; radicalToolbar.input.setSelectionRange(7, 7); radicalToolbar.input.disabled = true; radicalToolbar.click('square'); assert.equal(radicalToolbar.input.value, 'sqrt(8)');
radicalToolbar.input.disabled = false; radicalToolbar.cleanup(); radicalToolbar.cleanup(); radicalToolbar.click('square'); assert.equal(radicalToolbar.input.value, 'sqrt(8)'); assert.equal(radicalToolbar.host.children.length, 1);
const circleToolbar = toolbar('circle_equation'); assert.equal(circleToolbar.has('sqrt'), false); circleToolbar.click('x'); circleToolbar.click('square'); circleToolbar.click('+'); circleToolbar.click('y'); circleToolbar.click('square'); circleToolbar.click('equals');
circleToolbar.input.value += '25'; const circleRaw = circleToolbar.input.value; assert.equal(circleRaw, 'x^2+y^2=25');
const numberToolbar = toolbar('number'); assert.equal(numberToolbar.has('-'), true); assert.equal(numberToolbar.has('fraction'), true);
for (const symbol of ['x', 'y', 'sqrt', 'square', 'parentheses', 'multiply', '+', 'equals']) assert.equal(numberToolbar.has(symbol), false, symbol + ' is not part of rational number syntax');
numberToolbar.click('-'); numberToolbar.input.value += '3'; numberToolbar.input.setSelectionRange(2, 2); numberToolbar.click('fraction'); numberToolbar.input.value += '2';
assert.equal(numberToolbar.input.value, '-3/2', 'Numeric toolbar inserts a plain slash, never expression parentheses');
const numericRoots = mount('roots'); numericRoots.click('--0'); numericRoots.input('0', numericRoots.field('0').value + '3'); numericRoots.field('0').setSelectionRange(2, 2); numericRoots.click('fraction-0'); numericRoots.input('0', numericRoots.field('0').value + '2');
assert.equal(numericRoots.answer.value, '-3/2');
const numericInterval = mount('interval'); numericInterval.click('--0-left'); numericInterval.input('0-left', numericInterval.field('0-left').value + '3'); numericInterval.field('0-left').setSelectionRange(2, 2); numericInterval.click('fraction-0-left'); numericInterval.input('0-left', numericInterval.field('0-left').value + '2'); numericInterval.input('0-right', '1'); numericInterval.click('0-left-closed');
assert.equal(numericInterval.answer.value, '[-3/2;1)');
const splitFraction = mount('fraction'); splitFraction.click('--0'); splitFraction.input('0', splitFraction.field('0').value + '3'); splitFraction.input('1', '11');
assert.equal(splitFraction.answer.value, '-3/11');
assert.ok(!descendants(splitFraction.field('1').parentNode).some(node => attr(node, 'data-toolbar-symbol')), 'A positive integer denominator needs no sign or slash controls');
assert.ok(!descendants(splitFraction.field('0').parentNode).some(node => attr(node, 'data-toolbar-symbol') === 'fraction'), 'The split fraction already has its denominator field');

// The real deterministic backend independently checks the exact strings produced by this UI.
const cases = [
  ['pair', pair.answer.value, '-3/2;0', true], ['fraction', '-3/11', '-3/11', true],
  ['roots', '-2;0;3/2', '-2;0;1.5', true], ['roots', '-2;-2;3/2', '-2;3/2', 'error'],
  ['roots', '2;', '2', 'error'], ['roots', '∅', '∅', true],
  ['interval', interval.answer.value, '(-inf;2]', true], ['interval', '(-inf;2)', '(-inf;2]', false],
  ['interval_set', '(-inf;2] U [5;+inf)', '[5;+inf) U (-inf;2]', true],
  ['interval_set', '(-inf;2) U [5;+inf)', '(-inf;2] U [5;+inf)', false],
  ['interval_set', '{-1/2}', '[-0.5;-0.5]', true], ['interval_set', 'R', '(-inf;+inf)', true],
  ['interval_set', '∅', '(2;2)', true], ['interval_set', '[0;+inf]', '[0;+inf)', 'error'],
  ['interval_set', '(;2]', '(0;2]', 'error'], ['interval_set', '[3;2]', '[2;3]', 'error'],
  ['algebraic_roots', radical.answer.value, '-sqrt(2);sqrt(2)', true],
  ['algebraic_roots', 'sqrt(8)/2;sqrt(2)', 'sqrt(2)', 'error'],
  ['algebraic_intervals', algebraic.answer.value, '(1-sqrt(3);1+sqrt(3)]', true],
  ['algebraic_pairs', finitePairs, '-sqrt(8)/2;0 | sqrt(2);-1.5', true],
  ['algebraic_pairs', 'sqrt(2);0 | sqrt(8)/2;0', 'sqrt(2);0', 'error'],
  ['algebraic_pairs', '∅', '∅', true], ['algebraic_pairs', dependentPairs, '∞:2*y=2*x^2+2', true],
  ['algebraic_pairs', dependentPairs, '∞:y=x^2-1', false], ['algebraic_pairs', '∞:', '∞:y=x^2+1', 'error'],
  ['algebraic_pairs', '∞:0=0', '∞:y=x', 'error'], ['algebraic_pairs', '∞:y=sqrt(2)*x', '∞:y=x', 'error'],
  [{kind: 'sequence', options: steps}, 'a,b,c', 'a,b,c', true], [{kind: 'sequence', options: steps}, 'a,c,b', 'a,b,c', false],
  [{kind: 'sequence', options: steps}, 'a,a', 'a,b,c', 'error'],
  ['radical', 'sqrt(8)', '2*sqrt(2)', true], ['circle_equation', circleRaw, '(x-0)^2+(y-0)^2=25', true],
  ['roots', numericRoots.answer.value, '-1.5', true], ['interval', numericInterval.answer.value, '[-1.5;1)', true],
  ['fraction', splitFraction.answer.value, '-3/11', true],
];
const result = spawnSync('python', ['-X', 'utf8', '-c', 'import json,sys\nfrom backend.grading import structured_matches,AnswerError\nresult=[]\nfor kind,raw,target,_ in json.load(sys.stdin):\n try: result.append(structured_matches(raw,kind if isinstance(kind,dict) else {"kind":kind},target))\n except AnswerError: result.append("error")\nprint(json.dumps(result))'], {input: JSON.stringify(cases), encoding: 'utf8'});
assert.equal(result.status, 0, result.stderr);
assert.deepEqual(JSON.parse(result.stdout), cases.map(item => item[3]), 'UI output must preserve backend grading semantics');
console.log('Answer composer: input, symbols, drafts, lifecycle and real grading passed (' + cases.length + ' grading fixtures).');
