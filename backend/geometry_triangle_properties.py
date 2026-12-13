"""Authored general proofs for isosceles and equilateral triangles."""
import json
import math

from .curriculum_extensions import material
from .geometry_logic_stage4 import ang, length, step
from .geometry_congruence_proofs import HELP

TOPIC_ID='g7-authored-special-triangle-properties';LEGACY_LESSONS={}


def make(i,j,mode):
    a,b,c,d='A'+str(i),'B'+str(j),'C'+str(10*i+j),'D'+str(10*i+j)
    ab,ac,bc=length(a,b),length(a,c),length(b,c)
    aa,bb,cc=ang(b,a,c),ang(a,b,c),ang(a,c,b)
    triangle=f'triangle({a},{b},{c})';tri_reversed=f'triangle({a},{c},{b})'
    width=j+2;height=(i+2)*1.5
    points={a:[0,height],b:[-width,0],c:[width,0]};segments=[(a,b),(b,c),(c,a)]
    rules=['copy','reflexive','congruence_SSS','congruence_SAS','congruence_ASA','cpctc','triangle_sum','combine','rearrange']
    if mode in ('base_angles','equilateral'):
        raw=[triangle,ab+'='+ac];goal=bb+'='+cc
        steps=[step('copy',['g1'],tri_reversed),step('copy',['g2'],ac+'='+ab),step('reflexive',[],bc+'='+length(c,b)),
               step('congruence_SSS',['g1','s1','g2','s2','s3'],f'congruent({a},{b},{c},{a},{c},{b})'),step('cpctc',['s4'],goal)]
        goals=[goal];final=['s5']
        prompt='Докажи равенство углов при основании равнобедренного треугольника через сравнение его с собой при обратном соответствии. Готового правила «углы равнобедренного равны» нет.'
        if mode=='equilateral':
            raw.append(ab+'='+bc);points[a]=[0,width*math.sqrt(3)]
            steps.extend([step('copy',['g1'],f'triangle({b},{c},{a})'),step('copy',['g3'],bc+'='+ab),step('reflexive',[],ac+'='+length(c,a)),
                          step('congruence_SSS',['g1','s6','g3','s7','s8'],f'congruent({b},{a},{c},{b},{c},{a})'),step('cpctc',['s9'],aa+'='+cc),
                          step('triangle_sum',['g1'],aa+'+'+bb+'+'+cc+'=180'),
                          step('combine',['s11','s5','s10'],cc+'=60',['1/3','-1/3','-1/3']),
                          step('combine',['s5','s12'],bb+'=60',['1','1']),step('combine',['s10','s12'],aa+'=60',['1','1'])])
            goals=[aa+'=60',bb+'=60',cc+'=60'];final=['s14','s13','s12']
            prompt='Докажи, что ВСЕ три угла произвольного равностороннего треугольника равны 60°. Требуются самостоятельные равенства углов, затем сумма треугольника; готового правила «углы по 60°» нет.'
    elif mode=='converse':
        raw=[triangle,bb+'='+cc];goal=ab+'='+ac
        steps=[step('copy',['g1'],tri_reversed),step('copy',['g2'],cc+'='+bb),step('reflexive',[],bc+'='+length(c,b)),
               step('congruence_ASA',['g1','s1','g2','s2','s3'],f'congruent({a},{b},{c},{a},{c},{b})'),step('cpctc',['s4'],goal)]
        goals=[goal];final=['s5']
        prompt='Докажи ОБРАТНЫЙ признак: из равенства углов при B и C получи равенство противолежащих сторон AB и AC. Равенство сторон не дано; готовое правило обратного признака запрещено.'
    else:
        points[d]=[0,0];segments.append((a,d));ad=length(a,d)
        first,second=f'triangle({a},{b},{d})',f'triangle({a},{c},{d})'
        raw=[first,second,ab+'='+ac,length(b,d)+'='+length(d,c),f'opposite({b},{d},{c})']
        split=ang(b,a,d)+'='+ang(c,a,d);at_d=ang(a,d,b)+'='+ang(a,d,c)
        steps=[step('reflexive',[],ad+'='+ad),step('congruence_SSS',['g1','g2','g3','g4','s1'],f'congruent({a},{b},{d},{a},{c},{d})'),
               step('cpctc',['s2'],split),step('cpctc',['s2'],at_d),step('triangle_noncollinear',['g1'],f'noncollinear({a},{b},{d})'),
               step('linear_pair',['g5','s5'],ang(b,d,a)+'+'+ang(a,d,c)+'=180'),
               step('combine',['s6','s4'],ang(a,d,c)+'=90',['1/2','-1/2']),step('combine',['s4','s7'],ang(a,d,b)+'=90',['1','1'])]
        rules+=['triangle_noncollinear','linear_pair'];goals=[split,ang(a,d,b)+'=90',ang(a,d,c)+'=90'];final=['s3','s8','s7']
        prompt='В равнобедренном треугольнике D — середина основания BC; обе части ABD и ACD невырождены. Докажи, что медиана AD одновременно биссектриса и высота: равенство половин угла A и ОБА прямых угла при D. Ни один из этих выводов не дан заранее.'
    all_points=list(points)
    response={'kind':'geometry_proof','mode':'derive','method':'direct','symbols':{'points':all_points,'lines':[]},'freshPoints':[],
              'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':goals,'allowedRules':rules,
              'ruleHelp':{key:HELP[key] for key in rules},
              'geometryDiagram':{'type':'triangle','points':points,'segments':[{'from':x,'to':y,'label':''} for x,y in segments],
                                 'notes':['Рисунок задаёт обозначения. Доказательство относится ко всем треугольникам с записанными предпосылками, а не к измерениям этого рисунка.']}}
    return {'ru':prompt+' Дано: '+', '.join(raw)+'. Требуется: '+'; '.join(goals)+'.',
            'en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':final},ensure_ascii=False),
            'hints':['При обратном соответствии один треугольник можно сравнивать с собой. Для двух ссылок на одинаковый факт создай явную копию правилом copy.',
                     'После congruent возьми нужные соответствующие углы или стороны. Для прямых углов дополнительно нужны смежная сумма 180° и равенство обеих частей.'],
            'solution':['Исходные предпосылки не содержат доказываемого свойства. Сравниваем соответствующие элементы по SSS или ASA.',
                        *['s'+str(k+1)+': '+entry['claim']+'; '+entry['rule']+' по '+(', '.join(entry['refs']) or 'тождеству') for k,entry in enumerate(steps)],
                        'Это общий вывод из геометрических предпосылок. Другой корректный путь из разрешённых правил также допускается.']}


