"""Statistical reasoning and consistency checks for the learner's own data."""
import json
from collections import Counter
from fractions import Fraction as Q

from .curriculum_extensions import material
from .grading import AnswerError, parse_number

LEGACY_LESSONS={}
TOPICS=[]
FAMILIES={}
LEVELS_BY_TOPIC={}
GOAL_EVIDENCE=[]

def n(value):return str(Q(value))
def number(key,label):return {'key':key,'kind':'number','label':label}
def roots(key,label):return {'key':key,'kind':'roots','label':label}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':text} for v,text in options]}
def finite(values):return ';'.join(n(value) for value in sorted(set(values))) or '∅'
COMPARE=[('less','Меньше'),('equal','Равно'),('more','Больше')]
def compare(a,b):return 'less' if a<b else 'more' if a>b else 'equal'

def task(prompt,values,fields,steps,diagram=None):
    response={'kind':'function','fields':fields}
    if diagram:response['statisticsDiagram']=diagram
    return {'ru':prompt,'en':prompt,'answer':json.dumps(values,ensure_ascii=False),'response':response,
            'hints':['Различай объекты исследования, измеренные значения и число повторов каждого значения.',
                     'Проверь все данные, единицы и масштаб; у гистограммы с разной шириной частоту задаёт площадь, а не высота.'],
            'solution':list(steps)}

def classify_sample(i,j):
    population=100+10*i+j;x=[i-4,i-2,i+1];raw=[x[2],x[0],x[1],x[0],x[1],x[0]]
    random=(i+j)%2==0
    plan='Номера всех проб перемешали и вслепую вытянули шесть различных номеров: любой набор из шести равновозможен.' if random else 'Взяли первые шесть проб с ближайшей полки, не перемешивая и не проводя случайного выбора.'
    options=[('all',f'Все {population} проб партии'),('chosen','Шесть выбранных проб'),('values','Шесть измеренных температур')]
    fields=[choice('population','Генеральная совокупность',options),choice('sample','Выборка объектов',options),choice('random','Является ли описанный отбор случайным?',[('yes','Да'),('no','Нет')]),roots('variants','Все различные варианты температуры')]
    fields += [number('v'+str(k),'Элемент вариационного ряда '+str(k+1)) for k in range(6)]
    values={'population':'all','sample':'chosen','random':'yes' if random else 'no','variants':finite(x),**{'v'+str(k):n(value) for k,value in enumerate(sorted(raw))}}
    return task(f'В лабораторной партии {population} проб раствора хотят исследовать температуру. {plan} '
                'Получены температуры в °C: '+', '.join(map(str,raw))+'. Выдели генеральную совокупность и выборку ОБЪЕКТОВ, оцени способ отбора, перечисли все варианты и самостоятельно составь полный вариационный ряд из шести значений с сохранением повторов.',
                values,fields,[f'Генеральная совокупность — все {population} проб партии; выборка — шесть отобранных проб, а температуры — значения признака.',
                               'Случайность определяется механизмом отбора, а не внешним видом чисел: '+('здесь любой набор равновозможен.' if random else 'здесь используется удобство расположения, случайного отбора нет.'),
                               'Варианты: '+finite(x)+'. Вариационный ряд: '+', '.join(map(str,sorted(raw)))+'. Повторы не удаляются.'])

def table_data(i,j):
    return [i-4,i-2,i+1],[i%3+1,j%3+2,(i+j)%4+1]

def table_violations(f,r,correct):
    total=sum(correct);bad=[]
    if any(value<0 for value in f):bad.append(1)
    if any(Q(value).denominator!=1 for value in f):bad.append(2)
    if sum(f)!=total:bad.append(3)
    if any(not 0<=value<=1 for value in r):bad.append(4)
    if sum(r)!=1:bad.append(5)
    if any(relative!=Q(count,total) for count,relative in zip(f,r)):bad.append(6)
    if list(f)!=list(correct):bad.append(7)
    return bad

