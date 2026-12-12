"""Authored side/angle order, with explicit scoped trichotomy for converse."""
import itertools
import json
import math
import re
from fractions import Fraction as Q

from . import geometry_metric_proof as M,geometry_proof as B
from .curriculum_extensions import material
from .grading import AnswerError
from .geometry_logic_stage4 import ang,length
from .geometry_metric_curriculum import HELP as METRIC_HELP

TOPIC_ID='g7-authored-side-angle-order';LEGACY_LESSONS={}
HELP={**METRIC_HELP,
 'construct_side_cut':'Из triangle(A,B,C) и AB>AC отложить на открытом AB новую D с AD=AC; длины положительны, потому 0<AD<AB.',
 'side_cut_triangle':'Получить ACD или BCD из собственного внутреннего разбиения.',
 'side_cut_equal':'Записать AD=AC для своей отложенной точки.',
 'side_cut_exterior':'Применить независимо доказанную внешнюю строгую лемму G17 к BCD: ADC>CBD. Свойство порядка сторон здесь не используется.',
 'side_cut_ray':'D строго между A и B, поэтому CBD=ABC.',
 'side_cut_split':'D на открытом AB, потому ACB=ACD+DCB.',
 'positive_angle':'Внутренний угол доказанного невырожденного треугольника строго положителен.',
 'linear_combine':'Сложить исходные написанные равенства/строгие неравенства с рациональными ненулевыми коэффициентами через ;. Для строгих неравенств коэффициенты только положительные.',
 'side_trichotomy':'Из невырожденного треугольника записать side_trichotomy(A,B,C): ровно один случай AB=AC,AC>AB,AB>AC.',
 'case_equal':'Открыть ветвь AB=AC данной side_trichotomy.',
 'case_less':'Открыть ветвь AC>AB данной side_trichotomy.',
 'case_greater':'Открыть ветвь AB>AC данной side_trichotomy.',
 'side_order_direct':'Применить уже ДОКАЗАННОЕ в отдельной семье прямое сравнение сторон к данной строгой паре. В самой прямой семье правило отключено.',
 'strict_contradiction':'Строгое неравенство и равенство той же пары, либо два противоположных строгих неравенства дают false.',
 'order_cases_join':'Ссылки: trichotomy, false из equal, false из less, цель из greater. Все три отдельные ветви снимаются; смешивать их посылки до этого запрещено.'}


def expected(text,response):return M.parse(text,response)


def linear(entries,claim,weights,response):
    if not entries or len(weights)!=len(entries) or any(entry.fact.kind not in ('eq','gt') for entry in entries):return False
    result={};strict=False
    for entry,raw in zip(entries,weights):
        if not isinstance(raw,str) or len(raw)>24 or not re.fullmatch(r'[+-]?\d+(?:/\d+)?',raw):return False
        try:coefficient=Q(raw)
        except (ValueError,ZeroDivisionError):return False
        if not coefficient or entry.fact.kind=='gt' and coefficient<0:return False
        strict|=entry.fact.kind=='gt';result=M.add(result,entry.linear or {},coefficient)
    return claim==M.equation('gt' if strict else 'eq',result)


def derived(rule,entries,claim,response):
    facts=[entry.fact for entry in entries]
    if len(facts)==1 and facts[0].kind=='side_cut':
        a,b,c,d=facts[0].data
        texts={'side_cut_triangle':[f'triangle({a},{c},{d})',f'triangle({b},{c},{d})'],
               'side_cut_equal':[length(a,d)+'='+length(a,c)],
               'side_cut_exterior':[ang(a,d,c)+'>'+ang(c,b,d)],
               'side_cut_ray':[ang(c,b,d)+'='+ang(a,b,c)],
               'side_cut_split':[ang(a,c,b)+'='+ang(a,c,d)+'+'+ang(d,c,b)]}.get(rule,[])
        return any(claim==expected(text,response) for text in texts)
    if rule=='positive_angle' and len(facts)==1 and facts[0].kind=='triangle':return any(claim==expected(ang(a,b,c)+'>0',response) for a,b,c in itertools.permutations(facts[0].data))
    if rule=='side_order_direct' and len(facts)==2:
        triangle=next((fact for fact in facts if fact.kind=='triangle'),None);gt=next((fact for fact in facts if fact.kind=='gt'),None)
        if triangle is None or gt is None:return False
        return any(gt==expected(length(a,b)+'>'+length(a,c),response) and claim==expected(ang(a,c,b)+'>'+ang(a,b,c),response) for a,b,c in itertools.permutations(triangle.data))
    if rule=='side_trichotomy' and len(facts)==1 and facts[0].kind=='triangle' and claim.kind=='side_trichotomy':return set(claim.data)==set(facts[0].data)
    if rule=='strict_contradiction' and claim.kind=='false' and len(facts)==2:
        if all(fact.kind=='gt' for fact in facts):return not M.add(dict(facts[0].data),dict(facts[1].data))
        gt=next((fact for fact in facts if fact.kind=='gt'),None);eq=next((fact for fact in facts if fact.kind=='eq'),None)
        return gt is not None and eq is not None and M.equation('eq',dict(gt.data))==eq
    return False


