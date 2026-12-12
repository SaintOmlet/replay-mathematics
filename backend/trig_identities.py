"""Bounded exact trigonometric identities and preserved source domains.

Proof uses rational functions of finite Laurent/Fourier polynomials, with
exact multiquadratic complex coefficients. No point sampling proves identity.
Arguments are rational-affine x,y plus multiples of pi/12. Denominator-zero
sets must be products/powers of sin/cos factors, exact single harmonics or
their squares (or nonzero constants). Unknown zero sets are rejected.
"""
import json
import re
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from math import gcd, lcm

from . import exact_radicals as exact
from .grading import AnswerError


MAX_LENGTH=512
MAX_TERMS=128
MAX_WORK=200_000
MAX_RESIDUES=512
FORMS={'any','product','sum','reduced','arguments','polynomial','single_function'}
ZERO=(Q(0),Q(0))
TOKEN=re.compile(r'\d+(?:[.,]\d+)?|[.,]\d+|[A-Za-z]+|[()+*/^+\-]')


def fail(message='Выражение вне поддерживаемого точного тригонометрического языка.'):
    raise AnswerError(message)


@dataclass(frozen=True)
class Node:
    kind:str
    children:tuple=()
    value:object=None


class Parser:
    def __init__(self,raw):
        if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_LENGTH:fail('Введи тригонометрическое выражение длиной до 512 знаков.')
        source=raw.replace('−','-').replace('·','*').replace('×','*').replace('π','pi').replace('²','^2').replace('³','^3')
        self.tokens=[];position=0
        while position<len(source):
            if source[position].isspace():position+=1;continue
            match=TOKEN.match(source,position)
            if match is None:fail('Используй x,y,pi, sin(...),cos(...),tan(...),cot(...),sqrt(...) и обычные знаки операций.')
            token=match[0];position=match.end()
            if token[0].isalpha() and token not in ('x','y','pi','sin','cos','tan','cot','sqrt'):fail('Допустимые имена: x,y,pi,sin,cos,tan,cot,sqrt.')
            if len(token)>32:fail('Одно число слишком длинное.')
            self.tokens.append(token)
            if len(self.tokens)>200:fail('Слишком много операций в выражении.')
        self.position=0;self.depth=0
    def peek(self):return self.tokens[self.position] if self.position<len(self.tokens) else None
    def take(self):
        token=self.peek();self.position+=1;return token
    def expression(self):
        node=self.product()
        while self.peek() in ('+','-'):
            op=self.take();node=Node(op,(node,self.product()))
        return node
    def product(self):
        node=self.unary()
        while self.peek() is not None and self.peek() not in ('+', '-', ')'):
            op=self.take() if self.peek() in ('*','/') else '*'
            node=Node(op,(node,self.unary()))
        return node
    def unary(self):
        self.depth+=1
        if self.depth>24:fail('Слишком много вложенных скобок и степеней.')
        try:
            if self.peek() in ('+','-'):
                op=self.take();return Node('neg' if op=='-' else 'pos',(self.unary(),))
            node=self.atom()
            if self.peek()=='^':self.take();node=Node('^',(node,self.unary()))
            return node
        finally:self.depth-=1
    def atom(self):
        token=self.take()
        if token=='(':
            node=self.expression()
            if self.take()!=')':fail('Закрой скобку.')
            return node
        if token in ('sin','cos','tan','cot','sqrt'):
            if self.take()!='(':fail('Аргумент функции записывай в скобках, например sin(x)^2.')
            node=self.expression()
            if self.take()!=')':fail('Закрой скобку функции.')
            return Node('function',(node,),token)
        if token in ('x','y','pi'):return Node(token)
        if token is None or not(token[0].isdigit() or token[0] in '.,'):fail('После операции нужно число или функция.')
        return Node('number',value=Q(token.replace(',','.')))


def syntax(raw):
    try:
        parser=Parser(raw);node=parser.expression()
        if parser.peek() is not None:fail('Проверь знаки и скобки.')
        return node
    except RecursionError:fail('Слишком глубоко вложенное выражение.')


