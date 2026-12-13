"use strict";
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { spawnSync } = require("node:child_process");
const vm = require("node:vm");
const context = { window: {} };
vm.createContext(context);
vm.runInContext(readFileSync("frontend/desmos-lessons.js", "utf8"), context);
const api = context.window.ReplayDesmosLessons;
const ids = [...api.ids()];
assert.equal(new Set(ids).size, ids.length);
assert.ok(ids.length === 63, `Expected 63 explicitly curated themes, got ${ids.length}`);
const curriculum = spawnSync("python", ["-B", "-c", "import json; from backend.curriculum import TOPICS; print(json.dumps([t['id'] for t in TOPICS]))"], {encoding:"utf8"});
assert.equal(curriculum.status, 0, curriculum.stderr);
const existing = new Set(JSON.parse(curriculum.stdout));
const instructions = new Set();
for (const id of ids) {
  assert.ok(existing.has(id), `Unknown curriculum topic ${id}`);
  const spec = api.get(id);
  assert.equal(spec.id,id); assert.equal(spec.degreeMode,false);
  assert.ok(spec.title.length >= 8 && spec.instructions.length >= 50, id);
  instructions.add(spec.instructions);
  assert.ok(spec.expressions.length >= 1 && spec.expressions.length <= 12, id);
  assert.equal(new Set(spec.expressions.map(x=>x.id)).size,spec.expressions.length);
  for (const expression of spec.expressions) {
    assert.ok(/^[a-z0-9-]+$/.test(expression.id));
    assert.equal(typeof expression.latex,'string'); assert.ok(expression.latex.length > 0 && expression.latex.length <= 512);
    assert.deepEqual(Object.keys(expression).sort(),['id','latex']);
  }
  assert.deepEqual(Object.keys(spec).sort(),['alternative','bounds','degreeMode','expressions','id','instructions','title']);
  assert.deepEqual(Object.keys(spec.bounds).sort(),['bottom','left','right','top']);
  Object.values(spec.bounds).forEach(value=>assert.ok(Number.isFinite(value)));
  assert.ok(spec.bounds.left < spec.bounds.right && spec.bounds.bottom < spec.bounds.top);
  const alt = spec.alternative;
  assert.ok(alt.summary.length >= 50 && /(\?|запиши|сравни|проверь|обоснуй|найди|отметь|измени|объясни)/i.test(alt.summary), `Alternative must offer an actual question or task: ${id}`);
  assert.ok(alt.columns.length >= 2 && alt.rows.length >= 2);
  for (const row of alt.rows) {
    assert.equal(row.length, alt.columns.length,id);
    row.forEach(value=>assert.ok(typeof value==='string' || (typeof value==='number'&&Number.isFinite(value))));
  }
  assert.equal(JSON.stringify(JSON.parse(JSON.stringify(spec))),JSON.stringify(spec));
  assert.equal(JSON.stringify(spec).includes('"answer"'),false,'Lesson spec cannot expose practice answer keys');
}
assert.equal(instructions.size,ids.length,'Each curated theme requires its own task');
for (const id of ['unknown', 'g7-monomials','g7-statistical-plots','g9-induction','sat-linear','__proto__','constructor','toString',null,{},42]) assert.equal(api.get(id),null);
for (const [id,why] of Object.entries(api.exclusions)) {
  assert.ok(existing.has(id), `Unknown excluded id ${id}`); assert.equal(api.get(id),null);
  assert.ok(typeof why==='string' && why.length > 25);
}
const copy = api.get('lines'); copy.expressions[0].latex='modified'; copy.alternative.rows[0][0]=999; copy.bounds.left=-999;
assert.notEqual(api.get('lines').expressions[0].latex,'modified');
assert.notEqual(api.get('lines').alternative.rows[0][0],999); assert.notEqual(api.get('lines').bounds.left,-999);
const changedIds=api.ids(); changedIds.push('fake'); assert.equal(api.ids().includes('fake'),false);