def repair_frequency_table(i,j):
    x,correct=table_data(i,j);total=sum(correct);f=list(map(Q,correct));r=[Q(value,total) for value in correct]
    case=(i+j)%6
    if case==1:f[0]=Q(-1)
    elif case==2:f[1]+=Q(1,2)
    elif case==3:f[2]+=1
    elif case==4:r[1]=Q(-1 if i%2==0 else 2)
    elif case==5:r[0]+=Q(1,10);r[1]-=Q(1,10)
    raw=[value for value,count in zip(x,correct) for _ in range(count)]
    raw=raw[::2]+raw[1::2][::-1]
    codes='1 — есть отрицательная абсолютная частота; 2 — абсолютная частота не целая; 3 — сумма абсолютных частот не равна объёму; 4 — относительная частота вне [0;1]; 5 — сумма относительных частот не равна 1; 6 — хотя бы одна строка нарушает r=f/N; 7 — абсолютные частоты не совпадают с исходными наблюдениями.'
    fields=[roots('errors','ВСЕ номера нарушенных ограничений; если нарушений нет, ∅')]
    values={'errors':finite(table_violations(f,r,correct))}
    for k in range(3):
        fields.extend((number('f'+str(k),'Исправленная абсолютная частота x='+str(x[k])),number('r'+str(k),'Исправленная относительная частота x='+str(x[k]))))
        values.update({f'f{k}':n(correct[k]),f'r{k}':n(Q(correct[k],total))})
    diagram={'kind':'table','headers':['Вариант x','Показанная f','Показанная r'],'rows':[[str(x[k]),n(f[k]),n(r[k])] for k in range(3)]}
    return task('Проверь ВСЮ показанную частотную таблицу по исходным наблюдениям: '+', '.join(map(str,raw))+f'. Объём N={total}. '
                'Перечисли все нарушенные ограничения, затем введи всю исправленную таблицу (включая уже верные ячейки). Номера: '+codes,
                values,fields,[f'Считаем по исходному набору частоты {correct}, сумма {total}.',
                               'Проверяем независимо знак, целочисленность, обе суммы, границы долей, связь r=f/N и соответствие наблюдениям. Нарушены номера: '+values['errors']+'.',
                               'Исправленные доли: '+', '.join(n(Q(count,total)) for count in correct)+'. В каждой строке частота и доля согласованы.'],diagram)

def discrete_data(i,j):return [i-5,i-3,i,i+4],[i%4,j%5+1,(i+j)%4,j%3+2]

def analyze_discrete(i,j,kind):
    x,f=discrete_data(i,j);total=sum(f);low=sum(f[:2]);high=sum(f[2:]);modes=[value for value,count in zip(x,f) if count==max(f)]
    values={'total':n(total),'modes':finite(modes),'below':n(low),'share':n(Q(low,total)),'comparison':compare(low,high),'difference':n(low-high),'interpolate':'no'}
    fields=[number('total','Объём наблюдений N'),roots('modes','Все моды: варианты с максимальной частотой'),number('below',f'Число наблюдений x<{x[2]}'),number('share',f'Доля наблюдений x<{x[2]}'),choice('comparison',f'Число x<{x[2]} по сравнению с числом x≥{x[2]}',COMPARE),number('difference','Численная проверка вывода: нижняя группа минус верхняя'),choice('interpolate',f'Позволяет ли соединение точек утверждать наличие наблюдений x={n(Q(x[1]+x[2],2))}?',[('yes','Да, любая точка отрезка — наблюдение'),('no','Нет, отрезки показывают частотную тенденцию, не новые варианты')])]
    diagram={'kind':kind,'xLabel':'Значение признака x','yLabel':'Абсолютная частота f','points':[[value,count] for value,count in zip(x,f)],'headers':['Вариант x','Частота f'],'rows':[[str(value),str(count)] for value,count in zip(x,f)]}
    return task(('По готовому полигону абсолютных частот' if kind=='polygon' else 'По готовой таблице абсолютных частот')+f' исследуй распределение. Значения признака могут быть отрицательными; частоты — неотрицательные числа наблюдений. '
                'Показанные пары (x;f): '+', '.join(f'({value};{count})' for value,count in zip(x,f))+'. '
                f'Сравни группы по порогу {x[2]}, найди все моды и подкрепи сравнение численной разностью. Линии полигона не означают непрерывный набор наблюдений.',values,fields,
                [f'Суммируем ВСЕ частоты: N={total}; максимальная частота {max(f)} у вариантов {finite(modes)}.',
                 f'При x<{x[2]} частоты {f[0]}+{f[1]}={low}; в другой группе {high}. Доля {low}/{total}={n(Q(low,total))}.',
                 f'Разность {low}−{high}={low-high} подтверждает выбранное сравнение. Соединяющие отрезки не добавляют новых наблюдавшихся вариантов.'],diagram)

