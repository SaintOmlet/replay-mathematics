"""School-lemma certificates for deriving trig formulas, with authored steps.

Each rule has a fixed mathematical premise and an exact instantiated result.
Intermediate expressions, their allowed arguments, rule grounds and the final
complete equation are all mandatory. No final-equation-only proof is accepted.
"""
import json
from . import trig_identities as T
from .grading import AnswerError

MAX_LENGTH=4096
RULES={
 'chord_coordinates':'Формула расстояния по координатам и sin²+cos²=1',
 'chord_rotation':'Одинаковый поворот обеих точек сохраняет расстояние',
 'equal_chords':'Приравнять два квадрата одной хорды и разделить на 2',
 'cos_difference_substitution':'Подстановка в уже выведенную формулу cos(A−B)',
 'sine_addition_substitution':'Подстановка в уже выведенную формулу sin(A+B)',
 'parity':'Чётность cos и нечётность sin',
 'complements':'Координаты четвертьоборота: cos(π/2−A)=sinA, sin(π/2−A)=cosA',
 'double_substitution':'В формуле суммы положить B=A',
 'collect':'Собрать равные произведения; использовать sin²+cos²=1 при необходимости',
 'half_substitution':'В формуле двойного угла заменить аргумент на A/2',
 'isolate_square':'Перенести слагаемые и разделить на ненулевое число 2',
 'sine_cosine_addition':'Применить уже выведенные формулы sin/cos суммы или разности',
 'nonzero_division':'Разделить числитель и знаменатель на указанный ненулевой sin/cos-продукт',
 'addition':'Формулы sin/cos суммы с подстановкой четвертьоборота',
 'quarter_parity':'Табличные sin/cos четвертьоборота и чётность/нечётность',
 'substitution_chain':'Подставить полученные промежуточные равенства',
 'trials':'Проверить формулу на нескольких числах',
}


def fail(message='Не удалось прочитать шаги вывода тригонометрической формулы.'):raise AnswerError(message)


