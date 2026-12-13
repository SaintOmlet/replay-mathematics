'use strict';

// Exercise the application's real test constructor and submitted session payload.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const topics = JSON.parse(execFileSync('python', ['-X', 'utf8', '-B', '-c',
  'import json;from backend.curriculum import public_topics;print(json.dumps(public_topics()))'],
  {encoding: 'utf8', maxBuffer: 4 * 1024 * 1024}));
let form, html, lastConfig, missingCount = 0;
function render(markup) {
  html = markup;
  const inputs = [...html.matchAll(/<input name="topics" type="checkbox" value="([^"]+)"( checked)?>/g)]
    .map(match => ({value: match[1], checked: Boolean(match[2]), focus() {},
      closest() {return {open: false};}}));
  const groups = [...html.matchAll(/data-test-grade="(\d+)"/g)].map(match => {
    const status = {textContent: ''};
    return {dataset: {testGrade: match[1]}, querySelector() {return status;},
      querySelectorAll() {return inputs.filter(input => input.checked &&
        String(topics.find(t => t.id === input.value).grade) === match[1]);}};
  });
  const buttons = [...html.matchAll(/data-select="([^"]+)"/g)].map(match => ({
    dataset: {select: match[1]}, addEventListener(event, fn) {this[event] = fn;},
    attributes: {}, setAttribute(name,value) {this.attributes[name]=value;},
  }));
  form = {inputs, buttons, settings: {count: '5', difficulty: 'mixed', secondsPerQuestion: '240'},
    addEventListener(event, fn) {this[event] = fn;},
    querySelector() {return {textContent: ''};},
    querySelectorAll(selector) {
      if(selector === 'input[name=topics]') return inputs;
      if(selector === 'input[name=topics]:checked') return inputs.filter(input => input.checked);
      if(selector === '[data-test-grade]') return groups;
      if(selector === '[data-select]') return buttons;
      throw new Error('Unexpected selector: ' + selector);
    },
  };
}
const ctx = {
  model: {topics},
  topicById: id => topics.find(t => t.id === id),
  esc: value => String(value),
  levelNames: {mixed: 'Все', easy: 'Лёгкий', medium: 'Средний', hard: 'Сложный'},
  heading: title => '<h1>' + title + '</h1>',
  setView: render,
  page: {querySelector() {return form;}},
  startSession: config => {lastConfig = config;},
  missing: () => {missingCount++;},
  message() {},
  external: () => '', links: {},
  FormData: class {
    constructor(value) {this.form = value;}
    getAll() {return this.form.inputs.filter(input => input.checked).map(input => input.value);}
    get(key) {return this.form.settings[key];}
  },
};
vm.createContext(ctx);
const source = fs.readFileSync('frontend/app.js', 'utf8');
vm.runInContext(source.slice(source.indexOf('function construct('), source.indexOf('\nfunction startSession(')), ctx);
const unitIds = [...new Set(topics.filter(t => !t.satOnly).map(t => t.unitId))];
for(const unitId of unitIds) {
  ctx.construct(unitId, false, true);
  const expected = topics.filter(t => t.unitId === unitId && !t.satOnly && t.level === 'core').map(t => t.id);
  assert.deepEqual(form.inputs.map(input => input.value), expected, 'BЖБ offers only the selected unit core: ' + unitId);
  assert(form.inputs.every(input => input.checked), 'Every core topic is selected initially');
  assert.match(html, /Тест · /);
  assert.equal(form.buttons.find(button=>button.dataset.select==='all').attributes['aria-pressed'],'true');
  assert(!form.buttons.some(button => /^[789]$/.test(button.dataset.select)), 'BЖБ cannot expand to a whole grade');
  form.buttons.find(button => button.dataset.select === 'clear').click();
  assert(form.inputs.every(input => !input.checked));
  form.buttons.find(button => button.dataset.select === 'all').click();
  form.submit({preventDefault() {}, submitter: {}});
  const payload = JSON.parse(JSON.stringify(lastConfig));
  assert.deepEqual(payload.topics, expected, 'Select all and submit preserve unit boundaries');
  assert.equal(payload.mode, 'test');
  assert.equal(payload.lang, 'ru');
  assert.equal(payload.count, 5);
  assert.equal(payload.secondsPerQuestion, 240);
  form.inputs[0].checked = false;
  form.submit({preventDefault() {}, submitter: {}});
  assert.deepEqual(Array.from(lastConfig.topics), expected.slice(1), 'Individual deselection is submitted');
}
assert.equal(unitIds.length, 31);
for(const id of ['not-a-unit', 'g7-sat', 'g8-sat', 'g9-sat']) {
  const before = missingCount;
  ctx.construct(id, false, true);
  assert.equal(missingCount, before + 1, 'SAT and unknown units cannot become school BЖБ');
}
ctx.construct('', false);
assert.deepEqual(form.inputs.map(input => input.value), topics.filter(t => !t.satOnly).map(t => t.id));
ctx.construct('sat-linear', true);
assert(form.inputs.every(input => topics.find(t => t.id === input.value).satReady));
assert.deepEqual(form.inputs.filter(input => input.checked).map(input => input.value), ['sat-linear']);
form.settings.secondsPerQuestion = '';
form.submit({preventDefault() {}, submitter: {}});
assert.equal(lastConfig.lang, 'en');
assert.equal(lastConfig.secondsPerQuestion, null);
console.log('BЖБ scope PASS: all31 unit core pools, initial/select-all/custom selections, session payloads, SAT isolation');