def analyze_table(i,j):return analyze_discrete(i,j,'table')
def analyze_polygon(i,j):return analyze_discrete(i,j,'polygon')

def interval_data(i,j):
    bounds=[i-5];widths=[1,2+i%2,3+j%2]
    for width in widths:bounds.append(bounds[-1]+width)
    counts=[i+2,j+3,i+j+4]
    return bounds,widths,counts,[Q(count,width) for count,width in zip(counts,widths)]

def histogram_diagram(bounds,heights):
    return {'kind':'histogram','xLabel':'Интервалы признака x','yLabel':'Плотность абсолютной частоты h',
            'bins':[{'left':bounds[k],'right':bounds[k+1],'height':float(heights[k])} for k in range(3)],
            'headers':['Номер','Интервал','Показанная плотность h'],
            'rows':[[str(k+1),f'[{bounds[k]};{bounds[k+1]}'+(']' if k==2 else ')'),n(heights[k])] for k in range(3)]}

def repair_histogram(i,j):
    bounds,widths,counts,heights=interval_data(i,j);shown=list(heights);case=(i+j)%4
    if case==1:shown[1]=Q(counts[1])
    elif case==2:shown[2]+=1
    elif case==3:shown[0]+=1;shown[1]+=Q(1,2)
    bad=[k+1 for k in range(3) if shown[k]*widths[k]!=counts[k]]
    fields=[roots('errors','ВСЕ номера неверных столбцов; если всё верно, ∅'),*[number('h'+str(k),'Исправленная высота столбца '+str(k+1)) for k in range(3)],choice('reason','Проверяемое равенство для каждого столбца',[('area','Высота × ширина = частота'),('height','Высота = частота при любой ширине'),('sum','Сумма высот = число наблюдений')])]
    values={'errors':finite(bad),**{f'h{k}':n(heights[k]) for k in range(3)},'reason':'area'}
    return task('По исходной интервальной таблице частоты трёх интервалов равны соответственно '+', '.join(map(str,counts))+'. Показана предложенная гистограмма абсолютных частот; интервалы имеют РАЗНУЮ ширину. '
                'Найди все неверные столбцы и введи полный исправленный набор высот; объяснение выбери через проверяемое равенство.',values,fields,
                ['Ширины интервалов: '+', '.join(map(str,widths))+'. Частоты — площади, поэтому проверяем каждое произведение показанной высоты на ширину.',
                 'Ошибочны столбцы: '+values['errors']+'. В частности, совпадение высоты с частотой допустимо только при ширине 1.',
                 'Все правильные плотности: '+', '.join(n(height) for height in heights)+'. Их площади возвращают исходные частоты, а сумма площадей — объём.'],histogram_diagram(bounds,shown))

def analyze_histogram(i,j):
    bounds,widths,counts,heights=interval_data(i,j);total=sum(counts);low=sum(counts[:2]);topf=max(counts);toph=max(heights)
    values={'total':n(total),'largest':finite(k+1 for k,count in enumerate(counts) if count==topf),'tallest':finite(k+1 for k,height in enumerate(heights) if height==toph),'second':n(counts[1]),'below':n(low),'share':n(Q(low,total)),'comparison':compare(counts[2],counts[0]),'difference':n(counts[2]-counts[0]),'meaning':'area'}
    fields=[number('total','Объём наблюдений N'),roots('largest','Номера ВСЕХ интервалов с наибольшей частотой'),roots('tallest','Номера ВСЕХ самых высоких столбцов'),number('second','Число наблюдений во втором интервале'),number('below',f'Число наблюдений x<{bounds[2]}'),number('share',f'Доля наблюдений x<{bounds[2]}'),choice('comparison','Частота третьего интервала по сравнению с первым',COMPARE),number('difference','Численная проверка: частота третьего минус первого'),choice('meaning','Почему нельзя сравнивать частоты по одной высоте?',[('area','Частоту задаёт площадь, нужно учитывать ширину'),('height','Частоту всегда задаёт высота')])]
    return task('Прочитай готовую гистограмму абсолютных частот с неравными ширинами. Номера интервалов идут слева направо. '
                'Границы интервалов: '+', '.join(map(str,bounds))+'; показанные плотности: '+', '.join(map(n,heights))+'. '
                f'Первые два интервала полуоткрытые, последний включает правую границу; порог x<{bounds[2]} объединяет первые два. '
                'Различи наибольшую частоту и наибольшую плотность; сравнение подтверди численной разностью.',values,fields,
                ['Ширины: '+', '.join(map(str,widths))+'; умножаем каждую на считанную высоту. Частоты: '+', '.join(map(str,counts))+'.',
                 f'Всего N={total}, ниже порога {low}; доля {n(Q(low,total))}. Максимальная частота у интервалов {values["largest"]}, максимальная высота у {values["tallest"]}.',
                 f'Разность частот третьего и первого: {counts[2]}−{counts[0]}={counts[2]-counts[0]}. Вывод основан на площадях, не на высотах.'],histogram_diagram(bounds,heights))