def plan(proof):
    """Instantiate a small proof rule system from public problem parameters."""
    if not isinstance(proof,dict):fail()
    mode=proof.get('mode');a=proof.get('a');b=proof.get('b');fn=proof.get('function','sin');sign=proof.get('sign',1)
    if not isinstance(a,str) or len(a)>64:fail('Не задан аргумент A.')
    T.argument(T.syntax(a))
    if mode in ('chord','addition','quotient'):
        if not isinstance(b,str) or len(b)>64:fail('Не задан аргумент B.')
        T.argument(T.syntax(b))
    if type(sign)!=int or sign not in (-1,1):fail('Неизвестный знак суммы.')
    rows=[]
    def expr(key,label,target,args,*,functions=('sin','cos'),expand=False,required=()):
        rows.append(({'key':key,'kind':'expression','label':label,'allowedArguments':list(args),'allowedFunctions':list(functions),'expandedTrig':expand,'requiredAtoms':list(required)},target))
    def equation(key,label,left,right,args,functions=('sin','cos'),expand=False):
        rows.append(({'key':key,'kind':'equation','label':label,'allowedArguments':list(args),'allowedFunctions':list(functions),'expandedTrig':expand},left+'='+right))
    def reason(key,rule):
        options=[{'value':value,'label':text} for value,text in RULES.items()]
        rows.append(({'key':key,'kind':'choice','label':'Основание перехода','options':options},rule))
    assumptions='all'
    if mode=='chord':
        difference=f'({a})-({b})';source=f'cos({difference})'
        first=f'2-2*cos({a})*cos({b})-2*sin({a})*sin({b})';second=f'2-2*cos({difference})'
        expr('chord','Раскрой |P(A)−P(B)|² по координатам и убери квадраты sin/cos',first,[a,b],expand=True);reason('rule1','chord_coordinates')
        expr('rotatedChord','Та же хорда после поворота обеих точек на −B, упрости её квадрат',second,[difference],functions=('cos',),expand=True);reason('rule2','chord_rotation')
        target=f'cos({a})*cos({b})+sin({a})*sin({b})'
        equation('formula','Полное выведенное равенство для cos(A−B)',source,target,[a,b],expand=True);reason('rule3','equal_chords')
    elif mode=='addition':
        if fn=='cos':
            combined=f'({a})+({b})';source=f'cos({combined})';negative=f'-({b})'
            first=f'cos({a})*cos({negative})+sin({a})*sin({negative})';target=f'cos({a})*cos({b})-sin({a})*sin({b})'
            expr('substitution','Правая часть cos(A−(−B)) после подстановки в cos разности',first,[a,negative],expand=True)
            reason('rule1','cos_difference_substitution');rule='parity'
        elif fn=='sin' and sign==1:
            combined=f'({a})+({b})';source=f'sin({combined})';complement=f'pi/2-({a})'
            first=f'cos({complement})*cos({b})+sin({complement})*sin({b})';target=f'sin({a})*cos({b})+cos({a})*sin({b})'
            expr('substitution','Правая часть cos((π/2−A)−B) по cos разности',first,[complement,b],expand=True)
            reason('rule1','cos_difference_substitution');rule='complements'
        elif fn=='sin':
            combined=f'({a})-({b})';source=f'sin({combined})';negative=f'-({b})'
            first=f'sin({a})*cos({negative})+cos({a})*sin({negative})';target=f'sin({a})*cos({b})-cos({a})*sin({b})'
            expr('substitution','Правая часть sin(A+(−B)) по sin суммы',first,[a,negative],expand=True)
            reason('rule1','sine_addition_substitution');rule='parity'
        else:fail('Неизвестный вывод формулы суммы.')
        expr('simplified','Устрани отрицательный или дополнительный аргумент',target,[a,b],expand=True);reason('rule2',rule)
        equation('formula','Полное равенство с исходной функцией слева',source,target,[a,b],expand=True);reason('rule3','substitution_chain')
    elif mode=='double':
        if fn not in ('sin','cos'):fail('Здесь выводится sin/cos двойного угла.')
        source=f'{fn}(2*({a}))'
        first=f'sin({a})*cos({a})+cos({a})*sin({a})' if fn=='sin' else f'cos({a})^2-sin({a})^2'
        target=f'2*sin({a})*cos({a})' if fn=='sin' else f'1-2*sin({a})^2'
        expr('substitution','Правая часть формулы суммы при B=A',first,[a]);reason('rule1','double_substitution')
        expr('simplified','Собери произведения; для cos примени основное тождество',target,[a]);reason('rule2','collect')
        equation('formula','Полная формула двойного угла',source,target,[a]);reason('rule3','substitution_chain')
    elif mode=='half':
        if fn not in ('sin','cos'):fail('Здесь выводится квадрат sin/cos половинного угла.')
        half=f'({a})/2';source=f'{fn}({half})^2'
        right=f'1-2*sin({half})^2' if fn=='sin' else f'2*cos({half})^2-1';target=f'(1-cos({a}))/2' if fn=='sin' else f'(1+cos({a}))/2'
        equation('substitution','Формула cos двойного угла после замены аргумента на A/2',f'cos({a})',right,[half]);reason('rule1','half_substitution')
        expr('isolated','Изолированное значение квадрата функции половинного угла',target,[a]);reason('rule2','isolate_square')
        equation('formula','Полное равенство для квадрата половинной функции',source,target,[a]);reason('rule3','substitution_chain')
    elif mode=='quotient':
        if fn not in ('tan','cot'):fail('Здесь выводится tan/cot суммы.')
        combined=f'({a})+({sign})*({b})';source=f'{fn}({combined})'
        sine=f'sin({a})*cos({b})+({sign})*cos({a})*sin({b})';cosine=f'cos({a})*cos({b})-({sign})*sin({a})*sin({b})'
        first,second=(sine,cosine) if fn=='tan' else (cosine,sine)
        target=f'(tan({a})+({sign})*tan({b}))/(1-({sign})*tan({a})*tan({b}))' if fn=='tan' else f'(cot({a})*cot({b})-({sign}))/(cot({b})+({sign})*cot({a}))'
        pole='cos' if fn=='tan' else 'sin';assumptions=f'{pole}({a})!=0;{pole}({b})!=0'
        expr('numerator','Раскрой числитель определения sin/cos либо cos/sin',first,[a,b],expand=True)
        expr('denominator','Раскрой знаменатель определения',second,[a,b],expand=True);reason('rule1','sine_cosine_addition')
        expr('normalized','Раздели обе части дроби на ненулевой cos(A)cos(B) или sin(A)sin(B)',target,[a,b],functions=(fn,));reason('rule2','nonzero_division')
        equation('formula','Полная выведенная формула tan/cot',source,target,[a,b],functions=(fn,));reason('rule3','substitution_chain')
    elif mode=='reduction':
        quarter=proof.get('quarter')
        if type(quarter)!=int or not 0<=quarter<=12 or fn not in ('sin','cos','tan','cot'):fail('Неизвестный четвертьоборот.')
        phase=f'{quarter}*pi/2';signed=f'({sign})*({a})';shift=f'{phase}+{signed}';source=f'{fn}({shift})'
        first=f'sin({phase})*cos({signed})+cos({phase})*sin({signed})';second=f'cos({phase})*cos({signed})-sin({phase})*sin({signed})'
        c,s=(1,0,-1,0)[quarter%4],(0,1,0,-1)[quarter%4]
        reduced_s=f'({sign*c})*sin({a})' if c else f'({s})*cos({a})'
        reduced_c=f'({c})*cos({a})' if c else f'({-sign*s})*sin({a})'
        expr('sineShift','Разложи sin четвертьоборота плюс подписанный A',first,[phase,signed],required=(f'sin({phase})',f'cos({phase})'))
        expr('cosineShift','Разложи cos четвертьоборота плюс подписанный A',second,[phase,signed],required=(f'sin({phase})',f'cos({phase})'));reason('rule1','addition')
        expr('reducedSine','Подставь табличные значения и устрани знак аргумента у sin',reduced_s,[a])
        expr('reducedCosine','Подставь табличные значения и устрани знак аргумента у cos',reduced_c,[a]);reason('rule2','quarter_parity')
        target=reduced_s if fn=='sin' else reduced_c if fn=='cos' else f'({reduced_s})/({reduced_c})' if fn=='tan' else f'({reduced_c})/({reduced_s})'
        equation('formula','Полная формула приведения исходной функции',source,target,[a],functions=('sin','cos','tan','cot'));reason('rule3','substitution_chain')
    else:fail('Неизвестный школьный вывод.')
    inherited=T.parse(source).excluded|T.parse_restrictions(assumptions)
    # A human-readable representation is supplied by the curriculum, but the
    # actual domain is recomputed from the public source and assumptions.
    rows.append(({'key':'restrictions','kind':'restrictions','label':'ВСЕ исходные ограничения; если их нет — all'},None))
    return source,assumptions,inherited,rows