def base_angles(i,j):return make(i,j,'base_angles')
def converse(i,j):return make(i,j,'converse')
def median(i,j):return make(i,j,'median')
def equilateral(i,j):return make(i,j,'equilateral')


def equal_medians(i,j):
    a,b,c,m,n,l=['A'+str(i),'B'+str(j),'C'+str(10*i+j),'M'+str(i),'N'+str(j),'L'+str(10*i+j)]
    ab,bc,ca=length(a,b),length(b,c),length(c,a)
    bm,cn,al=length(b,m),length(c,n),length(a,l)
    am,bn,cl=length(a,m),length(b,n),length(c,l)
    raw=[f'triangle({a},{b},{m})',f'triangle({b},{c},{n})',f'triangle({c},{a},{l})',
         ab+'='+bc,bc+'='+ca,'2*'+bm+'='+bc,'2*'+cn+'='+ca,'2*'+al+'='+ab,
         ang(a,b,m)+'='+ang(b,c,n),ang(b,c,n)+'='+ang(c,a,l)]
    steps=[step('combine',['g5','g6','g7'],bm+'='+cn,['1/2','1/2','-1/2']),
           step('congruence_SAS',['g1','g2','g4','s1','g9'],f'congruent({b},{a},{m},{c},{b},{n})'),
           step('cpctc',['s2'],am+'='+bn),
           step('combine',['g4','g5','g7','g8'],cn+'='+al,['-1/2','-1/2','1/2','-1/2']),
           step('congruence_SAS',['g2','g3','g5','s4','g10'],f'congruent({c},{b},{n},{a},{c},{l})'),
           step('cpctc',['s5'],bn+'='+cl),step('combine',['s3','s6'],am+'='+cl,['1','1'])]
    width=j+2;height=width*math.sqrt(3);points={a:[0,height],b:[-width,0],c:[width,0],m:[0,0],n:[width/2,height/2],l:[-width/2,height/2]}
    rules=['congruence_SAS','cpctc','combine','rearrange','copy']
    response={'kind':'geometry_proof','mode':'derive','method':'direct','symbols':{'points':list(points),'lines':[]},'freshPoints':[],
              'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':[am+'='+bn,bn+'='+cl,am+'='+cl],
              'allowedRules':rules,'ruleHelp':{key:HELP[key] for key in rules},
              'geometryDiagram':{'type':'triangle','points':points,'segments':[{'from':x,'to':y,'label':''} for x,y in ((a,b),(b,c),(c,a),(a,m),(b,n),(c,l))],
                                 'notes':['M,N,L — середины BC,CA,AB. Равные углы при B,C,A следуют из ранее доказанных 60°; равенство медиан не дано.']}}
    prompt='Докажи равенство ВСЕХ трёх медиан равностороннего треугольника. M,N,L — середины соответствующих сторон; их определения даны равенствами удвоенных половин. Равенства включённых углов взяты из ранее доказанных 60°. Сначала самостоятельно выведи равенства половин, затем сравни треугольники по SAS и получи каждую пару медиан. Дано: '+', '.join(raw)+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':['s3','s6','s7']},ensure_ascii=False),
            'hints':['Из равенства целых сторон и определений половин выведи равенство соответствующих половин: для combine потребуются дробные коэффициенты.',
                     'В каждом SAS сравни полную сторону, половину другой и угол между ними. По соответствию равны именно медианы.'],
            'solution':['Равенство медиан заранее не предполагается; все три являются разными отрезками.',
                        *['s'+str(k+1)+': '+entry['claim']+'; '+entry['rule']+' по '+','.join(entry['refs']) for k,entry in enumerate(steps)],
                        'Все три медианы равны. Вместе с предыдущим общим свойством равнобедренного каждая является также высотой и биссектрисой.']}

