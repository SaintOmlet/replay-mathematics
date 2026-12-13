"""All-real system solutions without editor syntax in the question headline."""
import re
from .math_display import expression

FAMILIES=frozenset(('parabola_line','circle_horizontal','two_quadratics','rational_domain','dependent_or_inconsistent'))
SUFFIX=(' Найди ВСЕ действительные упорядоченные пары (x;y). Не выбирай одну ветвь. '
        'Формат: x;y | x;y; координаты с корнями вводи точно. Нет решений: ∅. '
        'Если уравнения зависимы и решений бесконечно, введи ∞: уравнение всей кривой.')


def present(question):
    if question.get('family') not in FAMILIES or question.get('response',{}).get('kind')!='algebraic_pairs':return None
    prompt=question.get('prompt')
    if not isinstance(prompt,str) or not prompt.endswith(SUFFIX):return None
    core=prompt[:-len(SUFFIX)]
    rational=question['family']=='rational_domain'
    opening='Реши исходную систему ' if rational else 'Реши систему '
    ending='. Не забудь исходный знаменатель.' if rational else '.'
    if not core.startswith(opening) or not core.endswith(ending):return None
    math=core[len(opening):-len(ending)]
    # Future added restrictions, words or a third equation fail closed.
    if not re.fullmatch(r'[xy\d().+*/^=;\- ]+',math):return None
    equations=math.split('; ')
    if len(equations)!=2 or any(part.count('=')!=1 for part in equations):return None
    result={'prompt':'Найди все действительные решения системы.',
            'system':[expression(part) for part in equations],
            'fullPrompt':prompt}
    if rational:result['givens']=[{'label':'ОДЗ','text':'Исходный знаменатель не равен нулю.'}]
    return result