def constant(node):
    if node.kind=='number':return exact.rational(node.value)
    if node.kind in ('neg','pos'):
        value=constant(node.children[0]);return -value if node.kind=='neg' else value
    if node.kind=='function' and node.value=='sqrt':return exact.sqrt(constant(node.children[0]))
    if node.kind in ('+','-','*','/','^'):
        a,b=map(constant,node.children)
        if node.kind=='+':return a+b
        if node.kind=='-':return a-b
        if node.kind=='*':return a*b
        if node.kind=='/':return a/b
        q=b.as_fraction()
        if q.denominator!=1 or abs(q)>8:fail('Допустимы целые степени от −8 до 8.')
        return a**int(q)
    fail('Здесь требуется точная числовая константа.')


def affine(node):
    # Last coordinate is a rational (non-pi) constant, required to cancel.
    if node.kind=='number':return (Q(0),Q(0),Q(0),node.value)
    if node.kind=='x':return (Q(1),Q(0),Q(0),Q(0))
    if node.kind=='y':return (Q(0),Q(1),Q(0),Q(0))
    if node.kind=='pi':return (Q(0),Q(0),Q(1),Q(0))
    if node.kind in ('neg','pos'):
        value=affine(node.children[0]);return tuple(-v for v in value) if node.kind=='neg' else value
    if node.kind in ('+','-','*','/'):
        a,b=map(affine,node.children)
        if node.kind in ('+','-'):return tuple(x+(y if node.kind=='+' else -y) for x,y in zip(a,b))
        a_scalar=not any(a[:3]);b_scalar=not any(b[:3])
        if node.kind=='*' and (a_scalar or b_scalar):
            scale,argument=(a[3],b) if a_scalar else (b[3],a)
            return tuple(scale*v for v in argument)
        if node.kind=='/' and b_scalar and b[3]:return tuple(v/b[3] for v in a)
    fail('Аргумент должен иметь вид a*x+b*y+c*pi с рациональными коэффициентами, без переменного знаменателя.')


def argument(node):
    a,b,c,d=affine(node)
    if d or any(abs(q)>48 or q.denominator>12 for q in (a,b,c)) or (12*c).denominator!=1:
        fail('Нужны линейные рациональные аргументы x,y и фаза, кратная pi/12; числовой сдвиг без pi не поддерживается.')
    return a,b,c


def cadd(a,b):return a[0]+b[0],a[1]+b[1]
def cneg(a):return -a[0],-a[1]
def cmul(a,b):return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]
def cscale(a,q):return a[0]*q,a[1]*q
def nonzero(a):return bool(a[0]) or bool(a[1])
CZ=(exact.rational(0),exact.rational(0))
CO=(exact.rational(1),exact.rational(0))
ONE={ZERO:CO}


def clean(poly):
    poly={frequency:coefficient for frequency,coefficient in poly.items() if nonzero(coefficient)}
    if len(poly)>MAX_TERMS or any(abs(q)>192 or q.denominator>24 for freq in poly for q in freq):fail('Тригонометрический многочлен слишком велик.')
    return poly


class Budget:
    def __init__(self):self.work=MAX_WORK
    def spend(self,count):
        self.work-=count
        if self.work<0:fail('Слишком много точных операций. Разбей преобразование на шаги.')


def padd(a,b,budget):
    budget.spend(len(a)+len(b));result=dict(a)
    for frequency,coefficient in b.items():result[frequency]=cadd(result.get(frequency,CZ),coefficient)
    return clean(result)


def pneg(a):return {f:cneg(c) for f,c in a.items()}


def pmul(a,b,budget):
    budget.spend(len(a)*len(b));result={}
    for f,c in a.items():
        for g,d in b.items():
            frequency=(f[0]+g[0],f[1]+g[1])
            result[frequency]=cadd(result.get(frequency,CZ),cmul(c,d))
    return clean(result)


def ppow(value,exponent,budget):
    result=ONE
    for _ in range(exponent):result=pmul(result,value,budget)
    return result


def phase(c):
    return _phase_index(int(c*12)%24)


@lru_cache(maxsize=24)
def _phase_index(index):
    # Immutable exact values; the normalized key admits only 24 entries.
    quarter,remainder=divmod(index,6)
    s2,s3=exact.sqrt(2),exact.sqrt(3)
    s6=s2*s3
    table=(exact.rational(0),(s6-s2)/4,exact.rational(Q(1,2)),s2/2,s3/2,(s6+s2)/4,exact.rational(1))
    sine,cosine=table[remainder],table[6-remainder]
    return ((cosine,sine),(-sine,cosine),(-cosine,-sine),(sine,-cosine))[quarter]


