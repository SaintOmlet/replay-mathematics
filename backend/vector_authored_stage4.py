"""Authored affine vector DAGs in a free, all-coordinate point basis.

Source hypotheses and auxiliary definitions remain explicit equality residues;
they are never silently substituted into identity steps. A combine step must be
the exact rational linear combination of its earlier referenced residues.
"""
import ast
import json
import re
from fractions import Fraction as Q

from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-authored-affine-vector-dags';LEGACY_LESSONS={}
MODES=('parallel_section','diagonal_midpoints','medians')
LIMITS={'raw':8192,'aux':6,'steps':24,'expression':240,'refs':8,'coefficientBits':64}
POINT=re.compile(r'[A-Z][A-Za-z0-9]{0,7}\Z')
STEP=re.compile(r'[a-z][a-z0-9_]{0,11}\Z')
RATIONAL=re.compile(r'[+-]?\d{1,12}(?:/[+-]?\d{1,12})?\Z')


def fail(message='Не удалось проверить авторскую векторную цепочку.'):
    raise AnswerError(message)


def rational(raw):
    if not isinstance(raw,str) or len(raw)>32 or not RATIONAL.fullmatch(raw.strip()):fail('Коэффициент — точное целое число или дробь, например −2/3.')
    try:value=Q(raw.strip())
    except (ValueError,ZeroDivisionError):fail('Знаменатель коэффициента должен быть ненулевым.')
    if max(value.numerator.bit_length(),value.denominator.bit_length())>64:fail('Коэффициент слишком велик.')
    return value


def clean(value):
    out={k:v for k,v in value.items() if v}
    if len(out)>16 or any(max(v.numerator.bit_length(),v.denominator.bit_length())>192 for v in out.values()):fail('Векторное выражение слишком велико.')
    return out


def add(a,b):
    out=dict(a)
    for k,v in b.items():out[k]=out.get(k,Q(0))+v
    return clean(out)


def scale(a,k):return clean({name:value*k for name,value in a.items()})
def position(name,origin):return add({name:Q(1)},{origin:Q(-1)})


def expression(raw,names,origin):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>240:fail('Выражение должно быть непустым и не длиннее240 знаков.')
    try:tree=ast.parse(raw,mode='eval')
    except (SyntaxError,ValueError,RecursionError):fail('Используй pos(A),vec(A,B),скобки,+,−,*,/ и рациональные числа.')
    if sum(1 for _ in ast.walk(tree))>160:fail('Слишком много частей выражения.')
    def scalar(value):
        if not isinstance(value,Q):fail('Умножать или делить векторы друг на друга нельзя.')
        if max(value.numerator.bit_length(),value.denominator.bit_length())>192:fail('Числовой множитель слишком велик.')
        return value
    def point(node):
        if not isinstance(node,ast.Name) or node.id not in names:fail('В выражении указана неизвестная точка.')
        return node.id
    def visit(node,depth=0):
        if depth>16:fail('Слишком глубокие скобки.')
        if isinstance(node,ast.Constant) and type(node.value) is int:
            if len(str(abs(node.value)))>12:fail('Слишком длинная числовая константа.')
            return Q(node.value)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
            value=visit(node.operand,depth+1)
            return scale(value,-1) if isinstance(node.op,ast.USub) and isinstance(value,dict) else -value if isinstance(node.op,ast.USub) else value
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
            if node.func.id=='pos' and len(node.args)==1:return position(point(node.args[0]),origin)
            if node.func.id=='vec' and len(node.args)==2:return add(position(point(node.args[1]),origin),scale(position(point(node.args[0]),origin),-1))
            fail('Разрешены только pos(P) и vec(P,Q).')
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left,depth+1),visit(node.right,depth+1)
            if isinstance(node.op,(ast.Add,ast.Sub)):
                if isinstance(a,Q) and isinstance(b,Q):return scalar(a+b if isinstance(node.op,ast.Add) else a-b)
                if isinstance(a,Q) and not a:a={}
                if isinstance(b,Q) and not b:b={}
                if not isinstance(a,dict) or not isinstance(b,dict):fail('К вектору можно прибавить вектор или нулевой вектор0.')
                return add(a,b if isinstance(node.op,ast.Add) else scale(b,-1))
            if isinstance(node.op,ast.Mult):
                if isinstance(a,Q) and isinstance(b,Q):return scalar(a*b)
                if isinstance(a,dict):return scale(a,scalar(b))
                return scale(b,scalar(a))
            if isinstance(node.op,ast.Div):
                denominator=scalar(b)
                if not denominator:fail('Деление на ноль запрещено.')
                return scale(a,1/denominator) if isinstance(a,dict) else scalar(a/denominator)
        fail('Язык ограничен аффинными векторными выражениями; координатные пары, dot и степени не разрешены.')
    value=visit(tree.body)
    if isinstance(value,Q):
        if value:fail('Отдельное ненулевое число не является вектором.')
        return {}
    return value


