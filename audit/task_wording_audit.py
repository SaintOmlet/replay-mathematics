"""Review actual display output per school family and map it to all goal rows."""
import copy
import json
from pathlib import Path
import re
from backend.curriculum import TOPICS,generate
from backend.task_presentation import present

ROOT=Path(__file__).resolve().parent.parent
ENTRY_PROSE=re.compile(r'\b(?:формат|введи|введите|вводи)\b|через\s*[|;]',re.IGNORECASE)


def review():
    topics=[];residuals=[];checks=0
    for topic in TOPICS:
        if topic.get('satOnly'):continue
        families=[]
        for index in range(topic['families']):
            examples=[]
            for offset in (0,56,99):
                q=generate(topic['id'],index*100+offset);before=copy.deepcopy(q)
                view=present(q);assert q==before
                assert not ({'answer','solution'}&view.keys())
                assert view['prompt'].strip()
                if 'fullPrompt' in view:assert view['fullPrompt']==q['prompt']
                json.dumps(view,ensure_ascii=False)
                visible=view['prompt']+' '+ ' '.join(r['text'] for r in view.get('givens',[]))+' '+ ' '.join(view.get('system',[]))
                if ENTRY_PROSE.search(visible):residuals.append({'topic':topic['id'],'family':q['family'],'seed':q['seed'],'visible':visible})
                examples.append({'seed':q['seed'],'presentation_changed':view!={'prompt':q['prompt']},'headline_chars':len(view['prompt']),'visible_chars':len(visible),'closed_full_prompt':'fullPrompt' in view})
                checks+=1
            families.append({'index':index,'family':q['family'],'kind':(q.get('response') or {}).get('kind','number'),'samples':examples})
        topics.append({'topic':topic['id'],'families':families})
    reviewed={r['topic'] for r in topics}
    original=json.loads((ROOT/'audit/goal-action-review-20261212.json').read_text(encoding='utf8'))
    goals=[]
    def topic_ids(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key=='topic' and isinstance(item,str):yield item
                else:yield from topic_ids(item)
        elif isinstance(value,list):
            for item in value:yield from topic_ids(item)
    for row in original['rows']:
        linked=row.get('actual_topics') or sorted(set(topic_ids(row)))
        assert linked and set(linked)<=reviewed,(row['code'],linked)
        goals.append({'subject':row['subject'],'code':row['code'],'topics':linked,'wording_reviewed':True})
    assert len(goals)==262
    changed=sum(any(s['presentation_changed'] for s in family['samples']) for topic in topics for family in topic['families'])
    return {'date':'2026-12-13','scope':'Russian school task presentation; English SAT unchanged; no grading or generator changes',
            'goal_rows_reviewed':len(goals),'topics_reviewed':len(topics),'families_reviewed':sum(len(t['families']) for t in topics),
            'families_with_changed_display':changed,
            'sample_variants_checked':checks,'entry_prose_residuals':residuals,
            'limitations':['Three display samples per family; not a new exhaustive grading audit.','Long mathematical givens and narrative word problems remain visible.'],
            'goals':goals,'topics':topics}


if __name__=='__main__':
    report=review()
    target=ROOT/'audit/task-wording-review-20261213.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('goals','topics','entry_prose_residuals')},ensure_ascii=False))
    print('entry_prose_residuals:',len(report['entry_prose_residuals']))
    if report['entry_prose_residuals']:raise SystemExit(1)