def _decode(raw):
    if not isinstance(raw,str) or not raw or len(raw)>2048:raise AnswerError('Заполни собственные наблюдения и таблицу; общий предел 2048 знаков.')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise AnswerError('В ответе повторяются названия полей.')
            result[key]=value
        return result
    try:return json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать наблюдения. Проверь форму.') from None

def _numeric(raw,label):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>24:raise AnswerError('В поле «'+label+'» нужно точное число длиной до 24 знаков.')
    value=parse_number(raw)
    if value is None or abs(value)>100000:raise AnswerError('Числа должны быть конечными и по модулю не больше 100000.')
    return value

def parse_observations(raw,response):
    value=_decode(raw)
    if not isinstance(value,dict) or set(value)!={'topic','method','values','table','total'}:raise AnswerError('Нужны тема, метод, все наблюдения, таблица и объём.')
    for key,limit in (('topic',80),('method',200)):
        if not isinstance(value[key],str) or not value[key].strip() or len(value[key])>limit:raise AnswerError('Опиши неперсональную тему и способ получения данных.')
    observations=value['values'];minimum=response.get('minObservations',6);maximum=response.get('maxObservations',24)
    if not isinstance(observations,list) or not minimum<=len(observations)<=maximum:raise AnswerError(f'Введи от {minimum} до {maximum} собственных наблюдений.')
    numbers=[_numeric(item,'наблюдение') for item in observations]
    if len(set(numbers))>response.get('maxVariants',8):raise AnswerError('В этом упражнении допускается не больше 8 различных значений.')
    rows=value['table']
    if not isinstance(rows,list) or not 1<=len(rows)<=response.get('maxVariants',8):raise AnswerError('Составь таблицу: одна строка на каждое различное значение.')
    parsed=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'value','count','relative'}:raise AnswerError('В каждой строке нужны вариант, частота и доля.')
        variant=_numeric(row['value'],'вариант');count=_numeric(row['count'],'частота');relative=_numeric(row['relative'],'доля')
        if count.denominator!=1 or not 0<=count<=maximum:raise AnswerError('Абсолютная частота должна быть неотрицательным целым числом.')
        if not 0<=relative<=1:raise AnswerError('Относительная частота должна лежать от 0 до 1.')
        parsed.append((variant,int(count),relative))
    total=_numeric(value['total'],'объём')
    if total.denominator!=1 or not 0<=total<=maximum:raise AnswerError('Объём должен быть неотрицательным целым числом.')
    return value,numbers,parsed,int(total)

def matches(raw,response,target=None):
    if raw is None:return False
    _,values,rows,total=parse_observations(raw,response)
    counts=Counter(values)
    if len({row[0] for row in rows})!=len(rows):return False
    return total==len(values) and {row[0] for row in rows}==set(counts) and all(count==counts[value] and relative==Q(count,len(values)) for value,count,relative in rows)

def describe(raw,response):
    try:
        value,values,rows,total=parse_observations(raw,response)
        return 'Тема: '+value['topic']+'. Метод: '+value['method']+'. Данные: '+', '.join(map(n,values))+'. N='+str(total)+'. Таблица (вариант;частота;доля): '+', '.join('('+n(x)+';'+str(count)+';'+n(relative)+')' for x,count,relative in rows)+'. Проверена согласованность, а не происхождение наблюдений.'
    except (AnswerError,TypeError,ValueError):return '—'

def correct_description(raw,response):
    """Correct the submitted sample itself; an unrelated example is no key."""
    if raw is None:return 'Составь полную таблицу по собственному списку наблюдений.'
    try:
        source,values,_,_=parse_observations(raw,response)
        counts=Counter(values);total=len(values)
        corrected={**source,'total':str(total),'table':[
            {'value':n(value),'count':str(count),'relative':n(Q(count,total))}
            for value,count in sorted(counts.items())]}
        return describe(json.dumps(corrected,ensure_ascii=False),response)
    except (AnswerError,TypeError,ValueError):return 'Составь полную таблицу по собственному списку наблюдений.'