def names(p,q):return {key:key+str(10*(p-1)+q-1) for key in 'ABCDLMN'}


def descriptor(mode,p,q):
    n=names(p,q);A,B,C,D,L,M,N=[n[k] for k in 'ABCDLMN'];t=Q(p,p+q+1)
    givens=[];targets=[]
    def g(left,right,text):givens.append({'id':'g'+str(len(givens)+1),'left':left,'right':right,'text':text})
    if mode=='parallel_section':
        points=[A,B,C,M,N];guard=[A,B,C]
        g(f'pos({M})',f'({1-t})*pos({A})+({t})*pos({B})',f'{M} делит {A}{B} на доле {t} от {A}')
        g(f'pos({N})',f'({1-t})*pos({A})+({t})*pos({C})',f'{N} делит {A}{C} на той же доле {t}')
        targets=[{'left':f'vec({M},{N})','right':f'({t})*vec({B},{C})'}]
        interpretation=f'Векторы ненулевые по неколлинеарности; {M}{N}∥{B}{C}, отношение положительных длин равно {t}.'
    elif mode=='diagonal_midpoints':
        points=[A,B,C,D,M,N];guard=[A,B,D]
        g(f'pos({C})',f'pos({B})+pos({D})-pos({A})','Дано векторное условие параллелограмма')
        g(f'pos({M})',f'(pos({A})+pos({C}))/2',f'{M} — середина {A}{C}')
        g(f'pos({N})',f'(pos({B})+pos({D}))/2',f'{N} — середина {B}{D}')
        targets=[{'left':f'vec({M},{N})','right':'0'}]
        interpretation='Нулевой вектор между двумя точками означает их совпадение: диагонали имеют одну середину.'
    else:
        points=[A,B,C,L,M,N];guard=[A,B,C]
        for X,U,V in [(M,B,C),(N,A,C),(L,A,B)]:g(f'pos({X})',f'(pos({U})+pos({V}))/2',f'{X} — середина {U}{V}')
        targets=[{'left':f'vec({V},WITNESS)','right':f'2/3*vec({V},{W})'} for V,W in [(A,M),(B,N),(C,L)]]
        interpretation='Собственная точка-свидетель принадлежит всем трём ненулевым медианам и делит каждую в отношении2:1 от вершины.'
    return {'kind':'vector_authored_proof','given':{'mode':mode,'p':p,'q':q},'points':points,'guards':[{'kind':'noncollinear','points':guard}],'givens':givens,'targets':targets,'witness':mode=='medians','interpretation':interpretation,'limits':dict(LIMITS)}


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='vector_authored_proof':fail('Неизвестный формат авторского векторного доказательства.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[k]) is not int or not 1<=g[k]<=10 for k in ('p','q')):fail('Неверные параметры источника.')
    if response!=descriptor(g['mode'],g['p'],g['q']):fail('Посылки, неколлинеарность, имена и цели должны точно совпадать с источником задачи.')
    return g['mode'],g['p'],g['q']


def decode(raw,response):
    source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:fail('Нужен собственный сертификат до8192 знаков.')
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:fail('Повторяющиеся ключи запрещены.')
            out[key]=value
        return out
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать векторный сертификат.')
    if not isinstance(value,dict) or set(value)!={'origin','aux','steps','final','witness'}:fail('Нужны origin,aux,steps,final,witness без лишних полей.')
    if not isinstance(value['origin'],str) or not isinstance(value['witness'],str) or len(value['origin'])>8 or len(value['witness'])>8:fail('Начало и свидетель задаются именами точек.')
    if not isinstance(value['aux'],list) or len(value['aux'])>6 or not isinstance(value['steps'],list) or not 1<=len(value['steps'])<=24:fail('Допустимы до6 вспомогательных точек и1…24 собственных шага.')
    if not isinstance(value['final'],list) or not 1<=len(value['final'])<=8 or any(not isinstance(ref,str) or not STEP.fullmatch(ref) for ref in value['final']) or len(set(value['final']))!=len(value['final']):fail('Финальные ссылки должны быть разными идентификаторами собственных шагов.')
    return value


def proportional(a,b):
    if not b:return not a
    if set(a)!=set(b):return False
    key=next(iter(b));factor=a[key]/b[key]
    return bool(factor) and a==scale(b,factor)


def verify(raw,response):
    value=decode(raw,response);known=set(response['points']);all_names=set(known)
    for item in value['aux']:
        if not isinstance(item,dict) or set(item)!={'name','weights'} or not isinstance(item['name'],str) or not POINT.fullmatch(item['name']) or item['name'] in all_names or not isinstance(item['weights'],str) or not item['weights'].strip() or len(item['weights'])>240:fail('Вспомогательная точка требует нового имени и списка аффинных весов.')
        all_names.add(item['name'])
    origin=value['origin']
    if origin not in all_names:fail('Самостоятельно выбери начало среди исходных или построенных точек.')
    witness=value['witness']
    if response['witness'] and witness not in all_names or not response['witness'] and witness:fail('Для медиан укажи собственную точку-свидетель; в остальных задачах поле witness пустое.')
    def residual(left,right):return add(expression(left,all_names,origin),scale(expression(right,all_names,origin),-1))
    facts={g['id']:residual(g['left'],g['right']) for g in response['givens']}
    for index,item in enumerate(value['aux'],1):
        coefficients={}
        for part in item['weights'].split(','):
            pair=part.strip().split(':')
            if len(pair)!=2 or pair[0].strip() not in known or pair[0].strip() in coefficients:fail('Вес задаётся как A:1/2; имена известны, не повторяются и не ссылаются вперёд.')
            coefficients[pair[0].strip()]=rational(pair[1].strip())
        if not 1<=len(coefficients)<=8 or sum(coefficients.values(),Q(0))!=1:fail('Для аффинной ТОЧКИ сумма её собственных весов обязана быть1.')
        definition=position(item['name'],origin)
        for point,weight in coefficients.items():definition=add(definition,scale(position(point,origin),-weight))
        facts['a'+str(index)]=definition;known.add(item['name'])
    step_ids=[]
    for step in value['steps']:
        if not isinstance(step,dict) or set(step)!={'id','rule','left','right','refs','weights'}:fail('Шаг содержит id,rule,left,right,refs,weights без лишних полей.')
        key=step['id']
        if not isinstance(key,str) or not STEP.fullmatch(key) or key in facts or re.fullmatch(r'[ga]\d+',key):fail('У шага нужно новое короткое имя; g1… и a1… зарезервированы.')
        refs,weights=step['refs'],step['weights']
        if not isinstance(refs,list) or not isinstance(weights,list) or len(refs)>8 or len(refs)!=len(weights) or any(not isinstance(ref,str) or ref not in facts for ref in refs) or len(set(refs))!=len(refs):fail('Ссылайся на разные ранее доступные факты и введи ровно столько же коэффициентов.')
        claim=residual(step['left'],step['right'])
        if step['rule']=='identity':
            if refs or weights or claim:fail('Тождество не имеет посылок и должно быть нулём при ВСЕХ независимых координатах.')
        elif step['rule']=='combine':
            if not refs:fail('Линейной комбинации нужны собственные ссылки и множители.')
            combined={}
            for ref,weight in zip(refs,weights):combined=add(combined,scale(facts[ref],rational(weight)))
            if claim!=combined:fail('Заявленное равенство не равно указанной точной линейной комбинации посылок.')
        else:fail('Разрешены identity и combine; новая произвольная посылка не является правилом.')
        facts[key]=claim;step_ids.append(key)
    if any(ref not in step_ids for ref in value['final']):fail('Финал должен ссылаться на собственные доказанные шаги.')
    for target in response['targets']:
        goal=residual(target['left'].replace('WITNESS',witness),target['right'].replace('WITNESS',witness))
        if not any(proportional(facts[ref],goal) for ref in value['final']):return False
    return True


def matches(raw,response,target=None):return False if raw is None else verify(raw,response)


def describe(raw,response):
    try:
        value=decode(raw,response)
        return 'Начало '+value['origin']+'; '+str(len(value['aux']))+' своих точек; '+'; '.join(step.get('id','?')+': '+step.get('left','?')+' = '+step.get('right','?') for step in value['steps'] if isinstance(step,dict))
    except (AnswerError,ValueError,TypeError):return '—'


def sample(mode,p,q):
    n=names(p,q);A,B,C,D,L,M,N=[n[k] for k in 'ABCDLMN'];t=Q(p,p+q+1)
    result={'origin':A,'aux':[],'steps':[],'final':[],'witness':''}
    def put(key,left,right,refs,weights,rule='combine'):
        result['steps'].append(dict(id=key,rule=rule,left=left,right=right,refs=refs,weights=weights))
    if mode=='parallel_section':
        put('radial_m',f'vec({A},{M})',f'({t})*vec({A},{B})',['g1'],['1'])
        put('radial_n',f'vec({A},{N})',f'({t})*vec({A},{C})',['g2'],['1'])
        put('section',f'vec({M},{N})',f'({t})*vec({B},{C})',['radial_n','radial_m'],['1','-1']);result['final']=['section']
    elif mode=='diagonal_midpoints':
        put('same_middle',f'vec({M},{N})','0',['g1','g2','g3'],['-1/2','-1','1']);result['final']=['same_middle']
    else:
        result['aux']=[{'name':'P','weights':f'{A}:1/3,{B}:1/3,{C}:1/3'}];result['witness']='P'
        for index,(V,W) in enumerate([(A,M),(B,N),(C,L)],1):put('median'+str(index),f'vec({V},P)',f'2/3*vec({V},{W})',['a1','g'+str(index)],['1','-2/3'])
        result['final']=['median1','median2','median3']
    return result


def make(i,j,mode):
    p,q=i+1,j+1;r=descriptor(mode,p,q)
    prompt=('Самостоятельно реши задачу векторным методом. Исходные точки: '+', '.join(r['points'])+'. '+str(r['guards'][0]['points'])+' — неколлинеарная тройка. Дано: '+'; '.join(g['id']+': '+g['text']+'; '+g['left']+'='+g['right'] for g in r['givens'])+'. Цели: '+'; '.join(t['left']+'='+t['right'] for t in r['targets'])+'. '
        'Выбери ЛЮБОЕ исходное или своё начало. Можно добавить до6 самостоятельно названных аффинных точек; веса задавай A:1/2,B:1/2 с фактическими именами, сумма весов1. Определения обозначатся a1,a2… и доступны как отдельные посылки. '
        'Строй собственный DAG до24 равенств: vec(A,B) — вектор из A в B; pos(A) — радиус-вектор относительно твоего начала. Разрешены +,−,умножение/деление на точные рациональные константы, нулевой вектор0. '
        'identity требует настоящего тождества независимых координат и пустых ссылок. combine требует свои ссылки на g1…/a1…/ранние шаги и рациональные множители; левый остаток должен ТОЧНО совпасть с их линейной комбинацией. Посылки не подставляются автоматически. '
        'Назови свои шаги и укажи финальные ссылки. Для медиан выбери имя собственной точки-свидетеля вместо WITNESS. Нельзя вводить новую гипотезу, ссылаться вперёд, доказывать общность числовым примером или терять неколлинеарность. '+r['interpretation'])
    answer=sample(mode,p,q)
    return {'ru':prompt,'en':prompt,'response':r,'answer':json.dumps(answer,separators=(',',':')),'hints':['Начало не обязано быть первой вершиной: разность pos(B)−pos(A) всегда vec(A,B).','Собственная точка с суммой аффинных весов1 не зависит от выбора начала. Её определение — новый факт a1, а не скрытая подстановка.','Можно вывести радиальные равенства и вычесть их; можно построить промежуточную точку и сложить векторы по другому пути. Проверяются ссылки и коэффициенты, а не совпадение с готовой последовательностью.'],
        'solution':['Каждая исходная точка сохраняет независимые формальные координаты. Геометрические посылки — отдельные остатки равенств g1…; в identity они не исчезают.', 'Пример допустимого пути, не единственный: '+json.dumps(answer,ensure_ascii=False)+'.',r['interpretation']]}


def parallel_section(i,j):return make(i,j,'parallel_section')
def diagonal_midpoints(i,j):return make(i,j,'diagonal_midpoints')
def medians(i,j):return make(i,j,'medians')


BODY=material('Выбирай начало, строй собственные аффинные точки и авторский DAG векторных равенств вместо фиксированного маршрута.',
    ('pos(P) — радиус-вектор точки относительно твоего начала. vec(A,B)=pos(B)−pos(A). Началом может быть любая известная или самостоятельно построенная точка; все координаты остаются произвольными.',
     'Аффинная точка P=ΣwᵢAᵢ определена независимо от начала только при Σwᵢ=1. Вес может быть отрицательным или нулевым; допускается внешний вспомогательный пункт. Новое имя и веса вводятся самостоятельно; можно использовать ранее построенные точки.',
     'Каждое данное геометрическое равенство — отдельный факт g1…: например midpoint означает pos(M)−(pos(A)+pos(B))/2=0. Определение своей точки — факт a1… . Они не превращают все выражения в автоматически истинные.',
     'identity проверяет нулевой остаток в свободном базисе независимых точек. combine проверяет точную рациональную линейную комбинацию остатков доступных фактов. Так принимаются любые корректные промежуточные векторные выражения и маршруты внутри ограниченного аффинного языка.',
     'DAG конечен: каждый шаг имеет своё имя и ссылается только на ранее доступные факты. Новая гипотеза, цикл и ссылка вперёд запрещены. Финальные доказанные равенства должны покрыть все цели; обратное или умноженное на ненулевую рациональную константу равенство эквивалентно.',
     'Неколлинеарность исходного треугольника исключает нулевую базовую сторону и нулевые медианы. Положительная внутренняя доля t даёт ненулевую параллельную секущую. Для совпадения середин, напротив, нулевой вектор и есть нужный вывод.',
     'Этот язык добавляет свободный выбор аффинных построений и цепочек к прежним метрическим векторным сертификатам. Нелинейные построения, dot и произвольный естественный язык в этой новой серии не распознаются.'),
    (('Два разных пути к общей параллельной секущей: AM=tAB,AN=tAC.','Путь1: из g1 получим vec(A,M)=tvec(A,B), из g2 — vec(A,N)=tvec(A,C). Вычтем первое из второго: vec(M,N)=tvec(B,C). Это три собственных шага с коэффициентами1,−1.',
      'Путь2: построй собственную P=(B+C)/2 и возьми P началом. Из a1−g1 получим vec(M,P)=(1/2−t)vec(A,B)+vec(A,C)/2. Из g2−a1 получим vec(P,N)=−vec(A,B)/2+(t−1/2)vec(A,C).',
      'Сложим два последних равенства: промежуточная P сокращается по Шалю, получается та же цель. Отличаются построение, начало, промежуточные векторы и зависимости; оба доказательства общие, а не численные.'),
     ('Самостоятельно построй общую точку трёх медиан.','Пусть M,N,L — середины BC,AC,AB. Введи собственное имя Q и веса A:1/3,B:1/3,C:1/3; сумма1, определение даёт a1.',
      'Из a1−(2/3)g1 получим vec(A,Q)=2vec(A,M)/3. Аналогично a1−(2/3)g2 и a1−(2/3)g3 дают равенства для B,N и C,L. Можно взять Q либо любую исходную точку началом.',
      'Три финальные ссылки относятся к одной и той же собственной Q. Неколлинеарность обеспечивает ненулевые медианы, так что доля2/3 означает отношение2:1 и принадлежность всем трём медианам.')),
    (('Пишу midpoint-равенство как identity.','Это посылка g1, а не тождество независимых координат. Сошлись на неё с нужным множителем.'),('Сумма весов вспомогательной точки равна2.','Это не аффинная точка, независимая от начала; требуется сумма1.'),('Ссылаюсь на будущий шаг или сам на себя.','DAG допускает только уже доступные равенства.'),('Нулевой пример доказывает параллельность.','Источник содержит строгую неколлинеарность и положительную долю; числовые подстановки не проверяются как доказательство.')),
    (('Можно сменить начало на свою точку?','Да, если она задана допустимыми аффинными весами.'),('Принят ли другой правильный маршрут?','Да: проверяются точные остатки и ссылки, а не совпадение с примером.'),('Почему нельзя добавить любую новую посылку?','Она могла бы прямо утверждать цель; доступны только исходные факты и проверенные определения/выводы.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Свободные аффинные векторные цепочки','title':'Своё начало, построение и векторный DAG','description':BODY['intro'],'formula':'','lesson':BODY,'order':526,'sat':'','satReady':False,'prerequisites':['g9-symbolic-vector-certificates']}]
FAMILIES={TOPIC_ID:(parallel_section,diagonal_midpoints,medians)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*3}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.4.7','topic':TOPIC_ID,'status':'F','evidence':'Собственные конечные DAG векторных равенств принимают разные маршруты, любой исходный/аффинный центр отсчёта, самостоятельно названные вспомогательные точки с рациональными весами суммы1 и произвольные линейные векторные выражения. Каждое identity проверяется во всех независимых координатах, combine — точной рациональной комбинацией ранее доступных исходных/авторских фактов; посылки не подставляются скрыто. Общие секущие, совпадение середин диагоналей и три медианы с собственной точкой-свидетелем дополняют прежние метрические задачи. Явно проверяются неколлинеарность источника, все цели, отсутствие ложных посылок/циклов и разные доказательства с разными началами; новый язык ограничен аффинными построениями, не заявляет нелинейный естественный язык.'}]