def same(a,b):
    budget=T.Budget();return T.pmul(a.numerator,b.denominator,budget)==T.pmul(b.numerator,a.denominator,budget)


def difference(a,b):
    budget=T.Budget()
    return T.Value(T.padd(T.pmul(a.numerator,b.denominator,budget),T.pneg(T.pmul(b.numerator,a.denominator,budget)),budget),T.pmul(a.denominator,b.denominator,budget),a.excluded|b.excluded,T.Node('number',value=0))


def signature(node):
    power=1
    if node.kind=='^':
        power=T.constant(node.children[1]).as_fraction();node=node.children[0]
    if node.kind!='function' or node.value not in ('sin','cos','tan','cot'):return None
    return node.value,T.argument(node.children[0]),power


def check_form(value,field):
    nodes=T._trig_nodes(value.node);arguments={T.argument(T.syntax(a)) for a in field.get('allowedArguments',[])}
    if any(n.value not in field.get('allowedFunctions',[]) or T.argument(n.children[0]) not in arguments for n in nodes):return False
    found={(n.value,T.argument(n.children[0])) for n in nodes}
    if any((T.syntax(a).value,T.argument(T.syntax(a).children[0])) not in found for a in field.get('requiredAtoms',[])):return False
    if field.get('expandedTrig'):
        def factor(node):
            if not T._trig_nodes(node):T.constant(node);return True
            if node.kind=='function':return True
            if node.kind in ('neg','pos'):return factor(node.children[0])
            if node.kind=='*':return all(factor(c) for c in node.children)
            if node.kind=='/' and not T._trig_nodes(node.children[1]):return factor(node.children[0])
            return False
        def terms(node):return terms(node.children[0])+terms(node.children[1]) if node.kind in ('+','-') else [node]
        return all(factor(n) for n in terms(value.node))
    return True