def advanced_table(i,j):
    return analyze_table(i+10,j+10)

def advanced_polygon(i,j):
    return analyze_polygon(i+10,j+10)

def collect_own(i,j):
    minimum,maximum=6+i,24-j
    response={'kind':'observations','minObservations':minimum,'maxObservations':maximum,'maxVariants':8}
    base=i%3;values=([base,base+1,base+1,base+2,base,base+1]+[base+(k%3) for k in range(i)])
    counts=Counter(values);total=len(values)
    example={'topic':f'Демонстрация: число меток на карточках набора {10*i+j+1}', 'method':f'Проверочный пример: последовательно просмотрено {total} карточек; это образец формата, не подтверждённый реальный сбор.',
             'values':list(map(str,values)),'total':str(total),'table':[{'value':n(value),'count':str(count),'relative':n(Q(count,total))} for value,count in sorted(counts.items())]}
    return {'ru':f'Практика самостоятельного сбора №{10*i+j+1}. Выбери неперсональную измеряемую величину (например, число граней упаковок, число семян в стручке или температуру воды). '
                  f'Кратко укажи тему с единицами и метод: какие объекты, как выбирались и одинаково измерялись. Самостоятельно запиши от {minimum} до {maximum} наблюдений, не более 8 разных значений. '
                  'Затем без автоподсчёта составь ВСЮ таблицу: каждый различный вариант ровно один раз, его абсолютная частота и точная доля; отдельно укажи объём. '
                  'Проверяется согласованность с твоими данными. Сервер не может подтвердить реальное происхождение наблюдений; учебный пример не выдавай за проведённый сбор.',
            'en':'Record your own nonpersonal observations and construct the complete frequency table.',
            'answer':json.dumps(example,ensure_ascii=False,separators=(',',':')),'response':response,
            'hints':['Сначала записывай каждое измерение отдельно, включая повторы; не вводи имена и чужие персональные данные.',
                     'Для каждого различного значения сосчитай повторы. Доли записывай точно как частота/объём; сумма частот равна объёму, сумма долей равна 1.'],
            'solution':['Собираем данные по выбранному плану и сохраняем исходный список без удаления повторов.',
                        'Группируем одинаковые числовые значения; в таблице каждое встречается один раз, частота равна числу его появлений.',
                        'Делим каждую частоту на число записанных наблюдений. Проверяем весь набор строк, обе суммы и отсутствие лишних вариантов.',
                        'Ответ зависит от собственных данных: единого фиксированного набора нет. Автоматическая согласованность не доказывает, что измерения действительно были выполнены.']}

THEORY=('Генеральная совокупность — все объекты, о которых хотят сделать вывод; выборка — отобранные объекты. Варианта — отдельное значение признака. Вариационный ряд — все наблюдения по возрастанию с сохранением повторов. Список различных вариантов и вариационный ряд — разные вещи.',
        'Случайность относится к механизму выбора: при простом случайном отборе любой набор нужного размера равновозможен. Первые удобные или только подходящие по размеру объекты не образуют случайную выборку лишь потому, что измерения различаются.',
        'Абсолютные частоты — неотрицательные целые, их сумма N. Относительные частоты r=f/N лежат в [0;1] и суммируются в 1. Проверяй каждое ограничение отдельно: даже верные суммы не гарантируют верность строк или соответствие исходным наблюдениям.',
        'Полигон частот соединяет точки (вариант;частота) отрезками в порядке числовых значений. Моды — ВСЕ варианты с максимальной частотой. Соединение не создаёт новых наблюдений в промежутках; частоты не являются накопленными суммами.',
        'У гистограммы абсолютных частот площадь столбца равна частоте: f=h·ширина. При неравных ширинах наибольшая высота означает наибольшую плотность, а не обязательно наибольшую частоту. Для объёма суммируй площади, для доли дели нужную сумму площадей на общий объём.',
        'Для собственных неперсональных наблюдений опиши измеряемую величину с единицами, выбор объектов и одинаковый метод. Сохрани исходный список, затем сам введи таблицу всех разных значений. Согласованность можно проверить автоматически; реальный факт измерений только из чисел установить нельзя.')
