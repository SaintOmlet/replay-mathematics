"""Bounded exact finite pair sets and explicitly described polynomial curves."""
from . import exact_radicals as exact
from .algebraic_sets import EMPTY_NAMES
from .grading import AnswerError
from .model_answers import polynomial,scale


def parse(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>512:
        raise AnswerError('Введи все пары x;y через |, до512 знаков. Пустое множество: ∅.')
    text=raw.strip()
    if text.lower() in EMPTY_NAMES:return ('finite',frozenset())
    if text.startswith('∞:'):
        relation=text[2:].strip()
        if relation.count('=')!=1:raise AnswerError('Для бесконечного множества введи ∞: уравнение кривой, например ∞: y=x^2+1.')
        left,right=relation.split('=')
        curve=polynomial('('+left+')-('+right+')',['x','y'])
        if not curve:raise AnswerError('Нужна содержательная кривая, а не тождество0=0.')
        return ('curve',curve)
    rows=text.split('|')
    if len(rows)>8:raise AnswerError('Поддерживается не больше8 различных пар.')
    result=[]
    for row in rows:
        row=row.strip()
        if row.startswith('(') and row.endswith(')'):
            depth=0
            for index,char in enumerate(row):
                depth+=(char=='(')-(char==')')
                if depth==0:break
            if index==len(row)-1:row=row[1:-1]
        parts=row.split(';')
        if len(parts)!=2 or any(not part.strip() or len(part.strip())>160 for part in parts):
            raise AnswerError('Каждая пара: x;y. Пары разделяй |. Координаты записывай точно, например sqrt(2);-sqrt(2).')
        pair=tuple(exact.parse(part.strip()) for part in parts)
        if pair in result:raise AnswerError('Повторяющиеся пары не нужны; перечисли каждое решение один раз.')
        result.append(pair)
    return ('finite',frozenset(result))


def matches(raw,response,target):
    if raw is None:return False
    actual,expected=parse(raw),parse(target)
    if actual[0]!=expected[0]:return False
    return scale(actual[1],expected[1]) is not None if actual[0]=='curve' else actual[1]==expected[1]


def format_pairs(pairs):
    unique=set(tuple(exact.rational(v) if not isinstance(v,exact.ExactRadical) else v for v in p) for p in pairs)
    return ' | '.join(exact.format(x)+';'+exact.format(y) for x,y in sorted(unique,key=lambda p:(p[0],p[1]))) or '∅'