// Independent numeric oracles for the finite lesson tables. No use of a
// generated answer key, Desmos evaluation, or eval on input expressions.
function number(value) {
  if (typeof value==='number') return value;
  const text=value.replace(/−/g,'-');
  if (text==='не определено') return undefined;
  const fraction=text.match(/^(-?\d+)\/(\d+)$/);
  if(fraction) return Number(fraction[1])/Number(fraction[2]);
  const radical=text.match(/^(-?)√(\d+)(?:\/(\d+))?$/);
  if(radical) return (radical[1] ? -1:1)*Math.sqrt(Number(radical[2]))/Number(radical[3]||1);
  const angle=text.match(/^(-?\d*)π(?:\/(\d+))?$/);
  if(angle) return (angle[1]==='' ? 1:angle[1]==='-' ? -1:Number(angle[1]))*Math.PI/Number(angle[2]||1);
  return Number(text);
}
function close(actual,expected,id) {
  if(expected===undefined) assert.equal(actual,undefined,id);
  else assert.ok(Number.isFinite(actual)&&Math.abs(actual-expected)<1e-10,`${id}: ${actual} != ${expected}`);
}
const checked = new Set();
function tables(themes,verify) {
  themes.forEach(id=>{ const spec=api.get(id); assert.ok(spec,id); spec.alternative.rows.forEach(row=>verify(row,id)); checked.add(id); });
}
tables(['lines','g7-line-graphs'],(r,id)=>close(number(r[1]),2*number(r[0])+1,id));
tables(['linear'],(r,id)=>{close(number(r[1]),2*number(r[0])+1,id); close(number(r[2]),5,id);});
tables(['g7-linear-inequalities','g7-authored-text-models'],(r,id)=>{close(number(r[1]),2*number(r[0])+1,id);assert.equal(r[2],number(r[1])<5?'да':'нет');});
tables(['g7-systems-full-pair','systems'],(r,id)=>{close(number(r[1]),2*number(r[0])+1,id);close(number(r[2]),-number(r[0])+4,id);});
tables(['g7-basic-curves','g7-curve-power2','g7-curve-power3','g7-curve-reciprocal'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x*x,id);close(number(r[2]),x*x*x,id);close(number(r[3]),2/x,id);});
tables(['g7-course-functions','g7-function-representations'],(r,id)=>close(number(r[1]),number(r[0])===1?undefined:1/(number(r[0])-1),id));
tables(['g8-discriminant','g8-complete-square','g8-parabola-graphs','g8-graph-reading','quadratics','g8-curve-quadratic'],(r,id)=>close(number(r[1]),(number(r[0])-1)**2-4,id));
tables(['g8-vieta'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x*x-5*x+6,id);});
tables(['g8-root-graph','g8-curve-root'],(r,id)=>close(number(r[1]),Math.sqrt(number(r[0])),id));
tables(['g8-substitution'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x**4-5*x*x+4,id);});
tables(['g8-rational-equations','g7-rational-domains-complete'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x===1?undefined:(x*x-1)/(x-1),id);close(number(r[2]),x+1,id);});
tables(['g8-quadratic-models','g8-course-quadratic-models','g8-authored-text-models'],(r,id)=>{const x=number(r[0]);close(number(r[1]),10-x,id);close(number(r[2]),x*(10-x),id);assert.ok(x>0&&x<10);});
tables(['g8-inequalities','g8-quadratic-solution-sets','g8-irrational-solution-sets'],(r,id)=>close(number(r[1]),(number(r[0])+1)*(number(r[0])-3),id));
tables(['g8-rational-systems-sets'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x===-2||x===3?undefined:(x-1)/((x+2)*(x-3)),id);});
tables(['g8-coordinate-geometry','g8-circle-equations-construction'],(r,id)=>close((number(r[1])-1)**2+(number(r[2])+2)**2,9,id));
tables(['g8-modulus-solutions'],(r,id)=>close(number(r[1]),Math.abs(number(r[0])**2-4),id));
tables(['g9-nonlinear-systems','g9-course-models','g9-authored-text-models','g9-complete-nonlinear-systems'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x*x,id);close(number(r[2]),2*x+3,id);});
tables(['g9-plane-inequalities','g9-course-regions'],(r,id)=>{close(number(r[1]),number(r[0])**2-1,id);close(number(r[2]),3,id);assert.ok(number(r[1])<=number(r[2]));});
tables(['g8-course-coordinates','g7-lines-and-graphical-systems','g7-authored-points-lines-order'],(r,id)=>close(2*number(r[0])+3*number(r[1]),6,id));
tables(['g9-unit-circle','g9-course-trig-circle','g9-authored-unit-circle'],(r,id)=>{const t=number(r[0]);close(number(r[1]),Math.cos(t),id);close(number(r[2]),Math.sin(t),id);});
tables(['g9-trig-identities'],(r,id)=>close(number(r[1]),Math.sin(number(r[0]))**2+Math.cos(number(r[0]))**2,id));
tables(['g9-angle-formulas'],(r,id)=>close(number(r[1]),Math.sin(number(r[0])+Math.PI/3),id));
tables(['g9-course-trig-reduction'],(r,id)=>{close(number(r[1]),Math.sin(number(r[0])/2),id);close(number(r[2]),Math.cos(number(r[0])/2),id);});
tables(['g9-course-sum-product'],(r,id)=>{const x=number(r[0]);close(number(r[1]),Math.sin(3*x)+Math.sin(x),id);close(number(r[2]),2*Math.sin(2*x)*Math.cos(x),id);});
tables(['g9-course-trig-properties','g9-exact-periodic-trig-properties'],(r,id)=>{const x=number(r[0]),s=Math.sin(x),c=Math.cos(x);close(number(r[1]),s,id);close(number(r[2]),c,id);close(number(r[3]),Math.abs(c)<1e-12?undefined:s/c,id);close(number(r[4]),Math.abs(s)<1e-12?undefined:c/s,id);});
tables(['g9-dot-product','g9-course-vectors','g9-geometric-vectors-and-angles'],(r,id)=>{const t=number(r[0]);close(number(r[1]),2*Math.cos(t),id);close(number(r[2]),2*Math.sin(t),id);close(number(r[3]),6*Math.cos(t),id);});
tables(['g9-plane-isometries'],(r,id)=>{close(number(r[3]),-number(r[1]),id);close(number(r[4]),number(r[2]),id);});
tables(['g9-similarity-homothety','g9-whole-figure-transformations'],(r,id)=>{close(number(r[3]),2*number(r[1]),id);close(number(r[4]),2*number(r[2]),id);});
tables(['g9-course-probability','g9-geometric-probability-measures'],(r,id)=>close(number(r[3]),number(r[1])*number(r[2]),id));
tables(['g9-coordinates-vectors'],(r,id)=>{
  const vectors={u:[3,1],v:[-1,2],'u+v':[3-1,1+2]}; close(number(r[1]),vectors[r[0]][0],id);close(number(r[2]),vectors[r[0]][1],id);
});
tables(['g9-authored-triangle-text-models'],(r,id)=>{const x=number(r[0]);close(number(r[1]),x,id);close(number(r[2]),20-x,id);});
assert.deepEqual([...checked].sort(),ids.sort(),'Every lesson table must have an independent math check');
console.log(`Desmos lessons checks passed: ${ids.length} curated curriculum topics, exclusions, immutable copies and every alternative table checked independently.`);