EXAMPLES=(('Для всех 200 упаковок партии хотят знать число слоёв; случайно выбраны 6, данные 2,1,2,3,1,2.',
           'Генеральная совокупность — все 200 упаковок, выборка — шесть выбранных упаковок; варианты 1,2,3.',
           'Вариационный ряд 1,1,2,2,2,3. Частоты 2,3,1 и доли 1/3,1/2,1/6; обе суммы согласованы.',
           'Замена частот на3,2,1 сохраняет сумму6, но нарушает соответствие наблюдениям. Даже правильная сумма не подтверждает таблицу.'),
          ('Гистограмма: [0;1) имеет высоту4, [1;4] — высоту2.',
           'Ширины1 и3. Частоты — площади4 и6, всего10 наблюдений.',
           'Самый высокий первый столбец имеет меньшую частоту; во втором60% наблюдений.',
           'Разность частот второго и первого 6−4=2 обосновывает сравнение. Сумма высот 6 не равна объёму и не должна ему равняться.'),
          ('Собственные измерения длин безымянных отрезков в см: 1,2,1,3,2,1.',
           'План: последовательно измерить шесть заранее выбранных отрезков одной линейкой; исходный список сохраняется.',
           'Таблица: 1→3→1/2; 2→2→1/3; 3→1→1/6. N=6, сумма частот 6, сумма долей 1.',
           'Это образец оформления. Числовой валидатор подтвердит согласованность, но не докажет, что автор действительно измерил отрезки.'))

def add(identifier,grade,title,families,evidence):
    body=material('Читай статистические представления, проверяй все ограничения и отделяй выводы от предположений.',THEORY,EXAMPLES,
                  (('Удаляю повторы из вариационного ряда.','Повторы сохраняются; без них получится только набор вариантов.'),('Верная сумма гарантирует правильную таблицу.','Могут быть перепутаны строки, отрицательные или дробные частоты.'),('Сравниваю разные интервалы по высотам.','Для частот нужны площади.')),
                  (('Что проверяет сумма относительных частот?','Она равна1, но нужно также проверить каждую строку r=f/N.'),('Соединяющая линия полигона означает новые варианты?','Нет.'),('Доказывает ли согласованность факт сбора?','Нет; она подтверждает только отношения между введёнными числами.')))
    TOPICS.append({'id':identifier,'grade':grade,'section':'Статистическое исследование','title':title,'description':body['intro'],'formula':r'$r_i=f_i/N,\quad f_i=h_i\Delta x_i$','lesson':body,'order':380+len(TOPICS),'sat':'','satReady':False,'prerequisites':['g7-statistical-plots']})
    FAMILIES[identifier]=families;LEVELS_BY_TOPIC[identifier]=tuple('hard' for _ in families)
    for code,status,text in evidence:GOAL_EVIDENCE.append({'subject':'algebra','code':code,'topic':identifier,'status':status,'evidence':text})

add('g7-statistical-reasoning',7,'Выборка, противоречия и анализ частот',(classify_sample,repair_frequency_table,analyze_table,analyze_polygon),
    [('7.3.3.1','F','Раздельно выделяются генеральная совокупность и выборка объектов, оценивается случайность отбора, вводятся все варианты и полный вариационный ряд с повторами.'),
     ('7.3.3.5','F','Обнаруживаются ВСЕ нарушения знака, целочисленности, обеих сумм, границ долей, связи r=f/N и соответствия исходным данным; исправляется вся таблица.'),
     ('7.3.3.7','F','Чтение исходной таблицы и настоящего полигона: полный объём, все моды, группы/доли, сравнение с численным основанием; исключается интерполяция как выдуманные наблюдения.')])
add('g8-statistical-reading',8,'Чтение таблиц, полигонов и неравных гистограмм',(advanced_table,advanced_polygon,repair_histogram,analyze_histogram),
    [('8.3.3.4','F','Таблица, настоящий полигон и гистограмма с неравными ширинами являются условием. Считываются плотности/ширины, вычисляются частоты и доли, различаются все максимальные плотности и частоты, сравнение подкрепляется разностью; исправляются все неверные столбцы.')])
add('g7-own-observations',7,'Собственные наблюдения и полная таблица',(collect_own,),
    [('7.3.3.3','F','Ученик выбирает неперсональную величину, описывает способ получения, вводит собственные наблюдения и всю частотную таблицу. Точно проверяются объём, допустимые значения, все варианты, абсолютные частоты и доли относительно собственного набора. Независимые проверки и сдача своей таблицы через интерфейс пройдены. Проверка подтверждает математическую согласованность, а не факт проведения измерений.')])
