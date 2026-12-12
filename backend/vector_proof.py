"""Bounded exact certificates for universal vector and dot-product proofs.

Vectors have formal real coordinates, never sampled coordinates. Geometry
premises enter only through an explicitly authored polynomial witness. This
small language does not decide arbitrary geometric statements or inequalities.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
import json
import re

from .grading import AnswerError
from .expressions import add as polynomial_add, multiply as polynomial_multiply

MAX_LENGTH=4096;MAX_FIELD=240;ZERO=(0,)*6
TOKEN=re.compile(r'\d+(?:\.\d*)?|\.\d+|[A-Za-z]+|[(),+*/^\-]')
MODES={'commutative','distributive','homogeneity','positive','midline','parallelogram','rectangle','rhombus','isosceles','thales','medians'}


def fail(message='Некорректный сертификат векторного доказательства.'):
    raise AnswerError(message)


def bounded(poly):
    poly={p:Q(c) for p,c in poly.items() if c}
    if len(poly)>128 or any(sum(p)>8 or max(c.numerator.bit_length(),c.denominator.bit_length())>256 for p,c in poly.items()):
        fail('Многочлен слишком сложен: до 128 слагаемых и степени 8.')
    return poly


def pconstant(value):return {} if not value else {ZERO:Q(value)}
def pneg(poly):return {p:-c for p,c in poly.items()}
def padd(a,b):return bounded(polynomial_add(a,b))
def pscale(poly,value):return bounded({p:c*value for p,c in poly.items()})


@dataclass
class Value:
    kind:str
    data:object
    dependent:bool=False


def scalar(poly,dependent=False):return Value('scalar',poly,dependent)
def vector(x,y,dependent=True):return Value('vector',(x,y),dependent)
def iszero(value):return not value.data if value.kind=='scalar' else not any(value.data)
def negate(value):return scalar(pneg(value.data),value.dependent) if value.kind=='scalar' else vector(*(pneg(p) for p in value.data),dependent=value.dependent)


class Parser:
    def __init__(self,raw,context='standard'):
        if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_FIELD:fail('Выражение должно содержать до 240 знаков.')
        source=raw.replace('−','-').replace('·','*').replace('×','*').replace('²','^2').replace('³','^3')
        self.tokens=[];at=0
        while at<len(source):
            if source[at].isspace():at+=1;continue
            found=TOKEN.match(source,at)
            if not found or len(found[0])>24:fail('Разрешены векторы u,v,w, координаты, dot(), числа и + − * / ^.')
            self.tokens.append(found[0]);at=found.end()
        if len(self.tokens)>160:fail('В выражении слишком много знаков.')
        self.at=0;self.depth=0;self.work=30000
        coordinate_names=('p','q','r','s','t','z') if context=='standard' else ('p','q','r','s','k')
        if context not in ('standard','parameter','orthogonal'):fail('Неизвестная система формальных координат.')
        self.environment={}
        for i,name in enumerate(coordinate_names):
            powers=list(ZERO);powers[i]=1;self.environment[name]=scalar({tuple(powers):Q(1)},True)
        coord=lambda name:self.environment[name].data
        self.environment.update(u=vector(coord('p'),coord('q')),v=vector(coord('r'),coord('s')))
        if context=='standard':self.environment['w']=vector(coord('t'),coord('z'))
        if context=='orthogonal':
            self.environment['v']=vector(pneg(self.mul(coord('k'),coord('q'))),self.mul(coord('k'),coord('p')))
            for name in ('r','s'):del self.environment[name]

    def mul(self,a,b):
        self.work-=len(a)*len(b)
        if self.work<0:fail('Слишком много действий в одном выражении.')
        return bounded(polynomial_multiply(a,b))

    def peek(self):return self.tokens[self.at] if self.at<len(self.tokens) else None
    def take(self):
        token=self.peek()
        if token is None:fail('Выражение не закончено.')
        self.at+=1;return token
    def plus(self,a,b):
        dep=a.dependent or b.dependent
        if a.kind!=b.kind:
            if a.kind=='scalar' and iszero(a):a=vector({}, {},a.dependent)
            elif b.kind=='scalar' and iszero(b):b=vector({}, {},b.dependent)
            else:fail('Нельзя складывать число и вектор.')
        return scalar(padd(a.data,b.data),dep) if a.kind=='scalar' else vector(*(padd(x,y) for x,y in zip(a.data,b.data)),dependent=dep)
    def times(self,a,b):
        dep=a.dependent or b.dependent
        if a.kind==b.kind=='vector':fail('Скалярное произведение запиши как dot(u,v).')
        if a.kind==b.kind=='scalar':return scalar(self.mul(a.data,b.data),dep)
        if b.kind=='vector':a,b=b,a
        return vector(*(self.mul(x,b.data) for x in a.data),dependent=dep)
    def divide(self,a,b):
        if b.kind!='scalar' or b.dependent or set(b.data)!={ZERO}:fail('Делить можно только на ненулевую числовую константу, без потери области.')
        divisor=b.data[ZERO]
        return scalar(pscale(a.data,1/divisor),a.dependent) if a.kind=='scalar' else vector(*(pscale(x,1/divisor) for x in a.data),dependent=a.dependent)
    def dot(self,a,b):
        if a.kind!='vector' or b.kind!='vector':fail('В dot() нужны два вектора.')
        return scalar(padd(self.mul(a.data[0],b.data[0]),self.mul(a.data[1],b.data[1])),a.dependent or b.dependent)
    def expression(self):
        value=self.product()
        while self.peek() in ('+','-'):
            sign=self.take();other=self.product();value=self.plus(value,other if sign=='+' else negate(other))
        return value
    def product(self):
        value=self.unary()
        while self.peek() is not None and self.peek() not in ('+','-',')',','):
            operation=self.take() if self.peek() in ('*','/') else '*'
            other=self.unary();value=self.divide(value,other) if operation=='/' else self.times(value,other)
        return value
    def unary(self):
        self.depth+=1
        if self.depth>20:fail('В выражении слишком глубокие скобки или степени.')
        if self.peek() in ('+','-'):
            sign=self.take();value=self.unary();value=value if sign=='+' else negate(value)
        else:
            value=self.atom()
            if self.peek()=='^':
                self.take();exponent=self.unary()
                if value.kind!='scalar' or exponent.kind!='scalar' or exponent.dependent or set(exponent.data)-{ZERO}:fail('Степень допускается только для числа и с постоянным показателем.')
                n=exponent.data.get(ZERO,Q(0))
                if n.denominator!=1 or not -8<=n<=8:fail('Нужна целая степень от −8 до 8.')
                if n<=0 and (value.dependent or not value.data):fail('Неположительная степень переменного выражения теряет область.')
                if n<0:value=self.divide(scalar(pconstant(1)),value);n=-n
                result=scalar(pconstant(1))
                for _ in range(int(n)):result=self.times(result,value)
                value=Value(result.kind,result.data,value.dependent)
        self.depth-=1;return value
    def atom(self):
        token=self.take()
        if token=='(':
            value=self.expression()
            if self.take()!=')':fail('Закрой скобку.')
            return value
        if token=='dot':
            if self.take()!='(':fail('После dot нужна скобка.')
            a=self.expression()
            if self.take()!=',':fail('Раздели векторы в dot() запятой.')
            b=self.expression()
            if self.take()!=')':fail('Закрой dot().')
            return self.dot(a,b)
        if token in self.environment:return self.environment[token]
        if re.fullmatch(r'\d+(?:\.\d*)?|\.\d+',token):return scalar(pconstant(Q(token)))
        fail('Неизвестное обозначение: '+token+'.')


def expression(raw,context='standard'):
    parser=Parser(raw,context);value=parser.expression()
    if parser.peek() is not None:fail('Лишние знаки в выражении.')
    return value


def equal(a,b):
    return (a.kind==b.kind and a.data==b.data) or (iszero(a) and iszero(b))


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:fail('Поле сертификата повторено.')
        result[key]=value
    return result


def context_for(mode):return 'parameter' if mode=='homogeneity' else 'orthogonal' if mode=='rectangle' else 'standard'


def parse(raw,response):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_LENGTH:fail('Заполни сертификат длиной до 4096 знаков.')
    fields=response.get('fields',[]);given=response.get('given',{});mode=given.get('mode')
    if mode not in MODES or not isinstance(fields,list) or not 1<=len(fields)<=12:fail('Неизвестный шаблон векторного доказательства.')
    if any(not isinstance(f,dict) or not isinstance(f.get('key'),str) or not isinstance(f.get('label'),str) or f.get('kind') not in ('expression','choice') for f in fields):fail()
    keys=[f['key'] for f in fields]
    if len(set(keys))!=len(keys):fail('Поля шаблона повторяются.')
    try:text=json.loads(raw,object_pairs_hook=_unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать поля сертификата.')
    if not isinstance(text,dict) or set(text)!=set(keys) or any(not isinstance(v,str) or not v.strip() or len(v)>MAX_FIELD for v in text.values()):fail('Нужны все текстовые поля без лишних; каждое до 240 знаков.')
    result={};context=context_for(mode)
    for field in fields:
        key=field['key'];source=text[key]
        if field['kind']=='choice':
            if source not in {option['value'] for option in field.get('options',[])}:fail('Выбери заданное правило или вывод.')
            result[key]=source
        else:
            value=expression(source,context)
            if field.get('coordinatesOnly') and any(t in ('u','v','w','dot') for t in Parser(source,context).tokens):fail('Здесь раскрой определение через произвольные координаты; готовый dot() не заменяет доказательство свойства.')
            if field.get('valueType') not in ('scalar','vector'):fail('Неизвестный тип выражения.')
            if value.kind!=field['valueType'] and not iszero(value):fail('В поле нужен '+('вектор.' if field['valueType']=='vector' else 'скаляр.'))
            result[key]=value
    return text,result


def expected(response):
    given=response.get('given',{});mode=given.get('mode')
    if mode not in MODES:fail('Неизвестный класс векторного доказательства.')
    a,b=given.get('a'),given.get('b')
    if type(a)!=int or type(b)!=int or not 1<=a<=10 or not 1<=b<=10:fail('Неизвестные множители задачи.')
    A=f'{a}*u';B=f'{b}*v';context=context_for(mode);evaluate=lambda s:expression(s,context)
    reasons={'commutative':'real_commutativity','distributive':'real_distributivity','homogeneity':'real_associativity','positive':'sum_squares','midline':'nonzero_half_multiple','parallelogram':'common_midpoint','rectangle':'nonnegative_lengths','rhombus':'nonzero_dot_zero','isosceles':'nonzero_dot_zero','thales':'nonzero_dot_zero','medians':'same_point'}
    if mode=='commutative':formulas={'left':f'dot({A},{B})','right':f'dot({B},{A})','difference':'0'}
    elif mode=='distributive':formulas={'left':f'dot({A}+{B},w)','right':f'{a}*dot(u,w)+{b}*dot(v,w)','difference':'0'}
    elif mode=='homogeneity':formulas={'left':f'dot(k*{A},{B})','right':f'k*dot({A},{B})','difference':'0'}
    elif mode=='positive':formulas={'square':f'dot({A}+{B},{A}+{B})'}
    elif mode=='midline':formulas={'first':f'{A}/2','second':f'{B}/2','edge':f'({B}-{A})/2','base':f'{B}-{A}','difference':'0*u'}
    elif mode=='parallelogram':formulas={'first':f'{A}+{B}','second':f'{B}-{A}','midpointFirst':f'({A}+{B})/2','midpointSecond':f'{A}+({B}-{A})/2','difference':'0*u'}
    elif mode=='rectangle':formulas={'orthogonality':'dot(u,v)','first':f'{A}+{B}','second':f'{A}-{B}','residual':f'dot({A}+{B},{A}+{B})-dot({A}-{B},{A}-{B})'}
    elif mode in ('rhombus','isosceles','thales'):
        first,second,witness=(f'{A}+{B}',f'{A}-{B}','1') if mode=='rhombus' else (f'({A}+{B})/2',f'{B}-{A}','-1/2') if mode=='isosceles' else (f'{A}-{B}',f'-{A}-{B}','-1')
        formulas={'first':first,'second':second,'residual':f'dot({first},{second})','premise':f'dot({A},{A})-dot({B},{B})','witness':witness}
    else:formulas={'midpointA':f'({A}+{B})/2','midpointB':f'{B}/2','midpointC':f'{A}/2','centroid':f'({A}+{B})/3','onA':f'2/3*({A}+{B})/2','onB':f'{A}+2/3*({B}/2-{A})','onC':f'{B}+2/3*({A}/2-{B})'}
    result={key:evaluate(value) for key,value in formulas.items()}
    result.update(reason=reasons[mode],scope='all')
    if mode=='positive':result['zero']='both_coordinates_zero'
    conclusions={'midline':'parallel_half','parallelogram':'bisect','rectangle':'equal_diagonals','rhombus':'perpendicular','isosceles':'altitude','thales':'right_angle','medians':'medians_concurrent'}
    if mode in conclusions:result['conclusion']=conclusions[mode]
    return result


def matches(raw,response,target=None):
    if raw is None:return False
    _,actual=parse(raw,response);goal=expected(response)
    if set(actual)!=set(goal):fail('Шаблон не содержит всех шагов доказательства.')
    if not all(equal(actual[key],wanted) if isinstance(wanted,Value) else actual[key]==wanted for key,wanted in goal.items()):return False
    # Explicit certificate use of the given norm equality, rather than a
    # numerical zero at an arbitrary sample or an unrecorded hypothesis.
    if response['given']['mode'] in ('rhombus','isosceles','thales'):
        parser=Parser('0');product=parser.times(actual['witness'],actual['premise'])
        return equal(actual['residual'],product)
    return True


def describe(raw,response):
    if raw is None:return '—'
    try:
        text,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(o['label'] for o in f['options'] if o['value']==text[f['key']]) if f['kind']=='choice' else text[f['key']]) for f in response['fields'])
    except (AnswerError,TypeError,KeyError,ValueError):return '—'
