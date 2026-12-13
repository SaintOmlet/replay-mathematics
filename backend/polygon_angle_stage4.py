"""Own triangulations and a universal Euler/edge-count angle certificate."""
import json
from fractions import Fraction as Q
from . import area_dissection_stage4 as G
from .locus_certificates import polynomial,nonzero_proportional
from .expressions import add,multiply
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g8-authored-general-polygon-angle-sums';LEGACY_LESSONS={}
SHAPES=(((0,0),(6,0),(2,4)),((0,0),(6,0),(7,2),(5,5),(1,5),(-1,2)),((0,0),(6,0),(6,5),(3,2),(0,5)),((0,0),(7,0),(7,6),(5,6),(5,2),(2,2),(2,6),(0,6)))
VARIABLES=('n','t','d','s')
def fields():
    pairs=[('edges','Подсчёт сторон треугольников: левая часть =0'),('euler','Формула Эйлера после сокращения: левая часть =0'),('edgeWeight','Множитель равенства edges для исключения d'),('eulerWeight','Множитель равенства euler для исключения d'),('pieces','Полученное равенство числа треугольников: левая часть =0'),('angles','Сумма углов всех треугольников: левая часть =0'),('pieceWeight','Множитель pieces для исключения t'),('angleWeight','Множитель angles для исключения t'),('interior','Итог для суммы внутренних углов s: левая часть =0'),('exterior','Сумма направленных внешних поворотов данного обхода — в градусах')]
    return [{'key':k,'label':label,'kind':'expression','variables':list(VARIABLES),'polynomialOnly':True} for k,label in pairs]+[{'key':'basis','kind':'choice','label':'Почему подсчёт Эйлера и сложение углов допустимы?','options':[{'value':'simple_disk','label':'Простой контур без дыр; собственные неперекрывающиеся треугольники покрывают его целиком, все вершины на границе; внутренние диагонали учитываются дважды'},{'value':'convex_only','label':'Достаточно предположить выпуклость любого контура'},{'value':'sum_only','label':'Достаточно совпадения суммы площадей'}]}]
