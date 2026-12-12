"""Universal Cartesian certificates for Thales, proportions and midlines.

Coordinates are formal variables, never a finite set of numeric trials.
The line lemma is proved in the lesson; similarity is not a premise.
"""
import json

from .curriculum_extensions import material
from .expressions import add, multiply
from .grading import AnswerError
from .locus_certificates import polynomial, nonzero_proportional

THALES='g8-universal-thales-proportions'
MIDLINES='g8-universal-midline-certificates'
LEGACY_LESSONS={}
MODES=('equal_rays','equal_crossing','equal_parallel','ratio_inner','ratio_beyond','ratio_opposite','triangle_midline','trapezoid_midline')
VARIABLES={mode:('a','b','c','t','s','r') if mode in ('equal_rays','equal_crossing') else ('a','b','t','s','r') if mode=='equal_parallel' else ('a','b','c','t','s') if mode.startswith('ratio_') else ('a','b','c','k') if mode=='trapezoid_midline' else ('a','b','c') for mode in MODES}


def choice(key,label,items):
    return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':text} for value,text in items]}


def fields(mode):
    if mode in ('equal_rays','equal_crossing','equal_parallel'):
        names=[('baseFactor','Ненулевой общий геометрический множитель K'),('middleCross','Скалярное условие параллельности MN и AB'),('upperCross','Скалярное условие параллельности CD и AB'),('middleRelation','После сокращения K: левый многочлен условия для средней секущей'),('upperRelation','После сокращения K: левый многочлен условия для верхней секущей'),('rightDifference','Разность верхнего и нижнего параметрических отрезков на второй секущей'),('combination','Полная комбинация двух написанных условий, равная этой разности'),('differenceResidual','Разность между написанной разностью отрезков и комбинацией'),('witness','Свой ненулевой множитель, связывающий ОБА условия с middleCross и upperCross')]
        reason='positive_separation' if mode=='equal_parallel' else 'independent'
        conclusions=[choice('nonzero','Почему K можно сократить?',[(reason,'Из строгих предпосылок о различных секущих и их размещении'),('samples','По нескольким подстановкам'),('always','Любой многочлен ненулевой')]),choice('order','Почему равны именно длины соответствующих отрезков?', [('ordered','После полученных равенств параметры расположены в указанном порядке, отрезки имеют положительные длины'),('signed','Знак и порядок точек не имеют значения'),('unchecked','Порядок доказывать не нужно')])]
    elif mode.startswith('ratio_'):
        names=[('baseFactor','Ненулевой множитель K из невырожденности треугольника'),('parallelCross','Скалярное условие MN ∥ AB'),('relation','Собственное уравнение, эквивалентное s=t: введи левую часть'),('witness','Свой ненулевой множитель для parallelCross=witness·relation'),('firstNumerator','Числитель отношения ДЛИН OM/MA, после сокращения длины OA'),('firstDenominator','Знаменатель отношения ДЛИН OM/MA'),('secondNumerator','Числитель отношения ДЛИН ON/NB, после сокращения длины OB'),('secondDenominator','Знаменатель отношения ДЛИН ON/NB'),('ratioResidual','Первое перекрёстное произведение минус второе: числ1·знам2−числ2·знам1')]
        conclusions=[choice('nonzero','Почему множитель K ненулевой?', [('independent','a>0 и c≠0: треугольник невырожден; положительные числовые масштабы не меняют это'),('samples','По нескольким примерам'),('always','Любой множитель ненулевой')]),choice('lengths','Почему можно перейти к отношению длин?', [('positive_after_equality','Сначала из параллельности следует s=t; затем из заданного диапазона t следуют правильные модули и положительные знаменатели'),('signed','Параметры всегда равны неотрицательным длинам'),('unchecked','Знаменатели можно не проверять')])]
    else:
        names=[('xM','x середины первой боковой стороны'),('yM','y середины первой боковой стороны'),('xN','x середины второй боковой стороны'),('yN','y середины второй боковой стороны'),('dx','Разность xN−xM'),('dy','Разность yN−yM'),('parallelCross','Скалярное условие параллельности средней линии основанию'),('lengthFactor','Положительный множитель длины относительно AB'),('metricResidual','4·MN² минус квадрат удвоенной требуемой длины, раскрытый через координаты')]
        reason='positive_bases' if mode=='trapezoid_midline' else 'nondegenerate'
        conclusions=[choice('nonzero','Почему основания и средняя линия невырождены?',[(reason,'Из явных a>0, c≠0 и, для трапеции, k>0'),('samples','По числовому рисунку'),('always','Любая фигура невырождена')]),choice('lengths','Почему из квадратов следует нужная длина?', [('nonnegative','Обе длины положительны, поэтому выбирается положительный корень, а не ±; подобие не используется'),('plusminus','Длина может иметь оба знака'),('unproved_similarity','Достаточно сослаться на ещё не доказанное подобие')])]
    result=[{'key':key,'kind':'expression','label':label,'variables':list(VARIABLES[mode]),'polynomialOnly':True} for key,label in names]
    return result+conclusions+[choice('scope','Область доказательства',[('all','Все формальные координаты при строгих предпосылках'),('grid','Только нарисованные примеры'),('some','Хотя бы один набор чисел')])]