BODY=material('Самостоятельно докажи свойства и обратный признак, не подставляя доказываемое свойство готовым правилом.',
 ('Равнобедренный треугольник имеет две равные боковые стороны. Равенство углов при основании — его свойство; оно требует вывода из равенства сторон, а не из симметричного вида картинки.',
  'Сравни ABC и ACB: две пары сторон равны по условию, BC=CB — общая сторона. По SSS треугольники равны в этом соответствии, значит углы B и C равны.',
  'Обратный признак доказывается отдельно. Если углы B и C равны, сравни те же треугольники по общей стороне BC и двум углам при ней (ASA). Из соответствия получишь AB=AC.',
  'Для медианы AD к основанию: BD=DC, AB=AC, AD общая. SSS даёт равенство ABD и ACD, поэтому углы при A разделены пополам. Углы при D равны и смежны, значит каждый равен 90°. Одна и та же линия — медиана, биссектриса и высота.',
  'Равносторонний треугольник равнобедренный относительно каждой вершины. Через два соответствия получаем равенство всех трёх углов; их сумма 180°, поэтому каждый 60°. Свойства медиан следуют из уже доказанного общего равнобедренного случая. Все три медианы равны: сравни треугольники по полной стороне, равным половинам сторон и углу 60° между ними (SAS).',
  'В прямоугольных треугольниках специальные признаки требуют оба прямых угла и правильное соответствие катетов, гипотенуз и острых углов. В предыдущем уроке для них уже доступны собственные цепочки HL/HA/LA → равенство → соответствующие элементы.'),
 (('AB=AC. Почему равны углы при B и C?','Сравни ABC и ACB. AB=AC дано, AC=AB — та же равная пара, BC=CB — тождество.',
   'По SSS: congruent(A,B,C,A,C,B). По соответствию углы ABC и ACB равны.','Два использования одного исходного равенства в редакторе оформляются отдельной копией, а не новой гипотезой.'),
  ('AD — медиана к основанию равнобедренного ABC.','ABD и ACD равны по трём сторонам: AB=AC, BD=DC и AD=AD.','Получаем равные углы BAD и CAD; равные углы ADB и ADC в сумме дают 180°, значит оба 90°.','И биссектриса, и высота выведены; называть линию этими словами без доказательства углов недостаточно.'),
  ('Почему каждый угол равностороннего треугольника равен 60°?','Два SSS-сравнения дают B=C и A=C.','Подставляем в A+B+C=180°: 3C=180°, C=60°. Затем A=B=60°.','Один численный угол или измерение рисунка не доказывает утверждение для произвольного треугольника.')),
 (('Использую равенство углов как данное при доказательстве свойства.','Исходное условие содержит только равные стороны.'),('При доказательстве обратного признака уже предполагаю AB=AC.','Это и есть цель; выводи её через ASA.'),('Из равных углов при D сразу пишу 90°.','Нужна ещё их смежная сумма 180°.')),
 (('Чем свойство отличается от обратного признака?','В них условие и вывод меняются местами.'),('Почему общую сторону можно использовать без нового данного?','Она равна самой себе.'),('Что делает доказательство общим?','Символьный вывод из произвольных допустимых посылок, а не измерение одного чертежа.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Доказательства свойств треугольника','title':'Равнобедренный и равносторонний: докажи свойства','description':BODY['intro'],'formula':'','lesson':BODY,'order':434,'sat':'','satReady':False,'prerequisites':['g7-authored-triangle-congruence']}]
FAMILIES={TOPIC_ID:(base_angles,converse,median,equilateral,equal_medians)};LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Собственные общие цепочки SSS/ASA при обратном соответствии доказывают углы при основании и обратный признак; SSS для половин с медианой выводит её биссекторное и высотное свойства. Для равностороннего два соответствия и сумма треугольника дают все три угла 60°; свойства особых линий наследуются из общего равнобедренного случая. Готовые правила доказываемого свойства в этих заданиях отсутствуют.'} for code in ('7.1.1.23','7.1.1.24')]