def outline(shape,i,j):
    points=[(Q(i-5+x+(j%3-1)*y),Q(j-5+y)) for x,y in SHAPES[shape]]
    return points if j%2==0 else list(reversed(points))
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='polygon_angle_proof' or response.get('fields')!=fields():raise AnswerError('Неизвестный формат суммы углов.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'shape','i','j'} or any(type(g[k]) is not int for k in g) or not 0<=g['shape']<len(SHAPES) or not 0<=g['i']<=9 or not 0<=g['j']<=9:raise AnswerError('Неизвестный исходный контур.')
    points=outline(g['shape'],g['i'],g['j'])
    if response.get('source')!=[list(map(str,p)) for p in points]:raise AnswerError('Исходные вершины изменены.')
    return points
def wanted(points):
    return dict(edges='3*t-n-2*d',euler='t-d-1',edgeWeight='1',eulerWeight='-2',pieces='t-n+2',angles='s-180*t',pieceWeight='180',angleWeight='1',interior='s-180*n+360',exterior='360' if G.twice_area(points)>0 else '-360',basis='simple_disk')
def parse(raw,response):
    points=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:raise AnswerError('Запиши разбиение, знаки поворотов и общий вывод, до8192 знаков.')
    def unique(pairs):
        value=dict(pairs)
        if len(value)!=len(pairs):raise AnswerError('Поля не должны повторяться.')
        return value
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Проверь запись разбиения.') from None
    if not isinstance(value,dict) or set(value)!={'triangles','turns','proof'} or not isinstance(value['triangles'],str) or len(value['triangles'])>1000 or not isinstance(value['turns'],str) or len(value['turns'])>100:raise AnswerError('Нужны треугольники, знаки поворотов и все поля proof.')
    rows=[r.strip() for r in value['triangles'].replace('\n',';').split(';') if r.strip()]
    if not 1<=len(rows)<=32:raise AnswerError('Разбиение содержит от1до32 треугольников.')
    pieces=[];indices=[]
    for row in rows:
        names=row.replace(',',' ').split()
        if len(names)!=3 or any(not k.isascii() or not k.isdecimal() or len(k)>2 for k in names):raise AnswerError('Каждый треугольник — три номера вершин, например1,2,3; строки разделяй ;.')
        ids=tuple(int(k)-1 for k in names)
        if len(set(ids))!=3 or any(not 0<=k<len(points) for k in ids):raise AnswerError('Нужны три разные существующие вершины.')
        piece=[points[k] for k in ids]
        if not G.area(piece):raise AnswerError('Треугольник вырожден.')
        pieces.append(G.ccw(piece));indices.append(ids)
    turns=[k.strip().replace('−','-') for k in value['turns'].replace(',',';').split(';')]
    if len(turns)!=len(points) or any(k not in ('+','-','0') for k in turns):raise AnswerError('Для каждой вершины введи знак направленного внешнего поворота: +,− или0, через ;.')
    proof=value['proof'];schema=fields()
    if not isinstance(proof,dict) or set(proof)!={f['key'] for f in schema}:raise AnswerError('Нужны все поля общего доказательства.')
    parsed={}
    for f in schema:
        key=f['key'];text=proof[key]
        if not isinstance(text,str) or not text.strip() or len(text)>160:raise AnswerError('Каждое поле — строка до160 знаков.')
        if f['kind']=='choice':
            if text not in {o['value'] for o in f['options']}:raise AnswerError('Выбери предусмотренное обоснование.')
            parsed[key]=text
        else:parsed[key]=polynomial(text,VARIABLES)
    return value,points,pieces,indices,turns,parsed
def matches(raw,response,target=None):
    if raw is None:return False
    _,points,pieces,indices,turns,proof=parse(raw,response);container=G.triangles(points)
    if any(not G.contained(p,container) for p in pieces):return False
    if any(G.area(G.intersection(p,q))>0 for i,p in enumerate(pieces) for q in pieces[i+1:]):return False
    if sum((G.area(p) for p in pieces),Q(0))!=G.area(points):return False
    actual_turns=['+' if G.cross(points[k-1],points[k],points[(k+1)%len(points)])>0 else '-' if G.cross(points[k-1],points[k],points[(k+1)%len(points)])<0 else '0' for k in range(len(points))]
    if turns!=actual_turns:return False
    expected=wanted(points)
    if proof['basis']!=expected['basis'] or proof['exterior']!=polynomial(expected['exterior'],VARIABLES):return False
    for key in ('edges','euler','pieces','angles','interior'):
        if not nonzero_proportional(proof[key],polynomial(expected[key],VARIABLES)):return False
    if any(not proof[key] for key in ('edgeWeight','eulerWeight','pieceWeight','angleWeight')):return False
    elimination=add(multiply(proof['edges'],proof['edgeWeight']),multiply(proof['euler'],proof['eulerWeight']))
    conclusion=add(multiply(proof['angles'],proof['angleWeight']),multiply(proof['pieces'],proof['pieceWeight']))
    return elimination==proof['pieces'] and conclusion==proof['interior']
def describe(raw,response):
    try:
        value,_,pieces,_,_,_=parse(raw,response)
        return str(len(pieces))+' собственных треугольников; знаки поворотов: '+value['turns']+'; сумма внутренних: '+value['proof']['interior']+'=0; направленная внешняя сумма: '+value['proof']['exterior']+'°'
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,shape):
    points=outline(shape,i,j);number={p:k+1 for k,p in enumerate(points)};cuts=G.triangles(points)
    text='; '.join(','.join(str(number[p]) for p in t) for t in cuts)
    turns=';'.join('+' if G.cross(points[k-1],points[k],points[(k+1)%len(points)])>0 else '-' for k in range(len(points)))
    response={'kind':'polygon_angle_proof','given':{'shape':shape,'i':i,'j':j},'source':[list(map(str,p)) for p in points],'fields':fields()}
    prompt='Дан простой '+('выпуклый' if shape<2 else 'невыпуклый')+' контур: '+', '.join(str(k+1)+'('+';'.join(map(str,p))+')' for k,p in enumerate(points))+'. Сам разрежь его диагоналями на треугольники без новых вершин, без пропусков и наложений. Укажи три номера каждой части через запятую, части через ;. Для КАЖДОЙ вершины укажи знак направленного внешнего поворота: + против часовой стрелки, − по часовой. У вогнутой вершины знак меняется; обход контура тоже важен. Затем выведи ОБЩУЮ формулу: n≥3 — любое число вершин простого контура без дыр, t — число треугольников, d — внутренних диагоналей, s — сумма внутренних углов в градусах. Примени подсчёт сторон и независимую формулу Эйлера плоского графа V−E+F=2, где внешняя грань тоже учитывается. В proof вводи только левые многочленные части равенств с нулём и свои множители. Поле exterior — направленная сумма для данного обхода. Внутренний угол при вогнутой вершине больше180°, но суммируется полностью.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({'triangles':text,'turns':turns,'proof':wanted(points)}),
            'hints':['У невыпуклого контура не каждая диагональ из одной вершины лежит внутри. Проверь все части по исходным вершинам.','Каждая внутренняя диагональ учитывается у двух треугольников; каждая сторона контура — у одного. В формуле Эйлера V=n,E=n+d,F=t+1.','После исключения d получи t=n−2. Затем s=180t. Направленный внешний поворот равен180°−внутренний при положительном обходе; у вогнутой вершины он отрицателен.'],
            'solution':['Одно допустимое разбиение: '+text+'. Геометрическая проверка подтверждает всё покрытие без внутренних наложений.','3t=n+2d и n−(n+d)+(t+1)=2, поэтому t−d=1. Первое равенство минус удвоенное второе даёт t=n−2.','Сумма внутренних углов равна сумме углов всех треугольников: s=180t=180(n−2).','Сумма направленных внешних поворотов: '+wanted(points)['exterior']+'°. Знаки по вершинам: '+turns+'. Вогнутые вершины не следует заменять меньшими углами.']}
