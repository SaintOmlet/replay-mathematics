"""Mixed similarity criteria with checkable premise certificates and all maps."""
import itertools
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError
from .solution_sets import parse_roots

TOPIC_ID='g9-triangle-similarity-certificates';LEGACY_LESSONS={}
PERMS=list(itertools.permutations(range(3)))
RULES=[('AA','По двум углам'),('SAS','По двум пропорциональным сторонам и углу МЕЖДУ ними'),('SSS','По трём пропорциональным сторонам'),('right_acute','Прямоугольные: по острому углу'),('right_legs','Прямоугольные: по двум пропорциональным катетам'),('right_hyp_leg','Прямоугольные: по пропорциональным гипотенузе и катету'),('none','Ни один признак по данным не устанавливает подобие')]
CONCLUSIONS=[('yes','Подобие доказано данными'),('no','Данные исключают любое соответствие подобия'),('unknown','Данных недостаточно, подобие не доказано и не исключено')]
def text(value):return E.format(value) if value is not None else '∅'
def number(key,label):return {'key':key,'kind':'number','label':label+'; точный корень или ∅'}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':label} for value,label in options]}
def roots(key,label):return {'key':key,'kind':'roots','label':label}
def source_values(response):
    first=[E.parse(value) for value in response['firstSides']];angles=response['firstAngles'];sides={int(k):E.parse(value) for k,value in response['knownSides'].items()};known={int(k):value for k,value in response['knownAngles'].items()}
    return first,angles,sides,known
def certificates(response):
    first,angles,sides,known=source_values(response);compatible=[];proved={}
    for code,perm in enumerate(PERMS,1):
        inverse=[perm.index(j) for j in range(3)]
        if any(angles[inverse[j]]!=value for j,value in known.items()):continue
        ratios=[value/first[inverse[j]] for j,value in sides.items()]
        if any(value!=ratios[0] for value in ratios[1:]):continue
        compatible.append(code);proofs=[]
        for a,b in itertools.combinations(known,2):proofs.append(('AA',frozenset((1+a,1+b))))
        for a,b in itertools.combinations(sides,2):
            included=3-a-b
            if included in known:proofs.append(('SAS',frozenset((4+a,4+b,1+included))))
        if len(sides)==3:proofs.append(('SSS',frozenset((4,5,6))))
        for right,value in known.items():
            if value!=90:continue
            for acute,measure in known.items():
                if acute!=right and 0<measure<90:proofs.append(('right_acute',frozenset((1+right,1+acute))))
            legs=[j for j in range(3) if j!=right]
            if all(j in sides for j in legs):proofs.append(('right_legs',frozenset((1+right,4+legs[0],4+legs[1]))))
            for leg in legs:
                if right in sides and leg in sides:proofs.append(('right_hyp_leg',frozenset((1+right,4+right,4+leg))))
        if proofs:proved[code]=proofs
    conclusion='yes' if proved else 'unknown' if compatible else 'no'
    results=[]
    for code in proved:
        perm=PERMS[code-1];inverse=[perm.index(j) for j in range(3)];j=next(iter(sides));scale=sides[j]/first[inverse[j]]
        results.append((scale,[scale*first[inverse[k]] for k in range(3)]))
    if results:
        assert all(result==results[0] for result in results)
        scale,restored=results[0]
    else:scale=None;restored=[sides.get(j) for j in range(3)]
    return compatible,proved,conclusion,scale,restored