def trig_poly(name,arg,budget):
    a,b,c=arg;unit=phase(c)
    first={(a,b):unit};second={(-a,-b):(unit[0],-unit[1])}
    if name=='cos':return {f:cscale(v,Q(1,2)) for f,v in padd(first,second,budget).items()}
    delta=padd(first,pneg(second),budget)
    return {f:cmul(v,(exact.rational(0),exact.rational(Q(-1,2)))) for f,v in delta.items()}


def family(name,arg):
    a,b,c=arg
    if not a and not b:return None
    denominator=lcm(a.denominator,b.denominator)
    first,second=int(a*denominator),int(b*denominator)
    divisor=gcd(abs(first),abs(second));direction=(first//divisor,second//divisor)
    scale=Q(divisor,denominator)
    if next(v for v in direction if v)<0:direction=tuple(-v for v in direction);scale=-scale
    period=abs(1/scale)
    offset=((Q(1,2) if name=='cos' else Q(0))-c)/scale % period
    return direction[0],direction[1],offset,period


@dataclass
class Value:
    numerator:dict
    denominator:dict
    excluded:frozenset
    node:Node


def _nonzero(value,budget):
    if not value.numerator:fail('Знаменатель или основание неположительной степени тождественно равно нулю.')
    if set(value.numerator)=={ZERO}:return frozenset()
    node=value.node
    if node.kind in ('neg','pos'):return _nonzero(compile_node(node.children[0],budget),budget)
    if node.kind=='function' and node.value in ('sin','cos','tan','cot'):
        name={'tan':'sin','cot':'cos'}.get(node.value,node.value)
        item=family(name,argument(node.children[0]));return frozenset((item,)) if item else frozenset()
    if node.kind in ('*','/'):
        first=_nonzero(compile_node(node.children[0],budget),budget)
        return first|(_nonzero(compile_node(node.children[1],budget),budget) if node.kind=='*' else frozenset())
    if node.kind=='^':return _nonzero(compile_node(node.children[0],budget),budget)
    recognized=_harmonic_zeros(value.numerator,budget)
    if recognized is not None:return recognized
    fail('Нули этого знаменателя не распознаны точно. Поддерживаются sin/cos-факторы, ненулевые константы и суммы, точно равные одному гармоническому множителю или его квадрату.')


def _harmonic_zeros(poly,budget):
    """Recognize r*cos(a*x+b*y+c*pi)^m, r real nonzero, m=1 or 2.

    Recognition is a full coefficient identity, not a guess from support or
    sampled values. The square case covers 1 +/- cos(2u), including its
    double zeros. Only phases on the exact pi/12 grid are attempted.
    """
    frequencies=set(poly)-{ZERO}
    if len(frequencies)!=2:return None
    frequency=min(frequencies)
    if tuple(-q for q in frequency) not in frequencies:return None
    # Only immutable exact coefficient signatures and immutable zero sets are
    # cached. Charge the full bounded recognition cost even on a cache hit.
    budget.spend(256)
    return _harmonic_zeros_cached(tuple(sorted(poly.items())))


@lru_cache(maxsize=256)
def _harmonic_zeros_cached(signature):
    poly=dict(signature);frequency=min(set(poly)-{ZERO});budget=Budget()
    exponent=2 if ZERO in poly else 1
    a,b=(q/exponent for q in frequency)
    for k in range(12):
        arg=(a,b,Q(k,12));candidate=ppow(trig_poly('cos',arg,budget),exponent,budget)
        if set(candidate)!=set(poly):continue
        reference=candidate[frequency];actual=poly[frequency]
        part=0 if reference[0] else 1
        ratio=actual[part]/reference[part]
        if not ratio:continue
        budget.spend(len(poly))
        if all(coefficient==cscale(candidate[f],ratio) for f,coefficient in poly.items()):
            return frozenset((family('cos',arg),))
    return None


def compile_node(node,budget):
    if node.kind=='number' or node.kind=='function' and node.value=='sqrt':
        value=constant(node);return Value({ZERO:(value,exact.rational(0))} if value else {},ONE,frozenset(),node)
    if node.kind in ('x','y','pi'):fail('x,y и pi разрешены только внутри линейных аргументов sin/cos/tan/cot.')
    if node.kind=='function':
        arg=argument(node.children[0]);name=node.value
        numerator=trig_poly('sin' if name in ('sin','tan') else 'cos',arg,budget)
        denominator=trig_poly('cos' if name=='tan' else 'sin',arg,budget) if name in ('tan','cot') else ONE
        if not denominator:fail('Тригонометрическая функция в постоянном аргументе не определена.')
        item=family('cos' if name=='tan' else 'sin',arg) if name in ('tan','cot') else None
        return Value(numerator,denominator,frozenset((item,)) if item else frozenset(),node)
    if node.kind in ('neg','pos'):
        value=compile_node(node.children[0],budget)
        return Value(pneg(value.numerator) if node.kind=='neg' else value.numerator,value.denominator,value.excluded,node)
    if node.kind=='^':
        base=compile_node(node.children[0],budget);power=constant(node.children[1]).as_fraction()
        if power.denominator!=1 or abs(power)>8:fail('Допустимы целые степени от −8 до 8.')
        exponent=int(power);domain=base.excluded
        if exponent<=0:domain=domain|_nonzero(base,budget)
        numerator,denominator=(base.denominator,base.numerator) if exponent<0 else (base.numerator,base.denominator)
        return Value(ppow(numerator,abs(exponent),budget),ppow(denominator,abs(exponent),budget),domain,node)
    first,second=(compile_node(child,budget) for child in node.children)
    domain=first.excluded|second.excluded
    if node.kind in ('+','-'):
        right=pmul(second.numerator,first.denominator,budget)
        numerator=padd(pmul(first.numerator,second.denominator,budget),pneg(right) if node.kind=='-' else right,budget)
        denominator=pmul(first.denominator,second.denominator,budget)
    elif node.kind=='*':
        numerator=pmul(first.numerator,second.numerator,budget);denominator=pmul(first.denominator,second.denominator,budget)
    else:
        domain=domain|_nonzero(second,budget)
        numerator=pmul(first.numerator,second.denominator,budget);denominator=pmul(first.denominator,second.numerator,budget)
    return Value(numerator,denominator,domain,node)


def parse(raw):return compile_node(syntax(raw),Budget())


def _domain_groups(domain):
    result={}
    for a,b,offset,period in domain:result.setdefault((a,b),[]).append((offset,period))
    return result


def _residues(families,period):
    result=set();work=0
    for offset,step in families:
        count=period/step
        if count.denominator!=1:fail('Не удалось сопоставить периоды исключённых значений.')
        work+=count.numerator
        if work>MAX_RESIDUES:fail('Слишком много периодических исключений для точного сравнения.')
        result.update((offset+k*step)%period for k in range(count.numerator))
    return result


def domain_subset(first,second):
    a,b=_domain_groups(first),_domain_groups(second)
    for direction,items in a.items():
        other=b.get(direction,[])
        period=Q(lcm(*(p.numerator for _,p in items+other)))
        if not _residues(items,period)<=_residues(other,period):return False
    return True


def domain_equal(first,second):return domain_subset(first,second) and domain_subset(second,first)


def parse_restrictions(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>256:fail('Укажи исходные исключения sin(... )!=0;cos(... )!=0 или all.')
    if raw.strip().casefold() in ('all','r','нет'):return frozenset()
    parts=raw.split(';')
    if len(parts)>12:fail('Слишком много условий ОДЗ.')
    result=set()
    for part in parts:
        match=re.fullmatch(r'\s*((?:sin|cos)\(.*\))\s*!=\s*0\s*',part)
        if not match:fail('Условие записывай как sin(x)!=0 или cos(2*x+pi/2)!=0; несколько — через ;.')
        value=parse(match[1]);node=value.node
        if node.kind!='function' or node.value not in ('sin','cos'):fail('Для ОДЗ используй только sin или cos от линейного аргумента.')
        result.update(_nonzero(value,Budget()))
    return frozenset(result)


def _trig_nodes(node):
    if node.kind=='function' and node.value in ('sin','cos','tan','cot'):return [node]
    return [atom for child in node.children for atom in _trig_nodes(child)]


def _scalar(node):return not _trig_nodes(node)


def _factor_count(node):
    if node.kind in ('neg','pos'):return _factor_count(node.children[0])
    if _scalar(node):constant(node);return 0
    if node.kind=='function' and node.value in ('sin','cos','tan','cot'):return 1
    if node.kind=='*':
        a,b=map(_factor_count,node.children);return a+b if a is not None and b is not None else None
    if node.kind=='/' and _scalar(node.children[1]):return _factor_count(node.children[0])
    return None


def form_matches(node,response):
    form=response.get('form','any')
    if not isinstance(form,str) or form not in FORMS:fail('Неизвестный требуемый вид тригонометрического ответа.')
    atoms=_trig_nodes(node)
    if form=='any':return True
    if form in ('product','single_function'):
        count=_factor_count(node);return count is not None and (count>=2 if form=='product' else count==1)
    if form=='sum':
        def terms(tree):return terms(tree.children[0])+terms(tree.children[1]) if tree.kind in ('+','-') else terms(tree.children[0]) if tree.kind in ('neg','pos') else [tree]
        parts=terms(node);return len(parts)>=2 and all(_factor_count(part)==1 for part in parts)
    if form=='polynomial':
        def allowed(tree):
            if tree.kind=='function' and tree.value in ('tan','cot'):return False
            if tree.kind=='/' and not _scalar(tree.children[1]):return False
            if tree.kind=='^' and constant(tree.children[1]).as_fraction()<0 and not _scalar(tree.children[0]):return False
            return all(allowed(child) for child in tree.children)
        return allowed(node)
    if form=='arguments':
        allowed={argument(syntax(value)) for value in response.get('allowed_arguments',[])}
        if not allowed:fail('Не заданы допустимые аргументы преобразованной формы.')
        return all(argument(atom.children[0]) in allowed for atom in atoms)
    return all((lambda arg:arg[2]==0 and next((q for q in arg[:2] if q),Q(1))>0)(argument(atom.children[0])) for atom in atoms)


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:fail('Поля expression и restrictions нельзя повторять.')
        result[key]=value
    return result


def _answer(raw):
    if not isinstance(raw,str) or len(raw)>MAX_LENGTH:fail('Суммарный ответ должен быть не длиннее 512 знаков.')
    try:value=json.loads(raw,object_pairs_hook=_unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать поля тригонометрического ответа.')
    if not isinstance(value,dict) or set(value)!={'expression','restrictions'} or not all(isinstance(v,str) and v.strip() for v in value.values()):fail('Нужны два текстовых поля: expression и restrictions.')
    return value


def matches(raw,response,target):
    if raw is None:return False
    if not isinstance(response,dict) or not isinstance(response.get('source'),str):fail('Не задано исходное тригонометрическое выражение.')
    submitted=_answer(raw);wanted=_answer(target)
    source=parse(response['source']);actual=parse(submitted['expression']);expected=parse(wanted['expression'])
    domain=parse_restrictions(submitted['restrictions']);wanted_domain=parse_restrictions(wanted['restrictions'])
    inherited=source.excluded|parse_restrictions(response.get('assumptions','all'))
    if not domain_equal(wanted_domain,inherited) or not domain_subset(expected.excluded,inherited):fail('Некорректная исходная ОДЗ в эталоне задания.')
    budget=Budget()
    if pmul(source.numerator,expected.denominator,budget)!=pmul(expected.numerator,source.denominator,budget):fail('Эталон не равносилен исходному выражению.')
    identity=pmul(actual.numerator,expected.denominator,budget)==pmul(expected.numerator,actual.denominator,budget)
    return (identity and domain_equal(domain,inherited) and domain_subset(actual.excluded,inherited)
            and form_matches(actual.node,response))


def describe(raw,response=None):
    try:
        value=_answer(raw);parse(value['expression']);parse_restrictions(value['restrictions'])
        return value['expression']+'; исходные ограничения: '+value['restrictions']
    except (AnswerError,TypeError,ValueError,KeyError):return '—'
