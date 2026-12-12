"""Isolated exact extension a+b*z, z=sqrt(10+2*sqrt(5)), for pentagon DAGs.

Coefficients use the existing bounded multiquadratic field. This module does
not extend its parser or claim support for arbitrary nested algebraic roots.
"""
import ast
from dataclasses import dataclass
from fractions import Fraction as Q
import re

from . import exact_radicals as E
from .grading import AnswerError

MAX_LENGTH=160
MAX_NODES=120
MAX_DEPTH=20
MAX_EXPONENT=8
TOKEN=re.compile(r'sqrt|√|\d+(?:[.,]\d+)?|[.,]\d+|[()+*/^+−\-]',re.IGNORECASE)
Z2=E.parse('10+2*sqrt(5)')


@dataclass(frozen=True,eq=False)
class Value:
    a:E.ExactRadical
    b:E.ExactRadical

    def __hash__(self):return hash(self.a) if not self.b else hash((Value,self.a,self.b))
    def __str__(self):return format(self)
    def __bool__(self):return bool(self.a) or bool(self.b)
    def __neg__(self):return Value(-self.a,-self.b)
    def __add__(self,other):
        other=coerce(other)
        return Value(self.a+other.a,self.b+other.b)
    __radd__=__add__
    def __sub__(self,other):return self+-coerce(other)
    def __rsub__(self,other):return coerce(other)+-self
    def __mul__(self,other):
        other=coerce(other)
        return Value(self.a*other.a+self.b*other.b*Z2,self.a*other.b+self.b*other.a)
    __rmul__=__mul__
    def __truediv__(self,other):
        other=coerce(other)
        norm=other.a*other.a-other.b*other.b*Z2
        if not norm:raise AnswerError('Деление на ноль запрещено.')
        return self*Value(other.a/norm,-other.b/norm)
    def __rtruediv__(self,other):return coerce(other)/self
    def __pow__(self,exponent):
        if type(exponent) is not int or abs(exponent)>MAX_EXPONENT:raise AnswerError('Для пятиугольника допустимы целые степени от −8 до 8.')
        if not self and exponent<=0:raise AnswerError('Ноль в нулевой/отрицательной степени не определён.')
        base=1/self if exponent<0 else self;exponent=abs(exponent);result=coerce(1)
        while exponent:
            if exponent&1:result=result*base
            exponent//=2
            if exponent:base=base*base
        return result
    def __eq__(self,other):
        try:other=coerce(other)
        except (AnswerError,TypeError):return NotImplemented
        return self.a==other.a and self.b==other.b
    def __lt__(self,other):return sign(self-coerce(other))<0
    def __le__(self,other):return sign(self-coerce(other))<=0
    def __gt__(self,other):return sign(self-coerce(other))>0
    def __ge__(self,other):return sign(self-coerce(other))>=0
    def as_base(self):
        if self.b:raise AnswerError('Это число содержит специальный вложенный корень пятиугольника.')
        return self.a


def coerce(value):
    if isinstance(value,Value):return value
    if isinstance(value,E.ExactRadical):return Value(value,E.rational(0))
    if type(value) is int or isinstance(value,Q):return Value(E.rational(value),E.rational(0))
    raise AnswerError('Введи точное число, дробь или поддерживаемый корень.')


Z=Value(E.rational(0),E.rational(1))


def sign(value):
    value=coerce(value);sa,sb=E.sign(value.a),E.sign(value.b)
    if not sa:return sb
    if not sb or sa==sb:return sa
    # Both magnitudes are positive, so squaring preserves their order.
    # This exact comparison never uses a floating approximation of z.
    difference=E.compare(value.a*value.a,value.b*value.b*Z2)
    return difference if sa>0 else -difference


def sqrt(value):
    value=coerce(value)
    if value.b:raise AnswerError('Поддерживаются рациональные корни и sqrt(q*(10±2*sqrt(5))); более глубокий вложенный корень не поддерживается.')
    argument=value.a
    if argument.is_rational:return coerce(E.sqrt(argument.as_fraction()))
    if argument<0:raise AnswerError('Под квадратным корнем нужно неотрицательное число.')
    for base,root in ((Z2,Z),(E.parse('10-2*sqrt(5)'),coerce(E.parse('4*sqrt(5)'))/Z)):
        ratio=argument/base
        if ratio.is_rational and ratio>=0:return coerce(E.sqrt(ratio.as_fraction()))*root
    raise AnswerError('Для точного пятиугольника поддерживается sqrt(q*(10±2*sqrt(5))) с рациональным q≥0. Перепиши значение в этой форме.')


def format(value):
    value=coerce(value)
    a=E.format(value.a).replace(' ','');b=E.format(value.b).replace(' ','')
    if not value.b:return a
    term='sqrt(10+2*sqrt(5))' if value.b==1 else '-sqrt(10+2*sqrt(5))' if value.b==-1 else '('+b+')*sqrt(10+2*sqrt(5))'
    return term if not value.a else '('+a+')+('+term+')'


def parse(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_LENGTH:raise AnswerError('Запиши точное значение пятиугольника длиной до 160 знаков.')
    source=re.sub(r'√\s*(\d+(?:[.,]\d+)?)',r'sqrt(\1)',raw.replace('−','-'));tokens=[];position=0
    while position<len(source):
        if source[position].isspace():position+=1;continue
        match=TOKEN.match(source,position)
        if match is None:raise AnswerError('Допустимы числа, sqrt, скобки и арифметические операции.')
        token=match[0].lower().replace('√','sqrt').replace(',','.')
        if len(token)>32:raise AnswerError('Слишком длинное число.')
        tokens.append(token);position=match.end()
    if len(tokens)>MAX_NODES:raise AnswerError('Слишком сложная запись точного значения.')
    normalized=[];nesting=0
    for token in tokens:
        if token=='(':
            nesting+=1
            if nesting>MAX_DEPTH:raise AnswerError('Слишком глубоко вложенные скобки.')
        elif token==')':nesting-=1
        if normalized and (normalized[-1]==')' or normalized[-1][0].isdigit() or normalized[-1].startswith('.')) and (token=='(' or token=='sqrt' or token[0].isdigit() or token.startswith('.')):
            normalized.append('*')
        normalized.append(token)
    source=''.join(normalized).replace('^','**')
    try:tree=ast.parse(source,mode='eval')
    except (SyntaxError,RecursionError):raise AnswerError('Проверь скобки и знаки в точном значении.') from None
    count=0
    def visit(node,depth=0):
        nonlocal count
        count+=1
        if count>MAX_NODES or depth>MAX_DEPTH:raise AnswerError('Слишком глубоко вложенная или сложная запись.')
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            return coerce(Q(ast.get_source_segment(source,node)))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            value=visit(node.operand,depth+1);return -value if isinstance(node.op,ast.USub) else value
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1 and not node.keywords:
            return sqrt(visit(node.args[0],depth+1))
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left,depth+1),visit(node.right,depth+1)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):
                exponent=b.as_base().as_fraction()
                if exponent.denominator!=1:raise AnswerError('Показатель степени должен быть целым.')
                return a**int(exponent)
        raise AnswerError('В точном значении допускаются только числа и поддерживаемые квадратные корни.')
    try:return visit(tree.body)
    except (RecursionError,OverflowError,ValueError):raise AnswerError('Не удалось разобрать точное значение в пределах ограничений.') from None