def make(i,j,family):
    variant=10*i+j;case=variant%4;perm=PERMS[variant%6];base=case
    if family=='right':base=variant%2
    if family=='SAS' and variant%2:base=0
    lengths,angles=[(('1','sqrt(3)','2'),(30,60,90)),(('1','1','sqrt(2)'),(45,45,90)),(('1','1','1'),(60,60,60)),(('1','1','sqrt(3)'),(30,30,120))][base]
    first=[E.parse(value)*Q(i%3+1,2) for value in lengths];scale=E.rational(Q(j%5+(7 if family=='right' else 2),2));second=[None]*3;second_angles=[None]*3
    for original,destination in enumerate(perm):second[destination]=first[original]*scale;second_angles[destination]=angles[original]
    known_sides={};known_angles={};preferred=family
    if family=='AA':
        known_sides[perm[0]]=second[perm[0]]
        for k in (0,1) if variant%2==0 else (0,):known_angles[perm[k]]=second_angles[perm[k]]
    elif family=='SAS':
        known_sides={perm[0]:second[perm[0]],perm[1]:second[perm[1]]}
        # The false case is genuine SSA ambiguity: first triangle30/60/90,
        # a:b=1:sqrt(3), angle opposite a=30°, not the included angle.
        k=2 if variant%2==0 else 0;known_angles[perm[k]]=second_angles[perm[k]]
    elif family=='SSS':
        known_sides=dict(enumerate(second))
        if variant%2:
            shortest=min(range(3),key=lambda k:second[k]);known_sides[shortest]+=E.rational(Q(1,10))
    else:
        right=perm[2];mode=variant%5;known_angles[right]=90
        if mode==0:
            known_angles[perm[0]]=angles[0];known_sides[perm[0]]=second[perm[0]];preferred='right_acute'
        elif mode==1:known_sides={perm[0]:second[perm[0]],perm[1]:second[perm[1]]};preferred='right_legs'
        elif mode==2:known_sides={perm[0]:second[perm[0]],right:second[right]};preferred='right_hyp_leg'
        elif mode==3:known_sides={right:second[right]}
        else:known_sides={perm[0]:E.rational(3)*scale,right:E.rational(5)*scale}
    response={'kind':'triangle_similarity','firstSides':list(map(text,first)),'firstAngles':list(angles),'knownSides':{str(k):text(value) for k,value in known_sides.items()},'knownAngles':{str(k):value for k,value in known_angles.items()}}
    _,proved,conclusion,k,restored=certificates(response)
    proof=None
    if proved:
        proof=next((p for proofs in proved.values() for p in proofs if p[0]==preferred),None) or next(iter(proved.values()))[0]
    values={'maps':';'.join(map(str,proved)) or '∅','conclusion':conclusion,'rule':proof[0] if proof else 'none','facts':';'.join(map(str,sorted(proof[1]))) if proof else '∅','scale':text(k),'d':text(restored[0]),'e':text(restored[1]),'f':text(restored[2])}
    fields=[roots('maps','ВСЕ номера соответствий, для которых подобие ДОКАЗЫВАЕТСЯ; иначе ∅'),choice('conclusion','Что установлено данными?',CONCLUSIONS),choice('rule','Непосредственно применимый признак выбранного доказательства',RULES),roots('facts','Номера фактов, составляющих ровно предпосылки выбранного признака; иначе ∅'),number('scale','Масштаб второй/первой, если подобие доказано'),number('d','Сторона EF'),number('e','Сторона FD'),number('f','Сторона DE')]
    names='DEF';source={'A':[-5,0],'B':[-1,0],'C':[-3,3],'D':[1,0],'E':[5,0],'F':[3,3]};segments=[];angle_marks=[]
    for k in range(3):
        segments.append({'from':'ABC'[(k+1)%3],'to':'ABC'[(k+2)%3],'label':text(first[k])})
        segments.append({'from':names[(k+1)%3],'to':names[(k+2)%3],'label':text(known_sides[k]) if k in known_sides else '?'})
        angle_marks.append({'vertex':'ABC'[k],'from':'ABC'[(k+1)%3],'to':'ABC'[(k+2)%3],'label':str(angles[k])+'°'})
        if k in known_angles:angle_marks.append({'vertex':names[k],'from':names[(k+1)%3],'to':names[(k+2)%3],'label':str(known_angles[k])+'°'})
    response['fields']=fields;response['geometryDiagram']={'type':'triangle','points':source,'segments':segments,'angles':angle_marks,'notes':['Обе фигуры схематические: неизвестные размеры и углы нельзя измерять по рисунку.']}
    legend='; '.join(str(code)+': '+', '.join('ABC'[original]+'↔'+names[destination] for original,destination in enumerate(perm)) for code,perm in enumerate(PERMS,1))
    facts='; '.join([f'{1+k}: ∠{names[k]}={value}°' for k,value in sorted(known_angles.items())]+[f'{4+k}: '+names[(k+1)%3]+names[(k+2)%3]+'='+text(value) for k,value in sorted(known_sides.items())])
    return {'ru':'Даны два треугольника ABC,DEF. У первого стороны BC,CA,AB: '+', '.join(map(text,first))+'; углы A,B,C: '+','.join(map(str,angles))+'°. У второго известны ТОЛЬКО факты '+facts+'. '
                 'Сначала найди все доказуемые соответствия, затем составь сертификат ОДНОГО доказательства: признак и ровно его данные предпосылки. Ссылки идут только на перечисленные факты второго треугольника; первый известен полностью. '
                 'Восстанови все три стороны второго и масштаб, когда это следует из подобия. Уже данную сторону перепиши точно; невыводимую неизвестную или масштаб запиши ∅. «Не доказано» не означает «не подобны». '
                 'Соответствия: '+legend+f'. Вариант №{variant+1}.','en':'Prove or reject triangle similarity using all valid correspondences and an exact premise certificate.',
            'answer':json.dumps(values,ensure_ascii=False),'response':response,
            'hints':['Угол SAS должен находиться МЕЖДУ двумя указанными сторонами; два угла дают AA, три отношения сторон — SSS. У прямоугольных отдельно проверь положение гипотенузы.',
                     'Для выбранного признака перечисли его конкретные данные факты. Сертификат проверяется для допустимого соответствия, а не по одному названию признака.'],
            'solution':['Перебираем шесть соответствий вершин; сторона напротив вершины переносится вместе с ней. Сравниваем все данные углы и отношения известных сторон.',
                        'Непосредственный признак требует собственного полного набора предпосылок: два угла; две стороны с включённым углом; три стороны; или соответствующий прямоугольный случай.',
                        'По данным получается: '+dict(CONCLUSIONS)[conclusion]+'. Доказуемые соответствия: '+values['maps']+'. Сертификат: '+values['rule']+', факты '+values['facts']+'.',
                        'При доказанном подобии все три стороны второго равны соответствующим сторонам первого, умноженным на k. Иначе данное значение сохраняем, невыводимое обозначаем∅.']}
