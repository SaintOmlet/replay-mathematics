"""Exact periodic domains, signs and monotonicity for transformed trig functions.

All angle coordinates in answers are rational coefficients of pi. Periodic
sets are compared as sets on a full period, so shifted representatives work.
"""
from fractions import Fraction as Q
import json
import math
from .curriculum_extensions import material
from .function_answers import _fields,_decode
from .grading import AnswerError,parse_number
from . import solution_sets as sets

TOPIC_ID='g9-exact-periodic-trig-properties';LEGACY_LESSONS={}
PERIODIC=('positive','negative','increasing','decreasing')


def canonical(intervals,period):
    if not 0<period<=100:raise AnswerError('Период должен быть положительным и не больше 100π.')
    full=((Q(0),period,True,False),);result=[]
    for left,right,cl,cr in intervals:
        if not math.isfinite(left) or not math.isfinite(right):
            if left==sets.NEGATIVE_INFINITY and right==sets.POSITIVE_INFINITY:return full
            raise AnswerError('Для периодических областей введи конечные промежутки одного повторения, ∅ или R.')
        if not -10000<=left<=right<=10000:raise AnswerError('Границы промежутков должны быть по модулю не больше 10000.')
        width=right-left
        if width>period or width==period and (cl or cr):return full
        for k in range(left//period,right//period+1):
            part=sets.intersect(((left,right,cl,cr),),((k*period,(k+1)*period,True,False),))
            result.extend((a-k*period,b-k*period,c,d) for a,b,c,d in part)
    return sets.normalize(result)


def expected(response):
    given=response['given'];fn=given['function'];a=Q(given['a']);b=Q(given['b']);c=Q(given['phase'])
    if not a or not b:raise AnswerError('В этом задании оба множителя должны быть ненулевыми.')
    native=Q(2 if fn in ('sin','cos') else 1);period=native/abs(b);half=native/2
    def lift(interval):
        if interval is None:return ()
        l,r,cl,cr=interval
        return (((l-c)/b,(r-c)/b,cl,cr),) if b>0 else (((r-c)/b,(l-c)/b,cr,cl),)
    positive={'sin':(Q(0),Q(1)),'cos':(Q(-1,2),Q(1,2)),'tan':(Q(0),Q(1,2)),'cot':(Q(0),Q(1,2))}[fn]
    shift=half if a<0 else Q(0)
    l,r=positive;pos=lift((l+shift,r+shift,False,False));neg=lift((l+shift+half,r+shift+half,False,False))
    slope=a*b
    if fn=='sin':
        inc=lift((Q(-1,2),Q(1,2),True,True) if slope>0 else (Q(1,2),Q(3,2),True,True));dec=lift((Q(1,2),Q(3,2),True,True) if slope>0 else (Q(-1,2),Q(1,2),True,True))
        parity='odd' if c%1==0 else 'even' if c%1==Q(1,2) else 'neither'
    elif fn=='cos':
        inc=lift((Q(-1),Q(0),True,True) if slope>0 else (Q(0),Q(1),True,True));dec=lift((Q(0),Q(1),True,True) if slope>0 else (Q(-1),Q(0),True,True))
        parity='even' if c%1==0 else 'odd' if c%1==Q(1,2) else 'neither'
    else:
        branch=lift((Q(-1,2),Q(1,2),False,False) if fn=='tan' else (Q(0),Q(1),False,False))
        grows=slope>0 if fn=='tan' else slope<0;inc=branch if grows else ();dec=() if grows else branch
        parity='odd' if (2*c).denominator==1 else 'neither'
    zero_step=1/abs(b);zero_arg=Q(1,2) if fn in ('cos','cot') else Q(0)
    result={'period':period,'parity':parity,'domain':'all' if fn in ('sin','cos') else 'excluded',
            'range':((Q(-abs(a)),Q(abs(a)),True,True),) if fn in ('sin','cos') else ((sets.NEGATIVE_INFINITY,sets.POSITIVE_INFINITY,False,False),),
            'positive':pos,'negative':neg,'increasing':inc,'decreasing':dec,
            'zeroPhase':((zero_arg-c)/b)%zero_step,'zeroStep':zero_step,'polePhase':None,'poleStep':None}
    if fn in ('tan','cot'):
        pole_arg=Q(1,2) if fn=='tan' else Q(0);result.update(polePhase=((pole_arg-c)/b)%zero_step,poleStep=zero_step)
    return result


def parse(raw,response):
    values=_decode(raw,_fields(response));result={}
    for field in response['fields']:
        key=field['key'];text=values[key].strip()
        if field['kind']=='choice':
            if text not in {o['value'] for o in field['options']}:raise AnswerError('Выбери один из заданных вариантов.')
            result[key]=text
        elif field['kind']=='interval_set':result[key]=sets.parse_intervals(text)
        else:
            result[key]=None if text=='∅' else parse_number(text)
            if result[key] is None and text!='∅':raise AnswerError('Заполни числовое поле или введи ∅.')
    return result


def matches(raw,response,target=None):
    if raw is None:return False
    value=parse(raw,response);goal=expected(response);period=goal['period']
    # Validate every submitted periodic set before comparing earlier fields.
    # A wrong period must not hide an unsupported half-line or huge endpoint.
    periodic={key:canonical(value[key],period) for key in PERIODIC}
    for key in ('period','parity','domain','range','zeroStep','poleStep'):
        if value[key]!=goal[key]:return False
    for key,step in (('zeroPhase','zeroStep'),('polePhase','poleStep')):
        if goal[key] is None:
            if value[key] is not None:return False
        elif value[key] is None or (value[key]-goal[key])%goal[step]:return False
    return all(periodic[key]==canonical(goal[key],period) for key in PERIODIC)


def describe(raw,response):
    try:
        value=parse(raw,response);parts=[]
        for field in response['fields']:
            key=field['key'];v=value[key]
            text=next(o['label'] for o in field['options'] if o['value']==v) if field['kind']=='choice' else sets.format_intervals(v) if field['kind']=='interval_set' else '∅' if v is None else str(v)
            parts.append(field['label']+': '+text)
        return '; '.join(parts)
    except (AnswerError,TypeError,ValueError,KeyError):return '—'


def make(i,j,fn):
    variant=10*i+j;a=(-1 if i%2 else 1)*(i%3+1);b=(-1 if j%2 else 1)*(j%3+1);phase=Q(variant-50,12)
    fields=[{'key':'period','kind':'number','label':'Наименьший положительный период: коэффициент при π'},
            {'key':'parity','kind':'choice','label':'Чётность всей функции','options':[{'value':v,'label':t} for v,t in (('even','Чётная'),('odd','Нечётная'),('neither','Ни чётная, ни нечётная'))]},
            {'key':'domain','kind':'choice','label':'Область определения','options':[{'value':'all','label':'Все действительные x'},{'value':'excluded','label':'Все действительные, кроме периодических полюсов'}]},
            {'key':'polePhase','kind':'number','label':'Полюса: начальная фаза p в x=(p+hk)π, либо ∅'},
            {'key':'poleStep','kind':'number','label':'Полюса: минимальный положительный шаг h, либо ∅'},
            {'key':'range','kind':'interval_set','label':'Множество значений: обычные числа, не углы'}]
    fields += [{'key':key,'kind':'interval_set','label':label+' (границы в единицах π; повторение через T)'} for key,label in (
        ('positive','Все промежутки f(x)>0'),('negative','Все промежутки f(x)<0'),('increasing','Максимальные промежутки возрастания'),('decreasing','Максимальные промежутки убывания'))]
    fields += [{'key':'zeroPhase','kind':'number','label':'Нули: начальная фаза z в x=(z+dk)π'}, {'key':'zeroStep','kind':'number','label':'Нули: минимальный положительный шаг d'}]
    response={'kind':'trig_properties','given':{'function':fn,'a':str(a),'b':str(b),'phase':str(phase)},'fields':fields}
    values=expected(response);answer={key:sets.format_intervals(value) if key in PERIODIC+('range',) else '∅' if value is None else str(value) for key,value in values.items()}
    return {'ru':f'Полностью исследуй f(x)={a}·{fn}({b}x+({phase})π). Все угловые границы, периоды и фазы вводи коэффициентами при π: вместо π/2 пиши 1/2. '
                  'Для каждого множества знаков и монотонности запиши промежутки одного повторения: ко ВСЕМ его точкам прибавляется kT, k — любое целое, T — твой наименьший период. '
                  'Можно сдвинуть запись на целые периоды. Для непрерывных sin/cos включай допустимые концы максимальных промежутков монотонности; полюса никогда не включай. '
                  'Пустое множество: ∅. Полюса и нули запиши одной начальной фазой и МИНИМАЛЬНЫМ положительным шагом; отрицательная фаза допустима. Множество значений вводится обычными числами.',
            'en':f'Trig properties {fn}', 'answer':json.dumps(answer,ensure_ascii=False),'response':response,
            'hints':['Сначала исследуй аргумент u=bx+cπ. Его направление при b<0 меняется, а отрицательный внешний множитель меняет знаки и монотонность.',
                     'Период определяется |b|, полюса и нули — уравнением аргумента. Сдвиг может изменить чётность, хотя период сохранится.'],
            'solution':[f'Наименьший период T=({values["period"]})π; он положителен независимо от знака b.',
                        'Полюса: '+('нет' if values['polePhase'] is None else f'x=({values["polePhase"]}+({values["poleStep"]})k)π')+'; нули '+f'x=({values["zeroPhase"]}+({values["zeroStep"]})k)π.',
                        'Интервалы получаются из стандартных заменой x=(u−cπ)/b; при b<0 концы меняются местами. Внешний множитель a определяет знаки и направление изменения.',
                        'Положительные: '+answer['positive']+'; отрицательные: '+answer['negative']+'; возрастающая: '+answer['increasing']+'; убывающая: '+answer['decreasing']+'. Все угловые границы — коэффициенты π; множества повторяются через T.',
                        'Чётность: '+{'even':'чётная','odd':'нечётная','neither':'ни чётная, ни нечётная'}[answer['parity']]+'; множество значений '+answer['range']+'. Область и интервалы знаков включают разные множества: нули входят в область, но не в строгие знаки.']}


def sine(i,j):return make(i,j,'sin')
def cosine(i,j):return make(i,j,'cos')
def tangent(i,j):return make(i,j,'tan')
def cotangent(i,j):return make(i,j,'cot')

BODY=material('Самостоятельно запиши полные периодические множества: область, полюса, нули, знаки и монотонность.',
 ('У sin/cos область R и значения [−1;1], период 2π. У tan область исключает π/2+πk; у cot исключается πk. Их значения R, период π. Здесь k всегда любое целое.',
  'Для f(x)=a·g(bx+cπ), a,b≠0: период T=T₀/|b|. Если g=sin/cos, значения [−|a|;|a|]. У tan/cot значения R. Полюса находятся из исходного аргумента, не из номера четверти.',
  'sin положителен при 0<u<π, cos при −π/2<u<π/2, tan/cot при 0<u<π/2; множества периодически повторяются. Отрицательный a меняет положительные и отрицательные области местами.',
  'sin возрастает на [−π/2;π/2], cos на [−π;0], с повторением через 2π. На соседних полупериодах они убывают. Допустимые конечные точки включены в максимальные промежутки; это не строгие области знака.',
  'tan возрастает на каждой ветви(−π/2+πk;π/2+πk), cot убывает на(πk;π+πk). Отрицательное ab меняет направление монотонности; полюса исключаются при любом внешнем знаке.',
  'Чётность требует симметричной области и сравнения f(−x) с f(x). Сдвинутый sin может стать чётным, а cos нечётным. Произвольный сдвиг обычно не даёт ни одного свойства; чётность исходной функции нельзя переносить автоматически.',
  'Запись интервалов в редакторе означает всю их периодическую копию: ко всем точкам прибавляется kT. Фазы полюсов и нулей задаются через собственный минимальный шаг; фазу можно сдвигать на этот шаг. Все углы вводятся как коэффициенты при π; значения функции — обычные числа.'),
 (('f(x)=−2sin(2x).','T=π, D=R, E=[−2;2]. Нули x=πk/2.',
   'Функция нечётна; положительна при π/2<x<πс повторением черезπ. Отрицательна при 0<x<π/2.',
   'Возрастает на [π/4;3π/4], убывает на [−π/4;π/4], с тем же повторением. Действуют оба множителя a и b.'),
  ('f(x)=tan(−2x+π/4).','T=π/2. Полюса x=−π/8+πk/2, нули x=π/8+πk/2.',
   'На каждой ветви убывает, возрастающих промежутков нет. Сдвиг π/4 делает функцию ни чётной, ни нечётной.',
   'Множество значений R. Границы ветвей открытые, отрицательный b не делает период отрицательным.'),
  ('f(x)=cos(x+π/2).','По формуле это−sinx, поэтому функция нечётная.',
   'D=R,E=[−1;1],T=2π; нули x=πk.','Области знаков и монотонность меняются относительноsinx из-за знака−.')),
 (('Задаю отрицательный период.','Наименьший период положителен.'),('Пишу только один полюс.','Нужна вся прогрессияp+hk.'),('Оставляю исходную чётность после сдвига.','Проверьf(−x)и область определения.'),('Включаю полюс в ветвь.','Функция в нём не определена.')),
 (('Период tan(3x)?','π/3.'),('Для знаков включаются нули?','Нет, проверяется строго f>0 или f<0.'),('Почему фазы p и p+h равносильны?','Они задают одну прогрессию при всех целых k.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Тригонометрические множества и свойства','title':'Все периодические свойства без готового описания','description':BODY['intro'],'formula':'','lesson':BODY,'order':515,'sat':'','satReady':False,'prerequisites':['g9-authored-unit-circle']}]
FAMILIES={TOPIC_ID:(sine,cosine,tangent,cotangent)};LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'algebra','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Для всех 4 функций с положительными/отрицательными a,b и фазой вводятся полная область/периодические полюса, значения, минимальный период, чётность, все периодические знаки/нули/монотонность. Промежутки сравниваются семантически по периоду, сдвинутые фазы и представители принимаются; оси/полюса/концы и оба изменения знака учтены.'} for code in ('9.2.4.5','9.2.4.6')]