def matches(raw,response,target=None):
    value=B.decode(raw)
    if not isinstance(value,dict) or set(value)!={'steps','final'} or not isinstance(value['steps'],list) or not 1<=len(value['steps'])<=32 or not isinstance(value['final'],list) or not 1<=len(value['final'])<=4:raise AnswerError('Нужны1…32 шага и1…4 итоговые ссылки.')
    B.symbols(response);goals=[expected(t,response) for t in response.get('goals',[])];givens=response.get('givens',[])
    if not 1<=len(goals)<=4 or not isinstance(givens,list) or len(givens)>16:raise AnswerError('Неверные исходные данные доказательства порядка.')
    env={};allowed=set(response.get('allowedRules',[]));introduced=set(response['symbols']['points'])-set(response.get('freshPoints',[]))
    for k,g in enumerate(givens,1):
        if g.get('id')!='g'+str(k):raise AnswerError('Нарушены номера данных.')
        env[g['id']]=B.Entry(expected(g['fact'],response),linear=M.raw_poly(g['fact'],response))
    for index,step in enumerate(value['steps'],1):
        if not isinstance(step,dict) or not {'rule','refs','claim'}<=set(step) or set(step)-{'rule','refs','claim','weights'}:raise AnswerError('Укажи правило, ссылки и собственный вывод.')
        rule=step['rule'];refs=step['refs'];weights=step.get('weights',[])
        if not isinstance(rule,str) or rule not in allowed or not isinstance(refs,list) or len(refs)>6 or any(not isinstance(ref,str) or ref not in env for ref in refs) or len(set(refs))!=len(refs) or not isinstance(weights,list) or len(weights)>6 or any(not isinstance(w,str) or len(w)>160 for w in weights):raise AnswerError('Неизвестное правило, повтор/ссылка вперёд или неверный множитель.')
        if rule!='linear_combine' and weights:raise AnswerError('Здесь множители используются только для linear_combine.')
        claim=expected(step['claim'],response);entries=[env[ref] for ref in refs];dependencies=frozenset().union(*(entry.assumptions for entry in entries))
        if rule.startswith('case_'):
            if len(entries)!=1 or entries[0].fact.kind!='side_trichotomy':raise AnswerError('Ветвь открывается только данной трихотомией.')
            a,b,c=entries[0].fact.data;expected_claim={'case_equal':length(a,b)+'='+length(a,c),'case_less':length(a,c)+'>'+length(a,b),'case_greater':length(a,b)+'>'+length(a,c)}.get(rule)
            if expected_claim is None or claim!=expected(expected_claim,response):raise AnswerError('Ветвь должна содержать ровно одно указанное сравнение, а не цель иной пары.')
            dependencies=dependencies|frozenset((rule+':'+refs[0],))
        elif rule=='order_cases_join':
            if len(entries)!=4 or entries[0].fact.kind!='side_trichotomy' or any(entries[k].fact.kind!='false' for k in (1,2)):raise AnswerError('Нужны трихотомия, два отдельных противоречия и вывод третьей ветви.')
            a,b,c=entries[0].fact.data;goal=expected(length(a,b)+'>'+length(a,c),response)
            if claim!=goal or entries[3].fact!=goal:raise AnswerError('Итог — ровно третья строгая пара исходной трихотомии.')
            tokens=[name+':'+refs[0] for name in ('case_equal','case_less','case_greater')]
            for k,token in enumerate(tokens,1):
                own={t for t in entries[k].assumptions if t.endswith(':'+refs[0])}
                if own!={token}:raise AnswerError('Каждая ветвь должна зависеть только от своего случая этой трихотомии.')
            dependencies=dependencies-frozenset(tokens)
        else:
            branches={}
            for token in dependencies:
                case,group=token.split(':',1);branches.setdefault(group,set()).add(case)
            if any(len(cases)>1 for cases in branches.values()):raise AnswerError('Нельзя смешивать несовместимые ветви порядка.')
            if rule=='construct_side_cut':
                if claim.kind!='side_cut' or len(entries)!=2:raise AnswerError('Нужны треугольник и строгое сравнение его сторон.')
                a,b,c,d=claim.data
                if {entry.fact for entry in entries}!={expected(f'triangle({a},{b},{c})',response),expected(length(a,b)+'>'+length(a,c),response)} or d in introduced or d not in response.get('freshPoints',[]) or not {a,b,c}<=introduced:raise AnswerError('Точка должна быть новой и строго между концами большей стороны.')
                introduced.add(d)
            elif not (linear(entries,claim,weights,response) if rule=='linear_combine' else derived(rule,entries,claim,response) or M.algebra_rule(rule,entries,claim,weights,response) or M.geometry_rule(rule,entries,claim,response)):raise AnswerError(f'Шаг{index}: вывод не следует из указанных посылок.')
        branches={}
        for token in dependencies:
            case,group=token.split(':',1);branches.setdefault(group,set()).add(case)
        if any(len(cases)>1 for cases in branches.values()):raise AnswerError('Нельзя смешивать несовместимые ветви порядка.')
        env['s'+str(index)]=B.Entry(claim,dependencies,linear=M.raw_poly(step['claim'],response))
    refs=value['final']
    if any(not isinstance(ref,str) or ref not in env for ref in refs) or len(set(refs))!=len(refs):raise AnswerError('Неизвестные итоговые ссылки.')
    return {env[ref].fact for ref in refs}==set(goals) and all(not env[ref].assumptions for ref in refs)


