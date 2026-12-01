"""Exact landmark-based symmetry sets of regular polygons; no angle tolerance."""
import json
import math
import re
from fractions import Fraction as Q

from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-regular-polygon-symmetries'
LEGACY_LESSONS={}


def size(response):
    n=response.get('n') if isinstance(response,dict) else None
    if isinstance(n,bool) or not isinstance(n,int) or not 3<=n<=10:
        raise AnswerError('Не удалось открыть многоугольник задания.')
    return n


def expected_axes(n):
    if n%2:
        return {tuple(sorted((f'V{i}',f'M{(i+(n-1)//2)%n}'))) for i in range(n)}
    half=n//2
    return {tuple(sorted((f'{kind}{i}',f'{kind}{i+half}'))) for kind in ('V','M') for i in range(half)}


def expected(response):
    n=size(response)
    return {'axes':[list(axis) for axis in sorted(expected_axes(n))],
            'turns':[str(k) for k in range(1,n)] if response.get('requireRotations',True) else [],
            'central':'yes' if n%2==0 else 'no'}


def parse(raw,response):
    n=size(response)
    if not isinstance(raw,str) or not raw or len(raw)>512:
        raise AnswerError('Добавь все оси и заполни поля симметрии.')
    def unique_object(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise AnswerError('В JSON ответа повторяются названия полей.')
            value[key]=item
        return value
    try:value=json.loads(raw,object_pairs_hook=unique_object)
    except (ValueError,TypeError,RecursionError):raise AnswerError('Не удалось прочитать ответ. Задай оси заново.') from None
    if not isinstance(value,dict) or set(value)!={'axes','turns','central'}:
        raise AnswerError('Нужны оси, повороты и ответ о центральной симметрии.')
    axes=value['axes']
    if not isinstance(axes,list) or len(axes)>n:
        raise AnswerError(f'Введи не более {n} различных осей.')
    names={f'{kind}{i}' for kind in ('V','M') for i in range(n)}
    canonical=[]
    for axis in axes:
        if not isinstance(axis,list) or len(axis)!=2 or any(not isinstance(name,str) or name not in names for name in axis) or axis[0]==axis[1]:
            raise AnswerError('Для каждой оси выбери две разные отмеченные точки.')
        canonical.append(tuple(sorted(axis)))
    if len(set(canonical))!=len(canonical):
        raise AnswerError('Каждую ось укажи один раз; порядок её концов не создаёт новую ось.')
    turns=value['turns']
    if not isinstance(turns,list) or len(turns)>n-1 or any(not isinstance(k,str) or not re.fullmatch(r'[1-9]\d?',k) or not 1<=int(k)<n for k in turns):
        raise AnswerError(f'Номера поворотов k должны быть целыми от 1 до {n-1}.')
    if len(set(turns))!=len(turns):raise AnswerError('Каждый номер поворота укажи один раз.')
    if value['central'] not in ('yes','no'):raise AnswerError('Укажи, есть ли центральная симметрия.')
    return set(canonical),set(turns),value['central']


def matches(raw,response,target=None):
    if raw is None:return False
    axes,turns,central=parse(raw,response)
    answer=expected(response)
    return axes==expected_axes(size(response)) and turns==set(answer['turns']) and central==answer['central']


def describe(raw,response):
    try:
        axes,turns,central=parse(raw,response)
        return 'Оси: '+(', '.join(a+'—'+b for a,b in sorted(axes)) or '∅')+'; номера поворотов k: '+(', '.join(sorted(turns,key=int)) or '∅')+'; центральная симметрия: '+('да' if central=='yes' else 'нет')
    except (AnswerError,TypeError,ValueError):return '—'


def landmark_points(response):
    """Coordinates are only for rendering/tests, never for answer comparison."""
    n=size(response);cx=response['cx'];cy=response['cy'];radius=response['radius'];rotation=math.radians(response['rotationDegrees'])
    vertices=[(cx+radius*math.cos(rotation+2*math.pi*i/n),cy+radius*math.sin(rotation+2*math.pi*i/n)) for i in range(n)]
    return {**{f'V{i}':point for i,point in enumerate(vertices)},
            **{f'M{i}':tuple((vertices[i][axis]+vertices[(i+1)%n][axis])/2 for axis in (0,1)) for i in range(n)}}


def classify_all(i,j):
    n=3+i%8
    response={'kind':'symmetry','n':n,'rotationDegrees':i*7.5+j*3,'cx':(i-5)/2,'cy':(j-4)/2,'radius':2+j/2,'requireRotations':True}
    value=expected(response)
    axes=', '.join(a+'—'+b for a,b in value['axes'])
    return {'ru':f'Дан правильный {n}-угольник с центром O({response["cx"]};{response["cy"]}), радиусом {response["radius"]} и поворотом рисунка {response["rotationDegrees"]}°. '
                  'Vᵢ — вершина, Mᵢ — середина стороны VᵢVᵢ₊₁; индексы считаются по модулю n. '
                  'Укажи ВСЕ оси симметрии двумя отмеченными точками каждой прямой. Одного числа осей недостаточно. '
                  f'Затем отметь полный набор номеров k от 1 до {n-1}, для которых поворот на 360°·k/{n} вокруг O совмещает фигуру с собой; тождественный поворот исключён. '
                  'Отдельно укажи, является ли O центром симметрии. Оси на чертеже появятся только после твоего ввода.',
            'en':f'Identify every reflection axis, nonidentity rotation and central symmetry of this regular {n}-gon.',
            'answer':json.dumps(value,ensure_ascii=False),'response':response,
            'hints':['Отражение должно совместить ВСЕ вершины и стороны. При нечётном n ось проходит через вершину и середину противоположной стороны.',
                     'При чётном n есть оси через пары противоположных вершин и через пары середин противоположных сторон. Центральная симметрия — поворот на 180°.'],
            'solution':[f'n={n}. '+('Нечётное число вершин: каждая ось VᵢMᵢ₊₍ₙ₋₁₎/₂.' if n%2 else 'Чётное число вершин: оси VᵢVᵢ₊ₙ/₂ и MᵢMᵢ₊ₙ/₂; каждую учитываем один раз.'),
                        'Полный набор осей: '+axes+'. Сдвиг центра и поворот рисунка не меняют соответствия меток.',
                        'Любой номер k=1,…,n−1 циклически переводит каждую вершину в вершину; соответствующие углы: '+', '.join(str(Q(360*k,n))+'°' for k in range(1,n))+'.',
                        'Центральная симметрия '+('есть: k=n/2 целый, противоположная вершина существует для каждой вершины.' if n%2==0 else 'отсутствует: 180° не является целым кратным 360°/n, противоположных пар вершин нет.')]}


BODY=material('Находи все конкретные симметрии правильного многоугольника: оси как прямые, повороты и центр, а не только их число.',
 ('Правильный n-угольник имеет равные стороны и углы. Вершины V0,…,V(n−1) идут по окружности; Mᵢ — действительная середина отрезка VᵢVᵢ₊₁, а не точка на описанной окружности. Индексы берутся по модулю n.',
  'Ось отражения должна переводить весь многоугольник в себя. При нечётном n каждая ось соединяет Vᵢ и Mᵢ₊₍ₙ₋₁₎/₂. При чётном n половина осей идёт через Vᵢ и Vᵢ₊ₙ/₂, другая половина — через Mᵢ и Mᵢ₊ₙ/₂. Всего осей n, но в ответе перечисляется каждая прямая.',
  'Ось — бесконечная прямая, а выбранные две метки только определяют её. Перестановка двух концов и порядка осей не меняет ответ. Дублировать прямую нельзя. Изображение строится по твоему списку и не подтверждает автоматически правильность оси.',
  'Поворот вокруг O на угол 360°k/n переводит Vᵢ в Vᵢ₊ₖ. Полный набор нетождественных поворотов задают целые k=1,…,n−1. Поворот на 0°/360° тождественный и в данном формате исключён.',
  'Центральная симметрия означает поворот на 180°. Она существует ровно при чётном n, когда k=n/2 — целое; центр совпадает с O. Наличие нескольких осей само по себе не гарантирует центральной симметрии.',
  'Перенос, изменение размера и поворот всего рисунка сохраняют структуру симметрий. Поэтому проверять нужно соответствие вершин, а не угадывать вертикальные или горизонтальные направления на экране.'),
 (('Укажи все симметрии равностороннего треугольника V0,V1,V2.',
   'Оси: V0—M1, V1—M2, V2—M0. Каждая идёт из вершины к середине противоположной стороны.',
   'Нетождественные повороты: k=1,2, то есть 120° и 240°.',
   'Центральной симметрии нет: поворот на 180° не совмещает вершины.'),
  ('Укажи все симметрии правильного шестиугольника.',
   'Оси через вершины: V0—V3,V1—V4,V2—V5. Через середины: M0—M3,M1—M4,M2—M5.',
   'Нетождественные повороты: k=1,2,3,4,5, то есть 60°,120°,180°,240°,300°.',
   'Центральная симметрия есть: k=3 задаёт 180° и переводит каждую вершину в противоположную.')),
 (('Указываю только число осей.', 'Нужно перечислить все разные прямые по двум меткам.'),('Считаю все M точками окружности.', 'M — середина стороны; она лежит внутри описанной окружности.'),('У нечётного многоугольника есть центр, значит есть центральная симметрия.', 'Центр описанной окружности есть всегда; поворот на 180° сохраняет многоугольник только при чётном n.')),
 (('Какие оси у квадрата?', 'V0—V2,V1—V3,M0—M2,M1—M3.'),('Есть ли центральная симметрия у правильного пятиугольника?', 'Нет, 180° не кратно 72°.'),('Зависит ли набор меток осей от поворота рисунка?', 'Нет; поворачиваются сами прямые, соответствия меток сохраняются.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Движения и симметрии','title':'Все симметрии правильного многоугольника','description':BODY['intro'],'formula':r'$\alpha_k=360^\circ k/n$','lesson':BODY,'order':375,'sat':'','satReady':False,'prerequisites':['g9-whole-figure-transformations']}]
FAMILIES={TOPIC_ID:(classify_all,)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.4.18','topic':TOPIC_ID,'status':'F','evidence':'Правильные n-угольники n=3…10: ученик перечисляет все конкретные оси через метки вершин/середин, полный набор нетождественных поворотов и центральную симметрию. Точное сравнение полных множеств не зависит от порядка, направления оси, масштаба или ориентации рисунка; нечётные и чётные случаи проверяются.'}]
