"""Bounded arithmetic tool with certified significant-digit rounding."""
import json
from fractions import Fraction as Q
from . import exact_radicals as exact
from .grading import AnswerError,parse_number
from .function_answers import _fields,_decode


def ten(exponent):return Q(10)**exponent


def scientific(value,digits):
    if not value:return Q(0),0
    sign=-1 if value<0 else 1;value=abs(value)
    exponent=len(str(value.numerator))-len(str(value.denominator))
    while value<ten(exponent):exponent-=1
    while value>=ten(exponent+1):exponent+=1
    scaled=value/ten(exponent-digits+1)
    quotient,remainder=divmod(scaled.numerator,scaled.denominator)
    if 2*remainder>=scaled.denominator:quotient+=1
    mantissa=Q(sign*quotient,10**(digits-1))
    if abs(mantissa)>=10:mantissa/=10;exponent+=1
    return mantissa,exponent


def rounded(value,digits):
    if type(digits) is not int or not 1<=digits<=12:raise AnswerError('Точность должна быть от1 до12 значащих цифр.')
    if value.is_rational:return scientific(value.as_fraction(),digits)
    for bits in (64,128,256,512,1024,2048,4096):
        left,right=exact.bounds(value,bits)
        a,b=scientific(left,digits),scientific(right,digits)
        if a==b:return a
    raise AnswerError('Не удалось однозначно округлить в пределах точности инструмента. Запиши выражение проще.')


def decimal(value):
    # All display mantissas terminate; render without fraction or exponent.
    sign='-' if value<0 else '';value=abs(value);whole=value.numerator//value.denominator;remainder=value.numerator%value.denominator
    if not remainder:return sign+str(whole)
    digits=[]
    while remainder:
        remainder*=10;digit,remainder=divmod(remainder,value.denominator);digits.append(str(digit))
    return sign+str(whole)+'.'+''.join(digits)


def calculate(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>160:raise AnswerError('Введи арифметическое выражение до160 знаков: числа, дроби, sqrt и операции.')
    value=exact.parse(raw);mantissa,exponent=rounded(value,10)
    return {'mantissa':decimal(mantissa),'exponent':exponent,'display':decimal(mantissa)+'E'+str(exponent),'digits':10}


def matches(raw,response,target=None):
    if raw is None:return False
    values=_decode(raw,_fields(response))
    expression=exact.parse(values['expression']);source=exact.parse(response['source'])
    numbers={key:parse_number(values[key]) for key in ('mantissa','exponent','rounded','roundedExponent')}
    if any(value is None for value in numbers.values()):raise AnswerError('Заполни все числовые поля.')
    if values['meaning'] not in ('power','multiply','error'):raise AnswerError('Выбери смысл записи E.')
    m,e=rounded(source,10);rm,re=rounded(source,response['digits'])
    return (expression==source and numbers=={'mantissa':m,'exponent':e,'rounded':rm,'roundedExponent':re}
            and values['meaning']=='power')


def describe(raw,response):
    try:
        values=_decode(raw,_fields(response))
        return ('Выражение: '+values['expression']+'; дисплей '+values['mantissa']+'E'+values['exponent']+
                '; округлённый результат '+values['rounded']+'·10^('+values['roundedExponent']+'); E означает степень10.')
    except (AnswerError,TypeError,ValueError):return '—'