def make(i,j,mode):
    a,b,c,d=[name+str(10*i+j) for name in 'ABCD'];side=length(a,b)+'>'+length(a,c);angle=ang(a,c,b)+'>'+ang(a,b,c)
    steps=[]
    def put(rule,refs,claim,weights=None):
        step={'rule':rule,'refs':refs,'claim':claim}
        if weights is not None:step['weights']=weights
        steps.append(step);return 's'+str(len(steps))
    if mode=='direct':
        raw=[f'triangle({a},{b},{c})',side];fresh=[d]
        rules=['construct_side_cut','side_cut_triangle','side_cut_equal','side_cut_exterior','side_cut_ray','side_cut_split','isosceles_angles','positive_angle','linear_combine','copy','rearrange']
        aux=put('construct_side_cut',['g1','g2'],f'side_cut({a},{b},{c},{d})');first=put('side_cut_triangle',[aux],f'triangle({a},{c},{d})');second=put('side_cut_triangle',[aux],f'triangle({b},{c},{d})');eq=put('side_cut_equal',[aux],length(a,d)+'='+length(a,c));iso=put('isosceles_angles',[first,eq],ang(a,c,d)+'='+ang(a,d,c));external=put('side_cut_exterior',[aux],ang(a,d,c)+'>'+ang(c,b,d));ray=put('side_cut_ray',[aux],ang(c,b,d)+'='+ang(a,b,c));split=put('side_cut_split',[aux],ang(a,c,b)+'='+ang(a,c,d)+'+'+ang(d,c,b));positive=put('positive_angle',[second],ang(d,c,b)+'>0');final=put('linear_combine',[external,iso,ray,split,positive],angle,['1']*5)
        prompt='Докажи прямое сравнение: напротив большей стороны лежит больший угол. Своей D отложи AC на большей AB. Используй равнобедренный ACD, независимую строгую внешнюю лемму и положительную оставшуюся часть угла. Готовое правило сравнения сторон/углов отключено.'
    else:
        raw=[f'triangle({a},{b},{c})',angle];fresh=[]
        rules=['side_trichotomy','case_equal','case_less','case_greater','isosceles_angles','side_order_direct','strict_contradiction','order_cases_join','copy','rearrange']
        cases=put('side_trichotomy',['g1'],f'side_trichotomy({a},{b},{c})');equal=put('case_equal',[cases],length(a,b)+'='+length(a,c));eqangles=put('isosceles_angles',['g1',equal],ang(a,c,b)+'='+ang(a,b,c));badEqual=put('strict_contradiction',['g2',eqangles],'false');less=put('case_less',[cases],length(a,c)+'>'+length(a,b));opposite=put('side_order_direct',['g1',less],ang(a,b,c)+'>'+ang(a,c,b));badLess=put('strict_contradiction',['g2',opposite],'false');greater=put('case_greater',[cases],side);final=put('order_cases_join',[cases,badEqual,badLess,greater],side)
        prompt='Докажи ОБРАТНОЕ сравнение: напротив большего угла лежит большая сторона. Разбери все три случая длин. Равенство противоречит равнобедренным углам, противоположное строгое сравнение — уже независимо доказанной ПРЯМОЙ теореме. Не смешивай посылки разных ветвей.'
    radius=i+2;baseline=radius+j+2;theta=math.radians(25+12*j);P={a:[0,0],b:[baseline,0],c:[radius*math.cos(theta),radius*math.sin(theta)]}
    response={'kind':'geometry_proof','mode':'metric','proofDomain':'side_angle_order','method':'direct','symbols':{'points':list(P)+fresh,'lines':[]},'freshPoints':fresh,'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':[steps[int(final[1:])-1]['claim']],'allowedRules':rules,'ruleHelp':{rule:HELP[rule] for rule in rules},'geometryDiagram':{'type':'triangle','points':P,'segments':[{'from':a,'to':b},{'from':b,'to':c},{'from':c,'to':a}],'notes':['Изображение — схема; строгий вывод общий для всех треугольников с данными предпосылками.']}}
    prompt+=' Дано: '+', '.join(raw)+'. Цель: '+response['goals'][0]+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':[final]},ensure_ascii=False),'hints':['Строгую часть угла нельзя отбросить без положительности. Внешняя лемма имеет независимое основание через SAS, а не через сравнение сторон.','Обратное не следует простой перестановкой слов: исключи равенство и противоположный строгий случай в отдельных логических ветвях.'],'solution':['Прямое и обратное утверждения имеют разные предпосылки; формальный валидатор проверяет все зависимости и снятие ветвей.',*['s'+str(k+1)+': '+s['claim']+' ['+s['rule']+'; '+', '.join(s['refs'])+']'+(' коэффициенты: '+'; '.join(s['weights']) if s.get('weights') else '') for k,s in enumerate(steps)]]}