def decode(raw,response):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_LENGTH:fail('Заполни все шаги вывода; общий предел 4096 знаков.')
    source,assumptions,inherited,rows=plan(response.get('proof'));fields=[f for f,_ in rows]
    if response.get('source')!=source or response.get('assumptions','all')!=assumptions:fail('Исходная формула или условия не согласованы с правилом вывода.')
    try:text=json.loads(raw,object_pairs_hook=T._unique)
    except (ValueError,RecursionError):fail()
    if not isinstance(text,dict) or set(text)!={f['key'] for f in fields} or any(not isinstance(v,str) or not v.strip() or len(v)>384 for v in text.values()):fail('Нужны все текстовые шаги без лишних полей; каждый до 384 знаков.')
    parsed={}
    for field,_ in rows:
        key=field['key'];value=text[key]
        if field['kind']=='choice':
            if value not in RULES:fail('Выбери предусмотренное основание перехода.')
            parsed[key]=value
        elif field['kind']=='restrictions':parsed[key]=T.parse_restrictions(value)
        elif field['kind']=='equation':
            if value.count('=')!=1:fail('В поле равенства нужны обе части и один знак =.')
            left,right=value.split('=');parsed[key]=(T.parse(left),T.parse(right))
        else:parsed[key]=T.parse(value)
    return text,parsed,rows,inherited


def matches(raw,response,target=None):
    if raw is None:return False
    _,actual,rows,inherited=decode(raw,response)
    for field,wanted in rows:
        key=field['key'];value=actual[key]
        if field['kind']=='choice':
            if value!=wanted:return False
        elif field['kind']=='restrictions':
            if not T.domain_equal(value,inherited):return False
        elif field['kind']=='equation':
            left,right=value;wl,wr=wanted.split('=');expected_left,expected_right=T.parse(wl),T.parse(wr)
            if signature(left.node)!=signature(expected_left.node) or not same(left,expected_left) or not same(right,expected_right) or not check_form(right,field):return False
            if not T.domain_subset(left.excluded|right.excluded,inherited):return False
        else:
            if not same(value,T.parse(wanted)) or not check_form(value,field) or not T.domain_subset(value.excluded,inherited):return False
    # Explicit dependence on authored intermediates. The final statement's
    # right side must equal the result actually written in the preceding step.
    mode=response['proof']['mode'];final_left,final_right=actual['formula']
    if mode=='chord':
        derived=difference(actual['chord'],actual['rotatedChord'])
        final=difference(final_left,final_right);budget=T.Budget()
        twice_final=T.Value(T.pmul(final.numerator,{T.ZERO:(T.exact.rational(2),T.exact.rational(0))},budget),final.denominator,final.excluded,final.node)
        return same(derived,twice_final)
    if mode in ('addition','double'):return same(final_right,actual['simplified'])
    if mode=='half':return same(final_right,actual['isolated'])
    if mode=='quotient':
        numerator,denominator=actual['numerator'],actual['denominator'];budget=T.Budget()
        quotient=T.Value(T.pmul(numerator.numerator,denominator.denominator,budget),T.pmul(numerator.denominator,denominator.numerator,budget),inherited,T.Node('number',value=0))
        return same(quotient,actual['normalized']) and same(final_right,actual['normalized'])
    sine,cosine=actual['reducedSine'],actual['reducedCosine'];fn=response['proof']['function']
    if fn in ('sin','cos'):return same(final_right,sine if fn=='sin' else cosine)
    numerator,denominator=(sine,cosine) if fn=='tan' else (cosine,sine);budget=T.Budget()
    quotient=T.Value(T.pmul(numerator.numerator,denominator.denominator,budget),T.pmul(numerator.denominator,denominator.numerator,budget),inherited,T.Node('number',value=0))
    return same(final_right,quotient)


def describe(raw,response):
    if raw is None:return '—'
    try:
        text,_,rows,_=decode(raw,response)
        return '; '.join(field['label']+': '+(RULES[text[field['key']]] if field['kind']=='choice' else text[field['key']]) for field,_ in rows)
    except (AnswerError,ValueError,TypeError,KeyError):return '—'
