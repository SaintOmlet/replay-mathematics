"""Synchronize explicitly reviewed modules with matrices and the continuation queue.

This records a human/agent review; it does not conduct a pedagogical review.
"""
import argparse
from collections import Counter,defaultdict
import json
from . import curriculum_coverage as coverage
from . import remaining_goals
from backend.curriculum import GRADE_MODULES

def record(modules,day):
    evidence=[item for module in modules for item in module.GOAL_EVIDENCE]
    selected={(item['subject'],item['code']) for item in evidence}
    goals=coverage.collect(True,selected,day)
    report=coverage.write_report(goals,day)
    current={(row['subject'],row['code']):row for row in goals}
    for subject,filename in (('algebra','REMAINING_ALGEBRA.json'),('geometry','REMAINING_GEOMETRY.json')):
        chosen={code for name,code in selected if name==subject}
        if not chosen:continue
        path=coverage.ROOT/filename
        data=json.loads(path.read_text(encoding='utf-8'))
        previous={row['code']:row for row in data['partialGoals']}
        batches=defaultdict(list)
        for code in chosen:
            row=current[subject,code];old=previous.get(code)
            if old:batches[old['batch']].append(code)
            sources=['backend/'+module.__name__.split('.')[-1]+'.py' for module in modules
                     if any(item['subject']==subject and item['code']==code for item in module.GOAL_EVIDENCE)]
            if row['status']=='F':
                finding=next((f for f in data.get('fullGoalFindings',[]) if f.get('code')==code),None)
                if finding is None:
                    finding={'code':code,'goal':row['goal']}
                    data.setdefault('fullGoalFindings',[]).append(finding)
                finding.update(status='F',verdict='reviewed_complete',reviewDate=day,
                               finding=row['evidence'],sources=sources,nextAction='DONE')
                if old:
                    finding.update(batch=old['batch'],previousFinding=old['gap'])
            elif old:
                old.update(evidence=row['evidence'],gap=row['evidence'],reviewDate=day)
                old['sources']=list(dict.fromkeys(old['sources']+sources))
        data['partialGoals']=[row for row in data['partialGoals'] if current[subject,row['code']]['status']=='P']
        if 'counts' in data:
            data.setdefault('baselineCounts',dict(data['counts']))
            data['counts']=dict(Counter(r['status'] for r in goals if r['subject']==subject))
        for batch,codes in batches.items():
            unfinished=[row['code'] for row in data['partialGoals'] if row['batch']==batch]
            entry={'batch':batch,'date':day,'status':'PARTIAL' if unfinished else 'DONE',
                   'goals':sorted(codes),'remaining':unfinished}
            data.setdefault('completedBatches',[])
            data['completedBatches']=[entry0 for entry0 in data['completedBatches'] if entry0['batch']!=batch]+[entry]
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    matrix,records,findings,notes=remaining_goals.load_queue()
    remaining_goals.REPORT.write_text(remaining_goals.render(matrix,records,findings,notes),encoding='utf-8')
    return report

if __name__=='__main__':
    available={module.__name__.split('.')[-1]:module for module in GRADE_MODULES if hasattr(module,'GOAL_EVIDENCE')}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module',action='append',required=True,choices=sorted(available))
    parser.add_argument('--date',required=True)
    args=parser.parse_args()
    print(json.dumps(record([available[name] for name in args.module],args.date),ensure_ascii=False))
