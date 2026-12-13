"""Similarity criteria derived through authored auxiliary scaling and congruence."""
from collections import Counter
import itertools

from .grading import AnswerError
from . import geometry_proof as base
from . import geometry_metric_proof as metric


def expected(text,response):return metric.parse(text,response)
def length(a,b):return f'len({a},{b})'
def angle(a,o,b):return f'ang({a},{o},{b})'
def pred(name,points,response):return expected(name+'('+','.join(points)+')',response)


def congruence(rule,entries,claim,response):
    if rule not in ('congruence_SSS','congruence_SAS','congruence_ASA') or claim.kind!='congruent':return False
    p,q=claim.data[:3],claim.data[3:];facts=[e.fact for e in entries]
    triangles=[f for f in facts if f.kind=='triangle'];eqs=[f for f in facts if f.kind=='eq']
    if len(facts)!=5 or len(eqs)!=3 or Counter(triangles)!=Counter([pred('triangle',p,response),pred('triangle',q,response)]):return False
    side=lambda i,j:expected(length(p[i],p[j])+'='+length(q[i],q[j]),response)
    ang=lambda k:expected(angle(p[(k+1)%3],p[k],p[(k+2)%3])+'='+angle(q[(k+1)%3],q[k],q[(k+2)%3]),response)
    if rule=='congruence_SSS':return Counter(eqs)==Counter([side(0,1),side(1,2),side(0,2)])
    if rule=='congruence_SAS':return any(Counter(eqs)==Counter([side(k,(k+1)%3),side(k,(k+2)%3),ang(k)]) for k in range(3))
    return any(Counter(eqs)==Counter([ang(i),ang(j),side(i,j)]) for i,j in ((0,1),(0,2),(1,2)))


def auxiliary_rule(rule,entries,claim,response):
    facts=[e.fact for e in entries]
    if rule=='scaled_right' and len(facts)==2:
        aux=next((f for f in facts if f.kind=='scaled_copy'),None);right=next((f for f in facts if f.kind=='right_triangle'),None)
        if aux is None or right is None:return False
        d,e,f,a,b,g,h=aux.data;source=(d,e,f);image=(d,g,h)
        return any(right==pred('right_triangle',(source[(k+1)%3],source[(k+2)%3],source[k]),response) and claim==pred('right_triangle',(image[(k+1)%3],image[(k+2)%3],image[k]),response) for k in range(3))
    if len(facts)==1 and facts[0].kind=='scaled_copy':
        d,e,f,a,b,g,h=facts[0].data
        if rule=='scaled_triangle':return claim==pred('triangle',(d,g,h),response)
        if rule=='scaled_base':return claim==expected(length(d,g)+'='+length(a,b),response)
        if rule=='scaled_angles':return claim in [expected(angle(x,o,y)+'='+angle(u,v,w),response) for (x,o,y),(u,v,w) in [((e,d,f),(g,d,h)),((d,e,f),(d,g,h)),((d,f,e),(d,h,g))]]
        if rule=='scaled_products':return claim in [expected(length(d,e)+'*'+length(d,h)+'='+length(d,f)+'*'+length(d,g),response),expected(length(d,e)+'*'+length(g,h)+'='+length(e,f)+'*'+length(d,g),response)]
    if rule=='similarity_definition' and len(facts)==2 and claim.kind=='similar':
        aux=next((f for f in facts if f.kind=='scaled_copy'),None);cong=next((f for f in facts if f.kind=='congruent'),None)
        if aux is None or cong is None:return False
        d,e,f,a,b,g,h=aux.data
        p,q=claim.data[:3],claim.data[3:]
        # Normalization may permute the simultaneous correspondence; check each
        # way of writing it, rather than inferring a target-specific match.
        for order in itertools.permutations(range(3)):
            first=tuple(p[k] for k in order);second=tuple(q[k] for k in order)
            if second!=(d,e,f) or first[:2]!=(a,b):continue
            if cong==pred('congruent',first+(d,g,h),response):return True
        return False
    return False


def matches(raw,response,target=None):
    value=base.decode(raw)
    if not isinstance(value,dict) or set(value)!={'steps','final'} or not isinstance(value['steps'],list) or not 1<=len(value['steps'])<=32 or not isinstance(value['final'],list) or not 1<=len(value['final'])<=4:raise AnswerError('Нужны1…32 собственных шага и1…4 итоговые ссылки.')
    base.symbols(response);givens=response.get('givens',[]);goals=[metric.parse(goal,response) for goal in response.get('goals',[])]
    if not isinstance(givens,list) or len(givens)>16 or not 1<=len(goals)<=4:raise AnswerError('Неверные данные общего доказательства подобия.')
    env={};introduced=set(response['symbols']['points'])-set(response.get('freshPoints',[]));allowed=set(response.get('allowedRules',[]))
    for k,g in enumerate(givens,1):
        if g.get('id')!='g'+str(k):raise AnswerError('Неверные номера данных.')
        env[g['id']]=base.Entry(metric.parse(g['fact'],response),linear=metric.raw_poly(g['fact'],response))
    for index,step in enumerate(value['steps'],1):
        if not isinstance(step,dict) or not {'rule','refs','claim'}<=set(step) or set(step)-{'rule','refs','claim','weights'}:raise AnswerError('Шаг содержит правило, ссылки, собственный вывод и при необходимости множители.')
        rule=step['rule'];refs=step['refs'];weights=step.get('weights',[])
        if not isinstance(rule,str) or rule not in allowed or not isinstance(refs,list) or len(refs)>6 or any(not isinstance(r,str) or r not in env for r in refs) or len(set(refs))!=len(refs) or not isinstance(weights,list) or len(weights)>6 or any(not isinstance(w,str) or len(w)>160 for w in weights):raise AnswerError('Неизвестное правило, ссылка вперёд или недопустимый множитель.')
        if rule!='polynomial_combine' and weights:raise AnswerError('Множители допустимы только для polynomial_combine.')
        claim=metric.parse(step['claim'],response);entries=[env[ref] for ref in refs]
        if rule=='construct_scaled':
            if claim.kind!='scaled_copy' or len(entries)!=2 or any(e.fact.kind!='triangle' for e in entries):raise AnswerError('Нужны два исходных треугольника и собственная масштабная конструкция.')
            d,e,f,a,b,g,h=claim.data
            if not any(entry.fact==pred('triangle',(d,e,f),response) for entry in entries) or not any({a,b}<=set(entry.fact.data) for entry in entries):raise AnswerError('Неверный исходный треугольник либо базовый отрезок.')
            if not {d,e,f,a,b}<=introduced or g in introduced or h in introduced or g==h or any(x not in response.get('freshPoints',[]) for x in (g,h)):raise AnswerError('Вспомогательные вершины должны быть новыми; исходные уже введены.')
            introduced.update((g,h))
        elif not metric.algebra_rule(rule,entries,claim,weights,response) and not metric.geometry_rule(rule,entries,claim,response) and not congruence(rule,entries,claim,response) and not auxiliary_rule(rule,entries,claim,response):raise AnswerError(f'Шаг{index}: нет вывода по указанному правилу и посылкам.')
        env['s'+str(index)]=base.Entry(claim,linear=metric.raw_poly(step['claim'],response))
    if any(not isinstance(ref,str) or ref not in env for ref in value['final']) or len(set(value['final']))!=len(value['final']):raise AnswerError('Неизвестные итоговые ссылки.')
    return {env[ref].fact for ref in value['final']}==set(goals)