def convex_triangle(i,j):return make(i,j,0)
def convex_polygon(i,j):return make(i,j,1)
def concave_arrow(i,j):return make(i,j,2)
def concave_notch(i,j):return make(i,j,3)

BODY=material('Докажи сумму углов для простого невыпуклого многоугольника через своё настоящее разбиение.',
 ('Простой многоугольник — граница области без самопересечений и дыр. Внутренний угол вогнутой вершины может превышать180°. Его нельзя заменять меньшим углом между сторонами.',
  'Любой простой многоугольник допускает триангуляцию диагоналями без новых вершин: в выпуклом случае — веер; в невыпуклом можно последовательно отрезать уши. Проверяющий алгоритм сам использует точную триангуляцию, но собственный ответ может содержать другое правильное разбиение.',
  'Независимая формула Эйлера V−E+F=2 относится к связному плоскому графу с учётом внешней грани. Её можно доказать удалением рёбер циклов: каждое удаление уменьшает E и F на1; остаётся дерево с E=V−1 и одной гранью. Значение V−E+F сохраняется и равно2. Углы в этом доказательстве не используются.',
  'Для триангуляции V=n,E=n+d,F=t+1: t−d=1. Подсчёт трёх сторон каждого треугольника даёт3t=n+2d. Отсюда t=n−2 для любого простого контура, в том числе невыпуклого.',
  'Все треугольники вместе дают ровно полный внутренний угол каждой вершины, включая вогнутые. Поэтому s=180t=180(n−2). При положительном обходе сумма внешних направленных поворотов n·180−s=360°, при обратном−360°. По модулю получается360°, но индивидуальные повороты могут быть отрицательными.'),
 (('Пятиугольник с одной вогнутой вершиной.','Построй три неперекрывающихся треугольника, полностью лежащих внутри контура.','Вычисли s=3·180=540°; угол при вогнутой вершине входит полностью.','При положительном обходе4положительных поворота и один отрицательный в сумме дают360°.'),
  ('Зачем в Эйлере внешняя грань?','У одного треугольника V=3,E=3,F=2, а не1.','Получаем3−3+2=2. Для дерева F=1 иE=V−1 — то же значение2.','Если забыть внешнюю грань, число частей и сумма углов сместятся на180°.')),
 (('Любой веер подходит невыпуклому контуру.','Диагональ может выйти наружу.'),('Есть дырка и наложение одинаковой площади.','Одной суммы площадей недостаточно: каждое пересечение частей проверяется.'),('Все внешние повороты положительны.','При вогнутой вершине знак противоположен остальным.')),
 (('Для простого восьмиугольника сколько треугольников?','6.'),('Направленная внешняя сумма при обходе по часовой?','−360°.')))
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Общие суммы углов','title':'Невыпуклый контур: своё разбиение и суммы углов','description':BODY['intro'],'formula':'','lesson':BODY,'order':488,'sat':'','satReady':False,'prerequisites':['g8-authored-polygon-contours','g8-authored-area-dissections']}]
FAMILIES={TOPIC_ID:(convex_triangle,convex_polygon,concave_arrow,concave_notch)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*4}
GOAL_EVIDENCE=[{'subject':'geometry','code':'8.1.1.2','topic':TOPIC_ID,'status':'F','evidence':'Собственные триангуляции выпуклого и невыпуклого простого контура проверяются точным покрытием/отсутствием наложений и принадлежностью всех вершин. Общий полиномиальный вывод n−2 частей из подсчёта рёбер и независимо обоснованного Эйлера даёт180(n−2); полный угол вогнутой вершины сохраняется. Все индивидуальные направленные внешние повороты и сумма±360 проверяются с учётом обхода. Предполагается простой контур без дыр, а не автоматически выпуклый.'}]