def expected(mode,p,q):
    K=f'{p*q}*a*c'
    if mode in ('equal_rays','equal_crossing'):
        formulas={'baseFactor':K,'middleCross':f'{K}*(s-t)','upperCross':f'{K}*(r-2*t+1)','middleRelation':'s-t','upperRelation':'r-2*t+1','rightDifference':'r-2*s+1','combination':'(r-2*t+1)-2*(s-t)','differenceResidual':'0','witness':K}
        return formulas,{'nonzero':'independent','order':'ordered','scope':'all'}
    if mode=='equal_parallel':
        K=f'{p}*a'
        formulas={'baseFactor':K,'middleCross':f'{K}*(t+{q}*b-s)','upperCross':f'{K}*(2*t+{q}*b-r)','middleRelation':f't+{q}*b-s','upperRelation':f'2*t+{q}*b-r','rightDifference':f'r-2*s+{q}*b','combination':f'2*(t+{q}*b-s)-(2*t+{q}*b-r)','differenceResidual':'0','witness':K}
        return formulas,{'nonzero':'positive_separation','order':'ordered','scope':'all'}
    if mode.startswith('ratio_'):
        if mode=='ratio_inner':first,second=('t','1-t'),('s','1-s');residual='t-s'
        elif mode=='ratio_beyond':first,second=('t','t-1'),('s','s-1');residual='s-t'
        else:first,second=('-t','1-t'),('-s','1-s');residual='s-t'
        formulas={'baseFactor':K,'parallelCross':f'{K}*(s-t)','relation':'s-t','witness':K,'firstNumerator':first[0],'firstDenominator':first[1],'secondNumerator':second[0],'secondDenominator':second[1],'ratioResidual':residual}
        return formulas,{'nonzero':'independent','lengths':'positive_after_equality','scope':'all'}
    if mode=='triangle_midline':
        formulas={'xM':f'{p}*a/2','yM':'0','xN':f'{q}*b/2','yN':f'{q}*c/2','dx':f'({q}*b-{p}*a)/2','dy':f'{q}*c/2','parallelCross':'0','lengthFactor':'1/2','metricResidual':'0'}
        return formulas,{'nonzero':'nondegenerate','lengths':'nonnegative','scope':'all'}
    formulas={'xM':f'{q}*b/2','yM':f'{q}*c/2','xN':f'({p}*a+{q}*b+{p}*k*a)/2','yN':f'{q}*c/2','dx':f'{p}*a*(1+k)/2','dy':'0','parallelCross':'0','lengthFactor':'(1+k)/2','metricResidual':'0'}
    return formulas,{'nonzero':'positive_bases','lengths':'nonnegative','scope':'all'}


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='proportional_certificate':raise AnswerError('Неизвестный формат доказательства пропорций.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[key]) is not int or not 1<=g[key]<=10 for key in ('p','q')):raise AnswerError('Нужны исходные параметры общего доказательства.')
    mode=g['mode']
    if response.get('fields')!=fields(mode):raise AnswerError('Состав полей доказательства менять нельзя.')
    return mode,g['p'],g['q']


def parse(raw,response):
    mode,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни все поля общего доказательства, до4096 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать доказательство.') from None
    schema=fields(mode)
    if not isinstance(values,dict) or set(values)!={field['key'] for field in schema}:raise AnswerError('Нужны все поля без пропусков и лишних данных.')
    parsed={}
    for field in schema:
        key=field['key'];value=values[key]
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Каждое поле — непустая строка до160 знаков.')
        if field['kind']=='choice':
            if value not in {option['value'] for option in field['options']}:raise AnswerError('Выбери одно из предложенных обоснований.')
            parsed[key]=value
        else:parsed[key]=polynomial(value,VARIABLES[mode])
    return values,parsed


def matches(raw,response,target=None):
    if raw is None:return False
    mode,p,q=source(response);_,actual=parse(raw,response);formulas,choices=expected(mode,p,q);variables=VARIABLES[mode]
    free={'relation','witness'} if mode.startswith('ratio_') else set()
    for key,value in formulas.items():
        if key not in free and actual[key]!=polynomial(value,variables):return False
    if any(actual[key]!=value for key,value in choices.items()):return False
    if mode.startswith('ratio_'):
        if not nonzero_proportional(actual['witness'],actual['baseFactor']):return False
        if multiply(actual['witness'],actual['relation'])!=actual['parallelCross']:return False
        residual=add(multiply(actual['firstNumerator'],actual['secondDenominator']),{power:-coefficient for power,coefficient in multiply(actual['secondNumerator'],actual['firstDenominator']).items()})
        return residual==actual['ratioResidual']
    if mode in ('equal_rays','equal_crossing','equal_parallel'):
        return multiply(actual['witness'],actual['middleRelation'])==actual['middleCross'] and multiply(actual['witness'],actual['upperRelation'])==actual['upperCross'] and actual['rightDifference']==actual['combination']
    return True


def describe(raw,response):
    if raw is None:return '—'
    try:
        values,_=parse(raw,response)
        return '; '.join(field['label']+': '+(next(option['label'] for option in field['options'] if option['value']==values[field['key']]) if field['kind']=='choice' else values[field['key']]) for field in response['fields'])
    except (AnswerError,TypeError,ValueError):return '—'


def context(mode,p,q):
    triangle=f'O=(0;0), A=({p}a;0), B=({q}b;{q}c), где a>0,c≠0; a,b,c — произвольные формальные координаты. Так размещается любой невырожденный треугольник переносом и поворотом, без изменения длин и параллельности. '
    if mode=='equal_rays':return triangle+f'M=tA=({p}ta;0), C=(2t−1)A=({p}(2t−1)a;0), N=sB=({q}sb;{q}sc), D=rB=({q}rb;{q}rc). Здесь t>1, s,r произвольны до вывода; AB∥MN∥CD. На первой секущей A,M,C идут по порядку и AM=MC. Докажи Фалеса: на второй секущей B,N,D тоже идут по порядку и BN=ND. middleCross=det(N−M,B−A), upperCross=det(D−C,B−A), rightDifference=(r−s)−(s−1). combination=upperRelation−2·middleRelation. '
    if mode=='equal_crossing':return triangle+f'M=tA=({p}ta;0), C=(2t−1)A=({p}(2t−1)a;0), N=sB=({q}sb;{q}sc), D=rB=({q}rb;{q}rc), где t≤1/2, s,r произвольны до вывода. Три РАЗЛИЧНЫЕ параллельные прямые ℓ0,ℓ1,ℓ2 содержат соответственно пары A/B,M/N,C/D. На первой секущей A,M,C идут по убыванию параметра, AM=MC; C лежит на противоположной от A полуоси либо совпадает с O. Докажи правильный порядок B,N,D и BN=ND. При t=0 точки M=N=O совпадают; при t=1/2 совпадают C=D=O. Соответствующая ℓ1 или ℓ2 — данная параллель через O, а не прямая, определённая двумя совпавшими точками. Условия middleCross=det(N−M,B−A)=0 и upperCross=det(D−C,B−A)=0 необходимы и для совпавших точек одной данной линии; обратный признак для нулевого направления здесь НЕ используется. rightDifference=(1−s)−(s−r), combination=upperRelation−2·middleRelation. '
    if mode=='equal_parallel':return f'Две РАЗЛИЧНЫЕ параллельные секущие — вертикальные прямые x=0 и x={p}a, a>0. На первой A=(0;0),M=(0;t),C=(0;2t),t>0. На второй B=({p}a;{q}b),N=({p}a;s),D=({p}a;r); a,b,t,s,r формальны. AB∥MN∥CD; AM=MC. Докажи BN=ND с правильным порядком B,N,D. middleCross=det(N−M,B−A), upperCross=det(D−C,B−A), rightDifference=(r−s)−(s−{q}b). combination=2·middleRelation−upperRelation. Этот случай нельзя получить предположением, что две секущие пересекаются в конечной точке. '
    if mode.startswith('ratio_'):
        position={'ratio_inner':'0<t<1: M внутри OA','ratio_beyond':'t>1: M за A на луче OA','ratio_opposite':'t<0: M на противоположном луче'}[mode]
        return triangle+f'M=({p}ta;0), N=({q}sb;{q}sc); {position}, s произволен до вывода; MN∥AB. Докажи s=t и OM/MA=ON/NB как отношения НЕОТРИЦАТЕЛЬНЫХ ДЛИН, с верными знаками в этом положении. parallelCross=det(N−M,B−A); K — множитель при s−t. Сначала параллельность и K≠0 дают s=t, только затем можно утверждать диапазон s и ненулевость знаменателей отношений. relation может быть любым ненулевым числовым масштабом s−t, согласованным с witness. '
    if mode=='triangle_midline':return triangle+'M — середина OA, N — середина OB. Сам запиши ВСЕ координаты M,N, разности dx=xN−xM,dy=yN−yM, parallelCross=det(N−M,B−A), положительный множитель длины MN относительно AB и metricResidual=4(dx²+dy²)−((xB−xA)²+(yB−yA)²). Докажи MN∥AB и MN=AB/2 без ссылки на подобие треугольников. '
    return f'A=(0;0), B=({p}a;0), D=({q}b;{q}c), C=({q}b+{p}ka;{q}c), где a>0,c≠0,k>0,k≠1; a,b,c,k формальны. ABCD — произвольная выпуклая трапеция с основаниями AB и DC после переноса/поворота осей. M — середина AD, N — середина BC. Сам запиши ВСЕ их координаты, разности dx=xN−xM,dy=yN−yM, parallelCross=det(N−M,B−A), положительный множитель длины MN относительно AB и metricResidual=4(dx²+dy²)−({p}a+{p}ka)². Докажи параллельность и MN=(AB+DC)/2, не перепутав сумму оснований с их разностью. '


def make(i,j,mode):
    p,q=i+1,j+1;formulas,choices=expected(mode,p,q);answer=dict(formulas,**choices)
    prompt=context(mode,p,q)+'Обозначение det((x;y),(z;w)) здесь означает только скалярный многочлен x*w−y*z. Лемма об уравнениях прямых и её обоснование есть в уроке; теорема о подобии НЕ является посылкой. Все буквы формальны: проверяется полиномиальное тождество для всех координат, не конечные числовые подстановки. Вводи левые многочленные части без знака равенства, умножение через *, степени через ^; деление на переменные и неположительные степени переменных запрещены. Это ограниченный проверяемый сертификат, не произвольный свободный текст.'
    response={'kind':'proportional_certificate','given':{'mode':mode,'p':p,'q':q},'fields':fields(mode)}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Раскрой скалярное условие параллельности через координаты из условия; не заменяй его нулём до вывода нужного соотношения параметров.','Сначала докажи ненулевость геометрического множителя, затем сократи его. Для длин проверь положение точек и знаки; отрицательный параметр сам по себе не длина.','Для средней линии координаты середины — полусумма координат концов. Квадраты расстояний сравнивай по Пифагору, а длины бери положительные.'],'solution':['Перенос/поворот осей сохраняет параллельность и длины, поэтому координатное размещение не ограничивает фигуру числовой сеткой.','Из уравнения прямой следует скалярная лемма параллельности. В двух пересекающихся секущих ненулевой общий множитель — '+f'{p*q}ac'+', в двух параллельных секущих — '+f'{p}a'+'. Сокращение обосновано строгими предпосылками; подобие не требуется.','Для Фалеса сначала выводятся оба соотношения параллельности. Их указанная комбинация обнуляет разность соответствующих отрезков; порядок точек доказывается из t>1 либо t>0. Для пропорций сначала получается s=t, затем выбираются модули согласно диапазону t.','Для средней линии полусуммы координат дают параллельность, а тождество квадратов расстояний даёт нужную длину. Положительность оснований исключает отрицательный корень; у трапеции берётся сумма, а не разность оснований.','Полный сертификат данного случая: '+json.dumps(answer,ensure_ascii=False)+'. Эквивалентные полиномиальные записи принимаются; отношение и witness можно согласованно масштабировать в заданиях на пропорции.']}


def equal_rays(i,j):return make(i,j,'equal_rays')
def equal_crossing(i,j):return make(i,j,'equal_crossing')
def equal_parallel(i,j):return make(i,j,'equal_parallel')
def ratio_inner(i,j):return make(i,j,'ratio_inner')
def ratio_beyond(i,j):return make(i,j,'ratio_beyond')
def ratio_opposite(i,j):return make(i,j,'ratio_opposite')
def triangle_midline(i,j):return make(i,j,'triangle_midline')
def trapezoid_midline(i,j):return make(i,j,'trapezoid_midline')


THEORY=('Координаты здесь произвольны. Сначала переносим начало в одну вершину и поворачиваем первую сторону на +Ox. Её длина положительна, а ненулевая высота другой вершины выражает невырожденность. Это не предположение о частном прямоугольном треугольнике и не применение подобия.',
 'Нужная алгебраическая лемма: для двух ненулевых направлений (x,y),(z,w) прямые параллельны или совпадают тогда и только тогда, когда xw−yz=0. Обоснование из уравнения прямой: нормаль (w,−z) ненулевая; прямая wX−zY=C имеет направление (z,w). Разность координат любых двух её точек даёт wx−zy=0. Для другой параллельной прямой меняется только C. Обратно, из wx−zy=0 пара разностей координат не меняет wX−zY, то есть задаёт это же направление. Вертикальный случай z=0 не требует деления на z; тогда w≠0 и x=0. Необходимое равенство верно и для двух совпавших точек данной прямой, но обратный признак направления для нулевой пары неприменим. Здесь det — лишь короткое имя этого скалярного выражения, не ссылка на более позднюю векторную теорему.',
 'При O=(0,0),A=(a,0),B=(b,c),a>0,c≠0,M=tA,N=sB скалярное условие MN∥AB равно (sb−ta)c−sc(b−a)=ac(s−t)=0. Ненулевость ac даёт s=t. Тогда при 0<t<1 отношения OM/MA и ON/NB равны t/(1−t). Для t>1 знаменатели t−1; для t<0 числители −t. Параметры и длины нельзя путать.',
 'Фалес для пересекающихся секущих: пусть A,M,C имеют параметры 1,t,2t−1,t>1. Две параллельности дают s=t и r=2t−1 на другой секущей. Разность (r−s)−(s−1)=r−2s+1 равна (r−2t+1)−2(s−t)=0. При t>1 доказан порядок B,N,D; потому равны именно положительные длины BN,ND. Это размещение охватывает три параллели по одну сторону точки пересечения секущих: первой выбирается ближайшая к ней параллель.',
 'Если крайние параллели лежат по разные стороны точки пересечения секущих либо одна проходит через неё, выбираем A на положительной полуоси и параметры1,t,2t−1 с t≤1/2. Теперь порядок убывающий:1>t>2t−1; та же комбинация обнуляет (1−s)−(s−r). Если средняя параллель проходит через O, t=0 и её две точки пересечения совпадают. Если через O проходит крайняя параллель, t=1/2 и совпадают последние две точки. Сама прямая остаётся данной, необходимое скалярное равенство верно; мы не объявляем две совпавшие точки направлением. Случаиt≤1/2 охватывают обе стороны и прохождение средней или крайней параллели через общую точку.',
 'Если сами секущие параллельны, их общая точка отсутствует. Размещаем их как x=0 и x=a,a>0. Пусть первая тройка имеет ординаты 0,t,2t,t>0, а вторая b,s,r. Из параллельности поперечных прямых получаем t+b−s=0 и2t+b−r=0. Их комбинация2(t+b−s)−(2t+b−r)=r−2s+b=0 даёт равенство отрезков на второй секущей. Этот случай обосновывается отдельно.',
 'Произвольное число параллельных прямых сводится к доказанной общей тройке: для каждых трёх последовательных параллелей равенство двух соседних отрезков на первой секущей даёт равенство соответствующих двух на второй. Повторяя это по всей последовательности, получаем равенство всех соответствующих отрезков, а не только первых двух.',
 'Средняя линия треугольника: середины OA и OB имеют координаты (a/2,0),(b/2,c/2). Их разности равны половине разностей B−A, поэтому скалярное условие параллельности равно0. По Пифагору 4MN²=(b−a)²+c²=AB². Обе длины положительны, поэтому MN=AB/2. Использованы формула середины, уравнение прямой и Пифагор восьмого класса, а не подобие девятого.',
 'Трапеция A=(0,0),B=(a,0),D=(b,c),C=(b+ka,c),a>0,c≠0,k>0. Середины боковых сторон: M=(b/2,c/2),N=((a+b+ka)/2,c/2). Их ординаты равны, а разность абсцисс a(1+k)/2>0. Значит MN параллельна основаниям и MN=(a+ka)/2=(AB+DC)/2. Условие k≠1 исключает параллелограмм из определения трапеции; сама формула верна и в этом предельном случае.',
 'Все необходимые выражения и ненулевые основания ученик вводит сам. Проверяются общие коэффициентные тождества, правильное соответствие отрезков, направление отношений и положительность после вывода. Несколько примеров, нулевой множитель, деление на неизвестную координату или неподтверждённая ссылка на подобие не заменяют доказательства. Язык ограничен полиномиальными сертификатами; произвольные свободные доказательства не распознаются.')
EXAMPLES=(('Почему параллельность даёт одинаковый параметр?', 'A=(a,0),B=(b,c),M=(ta,0),N=(sb,sc);a>0,c≠0.','(sb−ta)c−sc(b−a)=ac(s−t)=0; ac≠0, поэтому s=t.','Если t=3/2, правильное отношение длин t/(t−1)=3, а не t/(1−t)=−3.'),('Фалес без подобия и без числовой проверки.','Параметры первой тройки1,t,2t−1; второй1,s,r; t>1.','Параллельность даёт s−t=0,r−2t+1=0. Их комбинация равнаr−2s+1=0.','Отрезки второй секущей имеют положительные параметрыs−1 иr−s, которые равны.'),('Средняя линия произвольного треугольника.','O=(0,0),A=(a,0),B=(b,c);M=(a/2,0),N=(b/2,c/2).','Условие параллельности0;4MN²=(b−a)²+c²=AB² по Пифагору.','Положительные длины дают MN=AB/2. Нельзя писать только равенство квадратов, забыв выбор знака.'),('Средняя линия трапеции при произвольном сдвиге верхнего основания.','A=(0,0),B=(a,0),D=(b,c),C=(b+ka,c),a>0,c≠0,k>0.','M=(b/2,c/2),N=((a+b+ka)/2,c/2);dx=a(1+k)/2,dy=0.','Это параллельная основаниям прямая; положительная длина средней линии — полусумма оснований независимо от b.'))


def topic(identifier,title,order):
    body=material('Докажи Фалеса, отношения и средние линии общими координатными тождествами, не используя неподтверждённое подобие.',THEORY,EXAMPLES,(('Заменяю условие параллельности нулём до раскрытия.','Сначала нужно авторское выражение через параметры и его ненулевой множитель.'),('Сокращаю a или c без предпосылки.','Нужна явная невырожденность: a>0,c≠0.'),('При t<0 пишу t как длину.','Длина параметризована модулем; для противоположного луча нужен−t.'),('У трапеции беру разность оснований.','Между серединами боковых сторон получается их полусумма.')),(('Нужна ли теорема подобия?','Нет: применяются уравнение прямой, координаты середины и Пифагор.'),('Как обойти вертикальное направление?','Скалярное условие не делит на отдельную координату.'),('Что даёт t=s до перехода к пропорциям?','Одинаковое положение точек и правильные положительные знаменатели.')))
    return {'id':identifier,'grade':8,'section':'Общие доказательства Фалеса и средних линий','title':title,'description':body['intro'],'formula':'','lesson':body,'order':order,'sat':'','satReady':False,'prerequisites':['g8-thales','g7-authored-parallel-foundations']}


TOPICS=[topic(THALES,'Фалес и пропорции: всеобщий сертификат',465),topic(MIDLINES,'Выведи обе средние линии без подобия',466)]
FAMILIES={THALES:(equal_rays,equal_crossing,equal_parallel,ratio_inner,ratio_beyond,ratio_opposite),MIDLINES:(triangle_midline,trapezoid_midline)}
LEVELS_BY_TOPIC={THALES:('hard',)*6,MIDLINES:('hard',)*2}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':identifier,'status':'F','evidence':evidence} for code,identifier,evidence in (
 ('8.1.1.7',THALES,'Собственные общие скалярные условия параллельности, ненулевой геометрический множитель и комбинация двух равенств доказывают Фалеса на пересекающихся И параллельных секущих. Строгий порядок точек переводит равенство параметрических отрезков в равенство длин. Лемма уравнений прямых обоснована в уроке; неподтверждённое подобие не посылка.'),
 ('8.1.1.8',THALES,'Общий вывод равенства параметров из авторского условия параллельности с ненулевым множителем и вывод всех частей пропорции длин проверяется для внутреннего деления, продолжения стороны и противоположного луча. Отдельно вводятся числители, знаменатели, перекрёстная разность и обоснование знаков после доказанного равенства параметров.'),
 ('8.1.1.12',MIDLINES,'Самостоятельные координаты обеих середин, обе разности координат, параллельность, положительный множитель и общее метрическое тождество доказывают теорему средней линии произвольного треугольника через формулу середины/Пифагора восьмого класса, без ссылки на последующее подобие; прежние вычислительные семейства дают применение.'),
 ('8.1.1.13',MIDLINES,'Самостоятельный общий сертификат обеих середин боковых сторон произвольной выпуклой трапеции, параллельности и полусуммы положительных оснований. Свободный сдвиг верхнего основания и невырожденность явны; разность оснований и отрицательный корень отвергаются, прежние числовые применения сохраняются.'))]