def aa(i,j):return make(i,j,'AA')
def sas(i,j):return make(i,j,'SAS')
def sss(i,j):return make(i,j,'SSS')
def right(i,j):return make(i,j,'right')

def parse(raw,response):
    if not isinstance(raw,str) or not raw or len(raw)>512:raise AnswerError('Заполни соответствия, сертификат и все стороны; предел512 знаков.')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise AnswerError('Поля ответа повторяются.')
            result[key]=value
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать сертификат.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in response['fields']}:raise AnswerError('Нужны все поля сертификата без лишних.')
    parsed={}
    for field in response['fields']:
        raw=values[field['key']]
        if not isinstance(raw,str) or not raw.strip() or len(raw)>120:raise AnswerError('Заполни каждое поле; точные корни допустимы.')
        if field['kind']=='number':
            value=None if raw.strip()=='∅' else E.parse(raw)
            if value is not None and not 0<value<=10000:raise AnswerError('Длины и масштаб должны быть положительными.')
        elif field['kind']=='roots':
            value=frozenset(parse_roots(raw))
            if any(k.denominator!=1 or not 1<=k<=6 for k in value):raise AnswerError('Номера соответствий и фактов — целые от1до6.')
        else:
            if raw not in {option['value'] for option in field['options']}:raise AnswerError('Выбери один из предложенных пунктов.')
            value=raw
        parsed[field['key']]=value
    return parsed
def matches(raw,response,target=None):
    if raw is None:return False
    value=parse(raw,response);_,proved,conclusion,scale,restored=certificates(response)
    if value['maps']!=frozenset(proved) or value['conclusion']!=conclusion or value['scale']!=scale or [value[key] for key in ('d','e','f')]!=restored:return False
    if not proved:return value['rule']=='none' and not value['facts']
    return any((value['rule'],value['facts']) in proofs for proofs in proved.values())
def describe(raw,response):
    try:
        value=parse(raw,response)
        return 'Соответствия: '+(','.join(map(str,sorted(value['maps']))) or '∅')+'; '+dict(CONCLUSIONS)[value['conclusion']]+'; признак '+value['rule']+', факты '+(','.join(map(str,sorted(value['facts']))) or '∅')+'; k='+text(value['scale'])+'; стороны '+','.join(text(value[key]) for key in ('d','e','f'))+'.'
    except (AnswerError,TypeError,ValueError):return '—'