def direct(i,j):return make(i,j,'direct')
def converse(i,j):return make(i,j,'converse')
BODY=material('Самостоятельно докажи прямое и обратное сравнение сторон и углов.',('Пусть AB>AC. Отложим AD=AC на открытом AB. ACD равнобедренный, значит ACD=ADC. В треугольнике BCD угол ADC внешний, поэтому ADC>CBD. Данный D на AB даёт CBD=ABC. Полный ACB больше ACD на положительный DCB, значит ACB>ABC.', 'Внешняя строгая лемма доказана независимо: удвоение медианы вспомогательного треугольника, SAS и положительная оставшаяся часть внешнего угла. При её использовании сравнение сторон не является предпосылкой.', 'Пусть ACB>ABC. Трихотомия длин даёт AB=AC, AC>AB или AB>AC. Первый случай даёт равные углы, второй по прямой теореме — противоположное строгое сравнение. Оба противоречат данному; остаётся третий.', 'При равенстве сторон противолежащие углы равны, и обратно; эти равнобедренные теоремы имеют самостоятельные доказательства в предыдущей теме. Вместе со строгими случаями это полное соответствие всех трёх вариантов порядка.', 'Никакая числовая картинка и простое перечисление вариантов не заменяют доказательство: собственная точка разбиения и каждая отдельная логическая ветвь проверяются.'),(('Как вывести AB>AC⇒∠C>∠B?','Отложи AD=AC на AB; ACD равнобедренный, поэтому ACD=ADC.','Внешний ADC треугольника BCD больше внутреннего CBD=B. В полном C остаётся ещё положительный DCB.','Сложи строгую внешнюю оценку, равенства и положительную оставшуюся часть: C>B.'),('Почему больше угол означает больше сторону?','При C>B рассмотрим AB=AC, AC>AB и AB>AC.','Первый случай даёт C=B, второй по доказанной прямой теореме B>C. Каждый приводит к своему противоречию.','Третий случай остаётся после снятия всех трёх ветвей; использовать ложные посылки двух случаев одновременно запрещено.')),(('Доказываю обратное перестановкой слов.','Нужно исключить остальные варианты порядка.'),('Складываю строгие неравенства с отрицательным коэффициентом.','Тогда направление меняется; данный валидатор разрешает лишь положительные множители строгих неравенств.'),('Пользуюсь неравенством треугольника.','Оно часто само выводится из этого сравнения; здесь используется независимая внешняя лемма.')),(('В AB>AC какой противолежащий угол больше?','ACB>ABC.'),('Почему нельзя смешать equal и less ветви?','Эти предпосылки несовместимы; вывод должен проверяться отдельно в каждой ветви.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Общее сравнение сторон и углов','title':'Больше сторона — больше угол: докажи обе стороны','description':BODY['intro'],'formula':'','lesson':BODY,'order':437,'sat':'','satReady':False,'prerequisites':['g7-authored-parallel-foundations','g7-authored-special-triangle-properties']}]
FAMILIES={TOPIC_ID:(direct,converse)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':'7.1.1.20','topic':TOPIC_ID,'status':'F','evidence':'Самостоятельное общее прямое доказательство большей стороны/угла через собственное откладывание, равнобедренный и независимую внешнюю лемму; обратное через все три строго изолированные ветви трихотомии с двумя противоречиями и снятием случаев. Равенства имеют предыдущие самостоятельные равнобедренные доказательства; прежние смешанные числовые семейства дают применение/классификацию всех пар и перестановок.'}]
