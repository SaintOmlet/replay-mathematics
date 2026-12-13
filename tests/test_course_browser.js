'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),{execFileSync}=require('node:child_process');
const ctx={window:{}};vm.createContext(ctx);vm.runInContext(fs.readFileSync('frontend/course-browser.js','utf8'),ctx);
const topics=JSON.parse(execFileSync('python',['-X','utf8','-B','-c','import json;from backend.curriculum import public_topics;print(json.dumps(public_topics()))'],{encoding:'utf8',maxBuffer:4*1024*1024}));
const browser=ctx.window.ReplayCourseBrowser,groups=browser.units(topics);
assert.equal(groups.length,31);assert.equal(groups.flatMap(g=>g.topics).length,205);
assert(groups.every(g=>g.topics.every(t=>t.grade===g.grade&&t.subject===g.subject&&!t.satOnly)));
function mount(path='') {
  const elements=Object.fromEntries(['search','content','status'].map(k=>[k,{value:'',innerHTML:'',textContent:'',events:new Map(),addEventListener(t,f){this.events.set(t,f);},removeEventListener(t){this.events.delete(t);}}]));
  const host={innerHTML:'',events:new Map(),querySelector(s){return elements[s.match(/data-course-(\w+)/)[1]];},addEventListener(t,f){this.events.set(t,f);},removeEventListener(t){this.events.delete(t);}};
  const actions=[];const dispose=browser.mount(host,{topics,path,progress:[{id:'linear',answered:6,lessonCompleted:true,mastered:true}],onPractice:(id)=>actions.push(['practice',id]),onUnitTest:id=>actions.push(['test',id])});
  return {host,elements,actions,dispose,search(value){elements.search.value=value;elements.search.events.get('input')();},click(kind,value){const target={closest(s){return s==='[data-course-'+kind+']'?{getAttribute:()=>value}:null;}};host.events.get('click')({target});}};
}
const home=mount();assert(home.host.innerHTML.includes('Математика'));assert(!home.host.innerHTML.includes('course-grades--large'));assert(!home.host.innerHTML.includes('БЖБ'));assert.equal(home.elements.content.innerHTML,'');assert(!home.host.innerHTML.includes('Как заниматься'));assert.equal((home.host.innerHTML.match(/class="course-grade"/g)||[]).length,3);assert(!home.elements.content.innerHTML.includes('#lesson/'));assert(!home.host.innerHTML.includes('Все классы</button>'));home.dispose();
for(const grade of [7,8,9])for(const subject of ['algebra','geometry']){
  const w=mount(grade+'/'+subject);assert(w.host.innerHTML.includes('aria-current="page"'));assert(!w.host.innerHTML.includes('БЖБ'));const selected=groups.filter(g=>g.grade===grade&&g.subject===subject);
  assert.equal((w.elements.content.innerHTML.match(/class="course-unit-row"/g)||[]).length,selected.length);
  assert(!w.elements.content.innerHTML.includes('#lesson/'),'Unit directory does not dump all lessons');
  for(const u of selected)assert(w.elements.content.innerHTML.includes('#topics/'+grade+'/'+subject+'/'+u.id));w.dispose();
}
const unit=groups.find(g=>g.topics.some(t=>t.level==='workshop')),path=unit.grade+'/'+unit.subject+'/'+unit.id,w=mount(path);
assert(w.elements.content.innerHTML.includes('Тест по разделу'));assert(w.elements.content.innerHTML.includes('<details class="course-workshop">'));assert(!w.elements.content.innerHTML.includes('course-workshop" open'));
const core=unit.topics.find(t=>t.level!=='workshop');w.click('test',unit.id);assert.deepEqual(w.actions[0],['test',unit.id]);w.click('practice',core.id);assert.deepEqual(w.actions[1],['practice',core.id]);
w.search('несуществующая тема');assert(w.elements.content.innerHTML.includes('Найдено тем: 0'));w.search('<img>');assert(!w.elements.content.innerHTML.includes('<img>'));w.search('');assert(w.elements.content.innerHTML.includes('Тест по разделу'));w.dispose();assert.equal(w.host.events.size,0);assert.equal(w.elements.search.events.size,0);
const search=mount();search.search('урав');assert(search.elements.content.innerHTML.includes('#lesson/'));assert(search.elements.status.textContent.startsWith('Найдено тем:'));search.dispose();
// A browser Back remount must retain the user's search and expanded results,
// while another grade keeps its own search context.
const savedSearch=new Map();ctx.sessionStorage={getItem:key=>savedSearch.get(key)||null,setItem:(key,value)=>savedSearch.set(key,value)};
const before=mount();before.search('а');before.click('more','');
const priorResults=before.elements.content.innerHTML;before.dispose();
const after=mount();assert.equal(after.elements.search.value,'а');assert.equal(after.elements.content.innerHTML,priorResults);after.dispose();
const otherGrade=mount('9/geometry');assert.equal(otherGrade.elements.search.value,'');assert(otherGrade.elements.content.innerHTML.includes('course-unit-row'));otherGrade.dispose();
savedSearch.set('replay-course-search-v1:','{broken');const broken=mount();assert.equal(broken.elements.search.value,'');broken.dispose();
ctx.sessionStorage={getItem(){throw Error('blocked');},setItem(){throw Error('blocked');}};
const blocked=mount();blocked.search('урав');assert(blocked.elements.content.innerHTML.includes('#lesson/'));blocked.dispose();
console.log('Course browser PASS: all205 school topics/31units, class/subject directories, compact home, optional workshops, scoped BJB/actions, search and cleanup');
