"""Small polynomial language over exact real radicals, with syntactic domains.

Used for authored geometric text models. No substitution probes, Python eval,
variable denominators or implicit cancellation of excluded points are used.
"""
import ast
from . import exact_radicals as E
from .grading import AnswerError

ZERO=(0,0)

def clean(values):
    result={power:value for power,value in values.items() if value}
    if len(result)>16 or any(sum(power)>4 for power in result):
        raise AnswerError('В модели допускается степень до4 и до16 слагаемых.')
    return result

def add(first,second,sign=1):
    result=dict(first)
    for power,value in second.items():result[power]=result.get(power,E.rational(0))+sign*value
    return clean(result)

def multiply(first,second):
    result={}
    for p,a in first.items():
        for q,b in second.items():
            power=tuple(x+y for x,y in zip(p,q))
            result[power]=result.get(power,E.rational(0))+a*b
    return clean(result)

def polynomial(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>160:
        raise AnswerError('Модель — непустое выражение до160 знаков.')
    text=raw.strip().replace('−','-').replace('^','**')
    try:tree=ast.parse(text,mode='eval')
    except (SyntaxError,ValueError,RecursionError):raise AnswerError('Проверь запись модели от x,y.') from None
    if sum(1 for _ in ast.walk(tree))>120:raise AnswerError('Модель слишком сложная.')
    def dependent(node):return any(isinstance(part,ast.Name) and part.id in ('x','y') for part in ast.walk(node))
    def constant(value):return {ZERO:value} if value else {}
    def read(node,depth=0):
        if depth>20:raise AnswerError('Слишком глубокие скобки в модели.')
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            return constant(E.parse(ast.get_source_segment(text,node)))
        if isinstance(node,ast.Name) and node.id in ('x','y'):
            return {(1,0) if node.id=='x' else (0,1):E.rational(1)}
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
            value=read(node.operand,depth+1)
            return value if isinstance(node.op,ast.UAdd) else {p:-c for p,c in value.items()}
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1 and not node.keywords:
            if dependent(node.args[0]):raise AnswerError('Корень в коэффициенте должен быть числом, не выражением с x,y.')
            value=read(node.args[0],depth+1).get(ZERO,E.rational(0))
            return constant(E.sqrt(value.as_fraction()))
        if isinstance(node,ast.BinOp):
            first=read(node.left,depth+1)
            if isinstance(node.op,ast.Pow):
                if dependent(node.right):raise AnswerError('Показатель степени должен быть целой константой.')
                exponent=read(node.right,depth+1).get(ZERO,E.rational(0)).as_fraction()
                if exponent.denominator!=1 or abs(exponent)>12:raise AnswerError('Проверь целую степень модели.')
                exponent=int(exponent)
                if dependent(node.left) and not 1<=exponent<=4:
                    raise AnswerError('Для переменного основания разрешены степени от1до4; скрытые исключения запрещены.')
                if not dependent(node.left):return constant(first.get(ZERO,E.rational(0))**exponent)
                result=constant(E.rational(1))
                for _ in range(exponent):result=multiply(result,first)
                return result
            second=read(node.right,depth+1)
            if isinstance(node.op,ast.Add):return add(first,second)
            if isinstance(node.op,ast.Sub):return add(first,second,-1)
            if isinstance(node.op,ast.Mult):return multiply(first,second)
            if isinstance(node.op,ast.Div):
                if dependent(node.right):raise AnswerError('Переменные в знаменателе модели запрещены, даже если они сокращаются.')
                denominator=second.get(ZERO,E.rational(0))
                if not denominator:raise AnswerError('Знаменатель равен нулю.')
                return clean({power:value/denominator for power,value in first.items()})
        raise AnswerError('Используй только x,y, числа, sqrt, арифметические действия и степени.')
    return clean(read(tree.body))

def proportional(actual,expected):
    if not actual or set(actual)!=set(expected):return False
    key=next(iter(expected));ratio=actual[key]/expected[key]
    return bool(ratio) and all(actual[power]==ratio*value for power,value in expected.items())