BODY=material('Устанавливай подобие конкретной пары треугольников по проверяемым данным, полному соответствию и собственному сертификату применения признака.',
 ('Соответствие вершин переносит противоположные стороны и углы вместе. Одна форма записи может допускать несколько верных соответствий, особенно у равнобедренных и равносторонних; перечисляются все доказуемые.',
  'AA: два угла первого соответственно равны двум углам второго. SAS: две пары сторон пропорциональны и равны углы МЕЖДУ этими сторонами. SSS: все три соответствующие стороны пропорциональны.',
  'Две пропорциональные стороны и угол не между ними (SSA) в общем случае недостаточны: возможны разные треугольники. Один равный угол и одна сторона также не устанавливают подобие.',
  'Для прямоугольных достаточно одного равного острого угла (вместе с прямыми даёт AA); пропорциональных катетов (SAS с90°); либо пропорциональных гипотенузы и одного катета. В последнем случае Пифагор даёт тот же масштаб второго катета и затем SSS.',
  'В сертификате укажи не только название, но ровно факты, нужные выбранному признаку. Сервер проверяет, что это действительно данные углы и стороны данного соответствия. Восстановленные значения не разрешается использовать как якобы заранее известные предпосылки.',
  'Если данные исключают любое отношение соответствующих сторон/углов, треугольники не подобны. Если допустимое подобие остаётся возможным, но прямого критерия недостаточно, правильный вывод — недостаточно данных. Неизвестные сохраняют∅.',
  'При доказанном подобии масштаб k=сторона второго/соответствующая сторона первого положителен и один для всех трёх сторон. Точные корни не округляются. Этот редактор проверяет применение известных признаков; общего доказательства самих признаков он не заменяет.'),
 (('ABC: углы30°,60°,90°, стороны1,√3,2. DEF: ∠D=30°,∠E=60°,EF=3.',
   'Соответствие A↔D,B↔E,C↔F даёт два равных угла. Сертификат AA использует факты ∠D,∠E, а не вычисленный третий угол.',
   'По EF/BC масштаб k=3. Тогда FD=3√3, DE=6.',
   'Все восстановленные стороны согласованы с одним k. Их нельзя подставлять обратно в сертификат как исходные.'),
  ('Даны две стороны1,√3 и угол30° напротив первой.',
   'Угол не находится между указанными сторонами. Данные SSA могут дать треугольник30°,60°,90° со стороной2.',
   'Также возможен треугольник30°,120°,30° со стороной1. Это разные формы при одинаковых названных данных.',
   'Поэтому одного такого набора недостаточно для SAS и для утверждения подобия.'),
  ('Прямоугольные: гипотенузы5 и10, соответствующие катеты3 и6.',
   'Общий масштаб гипотенузы и катета2.',
   'Пифагор даёт другие катеты4 и8, тот же масштаб2.',
   'Это специальный признак по гипотенузе и катету; в сертификате нужны прямой угол и оба данных отношения.')),
 (('ВыбираюSAS при любом равном угле.','Нужен угол между двумя пропорциональными сторонами.'),('Проверяю одно соответствие равносторонних.','Допустимы все6, перечисляются все.'),('Отсутствие признака означает неподобие.','Это может означать лишь недостаточность данных.')),
 (('При k>0 какие стороны умножаются наk?','Все три соответствующие.'),('Правые углы сами по себе доказывают подобие?','Нет.'),('Сертификат доказывает общую теоремуAA?','Нет, проверяется её применение к конкретным данным.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Подобие треугольников','title':'Все признаки и сертификат конкретного подобия','description':BODY['intro'],'formula':r'$a_2/a_1=b_2/b_1=c_2/c_1$','lesson':BODY,'order':410,'sat':'','satReady':False,'prerequisites':[]}]
FAMILIES={TOPIC_ID:(aa,sas,sss,right)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'P','evidence':'Все AA/SAS/SSS и прямоугольные случаи применяются через полные соответствия, точные предпосылки сертификата и восстановление трёх сторон; распознаются ложные SSA и недостаточность. Общие доказательства самих признаков подобия пока не принимаются, поэтому консервативно сохранёнP.'} for code in ('9.1.4.14','9.1.4.15')]
