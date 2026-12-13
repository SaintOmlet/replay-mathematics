"""Authored perpendiculars/projections and universal uniqueness certificates."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError
from .locus_certificates import polynomial
from .expressions import multiply, add

CONSTRUCTION='g7-authored-perpendicular-projections';PROOF='g7-universal-perpendicular-certificates';LEGACY_LESSONS={}
RELATIONS={'lt':'Меньше','eq':'Равны','gt':'Больше'}
def coords(name,label):return [{'key':axis+name,'kind':'number','label':label+': '+axis} for axis in ('x','y')]
def choice(key,label,values):return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':text} for value,text in values.items()]}
def subtract(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def point(values,name):return values['x'+name],values['y'+name]
def compare(a,b):return 'lt' if a<b else 'gt' if a>b else 'eq'
def projection(p,a,b):
    u=subtract(b,a);t=dot(subtract(p,a),u)/dot(u,u);return tuple(x+t*y for x,y in zip(a,u))
def squared(a,b):return dot(subtract(a,b),subtract(a,b))
def construction_fields(mode):
    fields=[{'key':key,'kind':'number','label':'Твоя прямая ax+by+c=0: '+key} for key in ('a','b','c')]+coords('H','Основание перпендикуляра на AB')
    if mode=='compare':
        fields += [{'key':key,'kind':'number','label':'Точный квадрат длины '+key[:-1]} for key in ('PH2','PC2','PD2','HC2','HD2')]
        fields += [choice('obliques','Сравни длины PC и PD',RELATIONS),choice('projections','Сравни длины HC и HD',RELATIONS)]
    else:
        fields += coords('Q','Своя вторая точка перпендикуляра, отличная от P')+[choice('position','Точка P относительно AB',{'on':'На прямой','off':'Вне прямой'})]
        if mode=='common':fields += [choice('givenPerpendicular','Прямая CD тоже перпендикулярна AB?',{'yes':'Да','no':'Нет'}),choice('relation','Твоя прямая и CD',{'parallel':'Различные параллельные','coincident':'Совпадают','intersect':'Пересекаются в одной точке'})]
    return fields
def certificate_fields(mode):
    if mode=='existence':names=[('denominator','Положительный общий знаменатель D'),('parameterNumerator','Числитель параметра проекции N'),('xNumerator','Числитель координаты xH при знаменателе D'),('yNumerator','Числитель координаты yH при знаменателе D'),('incidenceResidual','Числитель условия принадлежности b·xH−a·yH'),('perpendicularResidual','Числитель (P−H)·u после приведения к знаменателю D')]
    else:names=[('dotFirst','u·v через координаты'),('dotSecond','u·w через координаты'),('determinant','det(v,w) через координаты'),('positiveFactor','Положительный квадрат длины u'),('firstWitness','Твой множитель при u·v'),('secondWitness','Твой множитель при u·w'),('combination','Сумма двух произведений множителей на соответствующие скалярные произведения'),('difference','Разность (u·u)det(v,w) и написанной суммы')] if mode=='uniqueness' else [('PH2','Квадрат перпендикуляра PH'),('PC2','Квадрат PC'),('PD2','Квадрат PD'),('HC2','Квадрат проекции HC'),('HD2','Квадрат проекции HD'),('difference','Разность PC²−PD²'),('projectionDifference','Разность HC²−HD²'),('minimumDifference','Разность PC²−PH²')]
    variables=['a','b','c','d','e','f'] if mode=='uniqueness' else ['a','b','c','d'] if mode=='existence' else ['h','t','s']
    result=[{'key':key,'kind':'expression','label':label,'variables':variables,'polynomialOnly':True} for key,label in names]
    if mode=='existence':
        result += [choice('nonzero','Почему D ненулевой?',{'nonzero_u':'u≠0, сумма квадратов a²+b² положительна','always':'Любое выражение ненулевое','samples':'Получилось на примерах'}),choice('representation','Как восстановить координаты H?',{'divide_by_D':'Оба написанных числителя разделить на доказанно положительный D','numerators_only':'Взять числители как готовые координаты','choose_point':'Выбрать любые координаты без знаменателя'}),choice('conclusion','Что дают два тождества?',{'exists':'H существует на прямой, (P−H)·u=0; перпендикуляр через P существует','some':'Доказано только несколько примеров','none':'Ничего о построении не следует'})]
    elif mode=='uniqueness':
        result += [choice('nonzero','Почему положительный множитель не ноль?',{'nonzero_u':'u ненулевой: сумма квадратов положительна','always':'Любой многочлен ненулевой','samples':'По нескольким подстановкам'}),choice('commonPoint','Если обе прямые имеют общую точку?',{'coincident':'Параллельные направления и общая точка дают одну прямую','different':'Получаются две разные прямые','unknown':'Нельзя заключить'}),choice('distinctLines','Если обе прямые различны?',{'parallel':'Они параллельны','perpendicular':'Они перпендикулярны','unknown':'Нельзя заключить'})]
    else:
        result += [choice('order','Почему сравнение проекций даёт сравнение отрезков?',{'nonnegative_lengths':'Все длины неотрицательны: порядок квадратов сохраняет порядок длин','signed_coordinates':'Надо сравнить t и s, не их модули','samples':'По нескольким примерам'}),choice('minimum','Когда PC=PH?',{'zero_projection':'HC=0, то есть t=0','always':'Всегда','equal_height':'При любом общем PH'}),choice('least','Почему PH≤PC?',{'square_nonnegative':'PC²−PH² — квадрат проекции, он неотрицателен','drawing':'По длине на рисунке','some_points':'Только для нескольких точек'})]
    return result+[choice('scope','Область доказательства',{'all':'Все формальные координаты при строгих предпосылках','samples':'Только числовые примеры'})]
def source(response):
    if not isinstance(response,dict):raise AnswerError('Неизвестный формат перпендикуляра.')
    kind=response.get('kind');mode=response.get('mode')
    if kind=='perpendicular_construction':
        if mode not in ('outside','on','compare','common') or response.get('fields')!=construction_fields(mode):raise AnswerError('Неизвестное построение перпендикуляра.')
        raw=response.get('source');names=set('ABP')| (set('CD') if mode in ('compare','common') else set())
        if not isinstance(raw,dict) or set(raw)!=names:raise AnswerError('Нужны все исходные точки задания.')
        points={}
        for name,row in raw.items():
            if not isinstance(row,list) or len(row)!=2 or any(not isinstance(value,str) or not value.strip() or len(value)>80 for value in row):raise AnswerError('Точка задаётся двумя точными рациональными координатами.')
            values=tuple(E.parse(value).as_fraction() for value in row)
            if any(abs(value)>1000 for value in values):raise AnswerError('Исходная точка вне учебного диапазона.')
            points[name]=values
        if points['A']==points['B']:raise AnswerError('A и B должны быть различны.')
        u=subtract(points['B'],points['A']);on_line=cross(subtract(points['P'],points['A']),u)==0
        if mode=='outside' and on_line or mode=='on' and not on_line:raise AnswerError('Положение P должно соответствовать исходному условию.')
        if mode=='compare':
            if on_line or any(cross(subtract(points[name],points['A']),u)!=0 for name in ('C','D')):raise AnswerError('Для сравнения P вне AB, а обе точки C,D лежат на AB.')
        if mode=='common' and points['C']==points['D']:raise AnswerError('C и D должны задавать ненулевое направление прямой.')
        return kind,mode,points
    if kind=='perpendicular_certificate':
        g=response.get('given')
        if mode not in ('existence','uniqueness','obliques') or not isinstance(g,dict) or set(g)!={'p','q'} or any(type(g[key]) is not int or not 1<=g[key]<=10 for key in ('p','q')) or response.get('fields')!=certificate_fields(mode):raise AnswerError('Неизвестный общий сертификат перпендикуляра.')
        return kind,mode,g
    raise AnswerError('Неизвестный формат перпендикуляра.')
def parse(raw,response):
    kind,mode,g=source(response);limit=4096 if kind=='perpendicular_certificate' else 1024
    if not isinstance(raw,str) or not raw.strip() or len(raw)>limit:raise AnswerError('Заполни все поля; превышен предел длины ответа.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать параметры/сертификат.') from None
    fields=response['fields']
    if not isinstance(values,dict) or set(values)!={field['key'] for field in fields}:raise AnswerError('Нужны все поля без пропусков и лишних данных.')
    result={}
    for field in fields:
        key=field['key'];value=values[key]
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Каждое поле — строка до160 знаков.')
        if field['kind']=='choice':
            if value not in {option['value'] for option in field['options']}:raise AnswerError('Выбери предложенный вариант.')
            result[key]=value
        elif field['kind']=='expression':result[key]=polynomial(value,field['variables'])
        else:
            number=E.parse(value).as_fraction()
            if abs(number)>10000:raise AnswerError('Параметры построения должны быть по модулю до10000.')
            result[key]=number
    return values,result
def expected_certificate(mode,p,q):
    if mode=='existence':return {'denominator':'a^2+b^2','parameterNumerator':f'{p}*a*c+{q}*b*d','xNumerator':f'a*({p}*a*c+{q}*b*d)','yNumerator':f'b*({p}*a*c+{q}*b*d)','incidenceResidual':'0','perpendicularResidual':'0','nonzero':'nonzero_u','representation':'divide_by_D','conclusion':'exists','scope':'all'}
    if mode=='uniqueness':return {'dotFirst':f'{p}*(a*c+b*d)','dotSecond':f'{q}*(a*e+b*f)','determinant':f'{p*q}*(c*f-d*e)','positiveFactor':'a^2+b^2','firstWitness':f'{q}*(a*f-b*e)','secondWitness':f'{p}*(b*c-a*d)','combination':f'{p*q}*(a^2+b^2)*(c*f-d*e)','difference':'0','nonzero':'nonzero_u','commonPoint':'coincident','distinctLines':'parallel','scope':'all'}
    return {'PH2':f'{p*p}*h^2','PC2':f'{p*p}*h^2+{p*p}*t^2','PD2':f'{p*p}*h^2+{q*q}*s^2','HC2':f'{p*p}*t^2','HD2':f'{q*q}*s^2','difference':f'{p*p}*t^2-{q*q}*s^2','projectionDifference':f'{p*p}*t^2-{q*q}*s^2','minimumDifference':f'{p*p}*t^2','order':'nonnegative_lengths','minimum':'zero_projection','least':'square_nonnegative','scope':'all'}
def matches(raw,response,target=None):
    if raw is None:return False
    kind,mode,g=source(response);_,values=parse(raw,response)
    if kind=='perpendicular_certificate':
        expected=expected_certificate(mode,g['p'],g['q']);variables=['a','b','c','d','e','f'] if mode=='uniqueness' else ['a','b','c','d'] if mode=='existence' else ['h','t','s']
        for field in response['fields']:
            key=field['key']
            if mode=='uniqueness' and key in ('firstWitness','secondWitness'):continue
            if values[key]!=(expected[key] if field['kind']=='choice' else polynomial(expected[key],variables)):return False
        if mode=='uniqueness':
            combination=add(multiply(values['firstWitness'],values['dotFirst']),multiply(values['secondWitness'],values['dotSecond']))
            return combination==values['combination']==multiply(values['positiveFactor'],values['determinant'])
        return True
    a,b,p=(g[name] for name in ('A','B','P'));u=subtract(b,a);h=point(values,'H');normal=(values['a'],values['b'])
    if normal==(0,0) or cross(normal,u)!=0 or dot(normal,p)+values['c']!=0 or cross(subtract(h,a),u)!=0 or dot(subtract(p,h),u)!=0:return False
    if mode=='compare':
        c,d=g['C'],g['D'];squares={key:squared(first,second) for key,first,second in [('PH2',p,h),('PC2',p,c),('PD2',p,d),('HC2',h,c),('HD2',h,d)]}
        return all(values[key]==value for key,value in squares.items()) and values['obliques']==compare(squares['PC2'],squares['PD2']) and values['projections']==compare(squares['HC2'],squares['HD2'])
    q=point(values,'Q')
    if q==p or dot(normal,q)+values['c']!=0 or values['position']!=('on' if cross(subtract(p,a),u)==0 else 'off'):return False
    if mode=='common':
        c,d=g['C'],g['D'];v=subtract(d,c)
        if v==(0,0):raise AnswerError('C и D должны быть различны.')
        perpendicular=dot(u,v)==0;relation='coincident' if perpendicular and dot(normal,c)+values['c']==0 else 'parallel' if perpendicular else 'intersect'
        return values['givenPerpendicular']==('yes' if perpendicular else 'no') and values['relation']==relation
    return True
def describe(raw,response):
    if raw is None:return '—'
    try:
        values,_=parse(raw,response)
        return '; '.join(field['label']+': '+(next(option['label'] for option in field['options'] if option['value']==values[field['key']]) if field['kind']=='choice' else values[field['key']]) for field in response['fields'])
    except (AnswerError,TypeError,ValueError):return '—'
def make_construction(i,j,mode):
    variant=10*i+j;a=(Q(i-5),Q(j-4));u=((1,0),(0,1),(2,1),(-1,2),(-2,-1),(1,-2))[variant%6];u=tuple(Q(value)*(i%3+1) for value in u);n=(-u[1],u[0]);t=Q(j-4,3);h=tuple(x+t*y for x,y in zip(a,u));height=0 if mode=='on' else Q((-1 if j%2 else 1)*(i+1),j%3+1);p=tuple(x+height*y for x,y in zip(h,n));b=tuple(x+y for x,y in zip(a,u));source_points={'A':a,'B':b,'P':p};answer={'a':str(u[0]),'b':str(u[1]),'c':str(-dot(u,p)),'xH':str(h[0]),'yH':str(h[1])}
    if mode=='compare':
        c=tuple(x+Q(i-4,2)*y for x,y in zip(h,u));d=tuple(x+Q(j-4,2)*y for x,y in zip(h,u));source_points.update(C=c,D=d)
        squares={key:squared(first,second) for key,first,second in [('PH2',p,h),('PC2',p,c),('PD2',p,d),('HC2',h,c),('HD2',h,d)]};answer.update({key:str(value) for key,value in squares.items()},obliques=compare(squares['PC2'],squares['PD2']),projections=compare(squares['HC2'],squares['HD2']))
        request='Построй перпендикуляр из P к прямой AB и основание H. Вычисли ТОЧНО все пять квадратов PH²,PC²,PD²,HC²,HD² и сравни длины PC/PD и их проекции HC/HD. Отрезок PC или PD может оказаться самим перпендикуляром, если проекция нулевая. C,D лежат на AB; разные стороны от H не меняют сравнение по длинам.'
    else:
        q=tuple(x+Q(j+2,2)*y for x,y in zip(p,n));answer.update(xQ=str(q[0]),yQ=str(q[1]),position='on' if height==0 else 'off')
        request='Самостоятельно построй ВСЮ прямую через P, перпендикулярную AB, её точку пересечения H с AB и любую свою вторую точку Q, отличную от P. P может находиться на самой AB: тогда H=P, но Q всё равно нужна другая. Допускается любой ненулевой масштаб коэффициентов ax+by+c=0 и любая подходящая Q.'
        if mode=='common':
            c=tuple(x+(i%3)*y for x,y in zip(p,u));direction=u if j%3==0 else n;d=tuple(x+y for x,y in zip(c,direction));source_points.update(C=c,D=d);perpendicular=dot(u,direction)==0
            answer.update(givenPerpendicular='yes' if perpendicular else 'no',relation='coincident' if perpendicular and dot(u,c)-dot(u,p)==0 else 'parallel' if perpendicular else 'intersect')
            request+=' Проверь, перпендикулярна ли CD прямой AB, затем определи отношение своей прямой и CD. Различай совпадение и две различные параллельные прямые; одного перпендикуляра для общего вывода недостаточно.'
    response={'kind':'perpendicular_construction','mode':mode,'source':{key:list(map(str,value)) for key,value in source_points.items()},'fields':construction_fields(mode),'lines':[['A','B']]+([['C','D']] if mode=='common' else []),'ownPaths':[{'from':'P','to':'H','kind':'segment'}]+([{'from':'H','to':name,'kind':'segment'} for name in 'CD'] if mode=='compare' else []),'paths':[{'from':'P','to':name,'kind':'segment'} for name in 'CD'] if mode=='compare' else []}
    prompt=request+' Исходные точки: '+', '.join(name+'('+ ';'.join(map(str,value))+')' for name,value in source_points.items())+'. Все параметры — точные числа и дроби; рисунок отражает только твой ввод.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Если u=B−A, нормаль искомого перпендикуляра параллельна u, а направление перпендикулярно u.','Основание H лежит на AB и (P−H)·u=0; эти два условия работают и при P на AB.'],'solution':['Вычисляем ненулевой u=B−A. Коэффициенты собственной прямой должны иметь нормаль, параллельную u, и проходить через P.','Основание H=A+t·u, t=((P−A)·u)/(u·u). Знаменатель положителен, поэтому основание существует и единственно.','Наклонные и их проекции связаны PC²=PH²+HC², PD²=PH²+HD². Разность квадратов наклонных равна разности квадратов проекций; проекции сравниваются по длинам, не знаковым координатам.','Один допустимый набор: '+json.dumps(answer,ensure_ascii=False)+'. Иные вторые точки Q и ненулевые масштабы коэффициентов также принимаются.']}
def make_certificate(i,j,mode):
    p,q=i+1,j+1;answer=expected_certificate(mode,p,q)
    if mode=='existence':prompt=f'Произвольную прямую переносим так, чтобы она проходила через начало координат с направлением u=(a,b),a²+b²>0. Произвольная точка P=({p}c;{q}d); a,b,c,d формальны. Докажи СУЩЕСТВОВАНИЕ основания H и перпендикуляра через P, включая случай P на прямой. Построй H через общий положительный знаменатель D=a²+b²: сам запиши D, числитель параметра N и оба числителя координат H. Затем запиши числитель b·xH−a·yH и числитель (P−H)·u при знаменателе D; оба должны быть общими тождествами0. В ответах вводи многочленные числители отдельно, не дроби с переменными в знаменателе. Если H=P, прямую через P задаёт ненулевое перпендикулярное направление (−b,a).'
    elif mode=='uniqueness':prompt=f'u=(a,b), v=({p}c,{p}d), w=({q}e,{q}f) — произвольные ненулевые векторы плоскости; a²+b²>0,c²+d²>0,e²+f²>0. Дано u·v=u·w=0. Докажи общее утверждение: направления v,w параллельны; через одну точку две такие прямые совпадают, а различные такие прямые параллельны. Сам запиши dot1,dot2,det(v,w), положительный квадрат u·u и два своих полиномиальных множителя, чтобы (u·u)det(v,w) тождественно равнялось их линейной комбинации dot1,dot2. Напиши саму комбинацию и остаток0. Это доказывает единственность перпендикуляра и свойство двух прямых, перпендикулярных третьей.'
    else:prompt=f'Произвольная прямая размещена осью Ox, H=(0,0), P=(0,{p}h), C=({p}t,0),D=({q}s,0), h≠0. h,t,s — произвольные действительные, t,s могут быть0 и отрицательными. Докажи общими полиномиальными разностями сравнение PC/PD через HC/HD и минимальность PH. Сам запиши все пять квадратов, обе равные разности, разность PC²−PH², причины сохранения порядка неотрицательных длин и точное условие PC=PH.'
    prompt+=' Числовые пробы не являются доказательством. Вводи многочлены полностью через заданные формальные координаты, без равенств, деления на переменные и их неположительных степеней. Проверяется ограниченный общий сертификат, не произвольный свободный текст.'
    response={'kind':'perpendicular_certificate','mode':mode,'given':{'p':p,'q':q},'fields':certificate_fields(mode)}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Нужно тождество во всех формальных координатах, а не вывод из нескольких числовых картинок.','Для единственности нельзя сократить a или b по отдельности: один может быть0. Сокращай доказанно положительное a²+b².'],'solution':['Записываем исходные величины полностью через произвольные координаты. Строгие предпосылки сохраняем: ненулевые векторы либо h≠0.','Для единственности тождество связывает det(v,w) с двумя нулевыми скалярными произведениями, а множитель a²+b² положителен. Значит det(v,w)=0, ненулевые направления параллельны; общая точка делает прямые совпадающими.','Для наклонных общий квадрат высоты сокращается в разности. Неотрицательные длины имеют тот же порядок, что их квадраты; PC²−PH² — квадрат проекции, равный0 ровно при t=0.','Полный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. В сертификате единственности допустимы иные полиномиальные множители, если их авторская комбинация действительно даёт общее тождество.']}
def outside(i,j):return make_construction(i,j,'outside')
def on(i,j):return make_construction(i,j,'on')
def compare_projections(i,j):return make_construction(i,j,'compare')
def common_perpendicular(i,j):return make_construction(i,j,'common')
def uniqueness(i,j):return make_certificate(i,j,'uniqueness')
def existence(i,j):return make_certificate(i,j,'existence')
def oblique_identity(i,j):return make_certificate(i,j,'obliques')
THEORY=('Перпендикулярные прямые пересекаются под прямым углом. Через любую точку плоскости проходит единственный перпендикуляр к заданной прямой; точка может принадлежать самой прямой. Для проекции H нужно одновременно H∈AB и PH⊥AB.',
 'В координатах u=B−A≠0, H=A+((P−A)·u)/(u·u)·u. Положительность u·u обеспечивает существование. Искомая прямая имеет нормаль, параллельную u, и проходит через P; она задаётся любым ненулевым масштабом коэффициентов.',
 'Отрезок PC к точке C на прямой называют наклонной, если C≠H. Его проекция — HC. По Пифагору PC²=PH²+HC²: перпендикуляр не длиннее любого такого отрезка, равенство только при C=H. Нулевая проекция не является положительной длиной наклонной.',
 'Если из одной точки проведены PC,PD к одной прямой, PC²−PD²=HC²−HD². Большей проекции по длине соответствует больший отрезок; равные модули проекций по разные стороны H дают равные наклонные. Знаковые координаты C,D сравнивать вместо длин нельзя.',
 'Общее доказательство единственности не должно делить только на одну координату направления: она может быть0. Для u=(a,b),v=(c,d),w=(e,f) тождество (a²+b²)(cf−de)=(af−be)(ac+bd)+(bc−ad)(ae+bf). При u·v=u·w=0 и u≠0 получаем det(v,w)=0. Ненулевые v,w задают параллельные направления; через общую точку это одна прямая.',
 'По той же причине две различные прямые плоскости, перпендикулярные одной прямой, параллельны. Совпадение не называют различными параллельными прямыми. В пространстве аналогичный вывод без общей плоскости неверен; урок относится к плоскости.',
 'Построения сдаются собственными точными координатами и уравнением всей прямой. Общие доказательства сдаются отдельно полиномиальными сертификатами во всех формальных координатах, не примерами из генераторной сетки. Циркульно-линейная последовательность и произвольный свободный текст не распознаются.')
EXAMPLES=(('A(0;0),B(4;0),P(2;3).','u=(4,0), поэтому перпендикуляр x−2=0, H(2,0).','Любая Q=(2,y),y≠3, задаёт другую точку этой прямой; напримерQ(2,5).','C(0,0),D(4,0) дают равные проекции по2 и равные наклонные√13.'),('Вертикальная AB: A(1,0),B(1,4),P(1,2).','P на самой прямой; перпендикуляр y−2=0, H=P.','НапримерQ(3,2) — вторая точка перпендикуляра.','Требование Q≠P необходимо, хотя H=P допустимо.'),('Почему единственность не зависит от наклона?','Возьми произвольные u,v,w с u·v=u·w=0.','Тождество (u·u)det(v,w)=(af−be)(u·v)+(bc−ad)(u·w) даёт0.','u·u>0, значит направления v,w параллельны; общая точка даёт совпадение прямых.'),('P(0,h),C(t,0),D(s,0),h≠0.','PC²=h²+t², PD²=h²+s², PH²=h².','PC²−PD²=t²−s²: сравниваются |t| и |s|, а не t,s.','PC²−PH²=t²≥0, равенство только при t=0. Это общий вывод, не числовая проба.'))
EXAMPLES=(('Общее существование: направление u=(a,b)≠0, P=(c,d).','Возьми D=a²+b²>0, N=ac+bd, H=(aN/D;bN/D).','b·aN−a·bN=0, значит H на прямой через0 с направлением u. Числитель (P−H)·u равен (ac+bd)D−(a²+b²)N=0.','Если H=P, прямая через P с ненулевым направлением(−b,a) всё равно существует и перпендикулярна u. Это всеобщая конструкция, а не числовая проба.'),)+EXAMPLES
def topic(identifier,title,order):
    body=material('Построй перпендикуляр и проекции сам, затем обоснуй общие свойства отдельным символическим сертификатом.',THEORY,EXAMPLES,(('P на AB, значит перпендикуляр не существует.','Он существует и проходит через P; основание совпадает с P.'),('Делю доказательство на a.','Возможно a=0; безопасный общий множитель a²+b²>0.'),('Сравниваю координаты проекций.','Для длин сравниваются модули и их квадраты.')),(('Где основание при P∈AB?','В самой P.'),('Когда PC=PH?','Ровно при C=H.'),('Когда два перпендикуляра к одной прямой совпадают?','Если имеют общую точку.')))
    return {'id':identifier,'grade':7,'section':'Перпендикуляры и проекции','title':title,'description':body['intro'],'formula':r'$PC^2-PD^2=HC^2-HD^2$','lesson':body,'order':order,'sat':'','satReady':False,'prerequisites':['g7-authored-points-lines-order']}
TOPICS=[topic(CONSTRUCTION,'Свой перпендикуляр и сравнение проекций',455),topic(PROOF,'Докажи единственность перпендикуляра',456)]
FAMILIES={CONSTRUCTION:(outside,on,compare_projections,common_perpendicular),PROOF:(existence,uniqueness,oblique_identity)}
LEVELS_BY_TOPIC={CONSTRUCTION:('hard',)*4,PROOF:('hard',)*3}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':PROOF if code in ('7.1.2.9','7.1.2.10') else CONSTRUCTION,'status':'F','evidence':'Собственная вся прямая перпендикуляра, основание и свободная вторая точка из положения на/вне прямой; все квадраты наклонных/проекций, нулевые и противоположно направленные проекции, вертикальные случаи. Отдельные общие полиномиальные сертификаты доказывают существование через авторские числители и положительный знаменатель проекции, минимальность и сравнение проекций, единственность перпендикуляра и параллельность двух различных перпендикуляров через тождество со строго положительным a²+b²; числовые пробы не принимаются.'} for code in ('7.1.1.32','7.1.2.8','7.1.2.9','7.1.2.10')]
