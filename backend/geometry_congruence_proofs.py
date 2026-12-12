"""Student-authored correspondence, congruence applications and missing data."""
import itertools
import json
from .curriculum_extensions import material
from .geometry_logic_stage4 import names,ang,length,step,diagram,RULE_HELP

TOPIC_ID='g7-authored-triangle-congruence';LEGACY_LESSONS={}
PERMS=list(itertools.permutations(range(3)))
HELP={**RULE_HELP,
 'congruence_SAS':'Два данных треугольника, две пары соответствующих сторон и равенство именно углов МЕЖДУ ними ⇒ congruent(P,Q,R,U,V,W).',
 'congruence_ASA':'Два данных треугольника, пара соответствующих сторон и углы при ОБОИХ концах этой стороны ⇒ congruent(...).',
 'congruence_SSS':'Два данных треугольника и три пары соответствующих сторон ⇒ congruent(...).',
 'right_HL':'Два треугольника, два прямых угла, равные соответствующие гипотенузы и катеты ⇒ congruent(...).',
 'right_HA':'Два треугольника, два прямых угла, равные гипотенузы и соответствующие острые углы ⇒ congruent(...).',
 'right_LA':'Два треугольника, два прямых угла, равные соответствующие катеты и острые углы ⇒ congruent(...).',
 'cpctc':'Из уже доказанного congruent(...) получить равенство соответствующих сторон или углов. Соответствие вершин сохраняется.',
 'reflexive':'Тождество одной величины самой себе; это не разрешение писать новое произвольное равенство.'}

def make(i,j,kind):
    a,b,c,d,e,f=names(i,j,6);target=[d,e,f];u,v,w=[target[k] for k in PERMS[(10*i+j)%6]];congruent=f'congruent({a},{b},{c},{u},{v},{w})';raw=[f'triangle({a},{b},{c})',f'triangle({u},{v},{w})'];extra=None
    if kind in ('SAS','missing'):
        raw.extend((length(a,b)+'='+length(u,v),length(a,c)+'='+length(u,w),ang(b,a,c)+'='+ang(v,u,w) if kind=='SAS' else ang(a,b,c)+'='+ang(u,v,w)))
        rule='congruence_SAS';refs=['g1','g2','g3','g4','g5'];matched=length(b,c)+'='+length(v,w);first=length(b,c);second=length(v,w)
        if kind=='missing':
            if (i+j)%2:extra=length(b,c)+'='+length(v,w);rule='congruence_SSS'
            else:extra=ang(b,a,c)+'='+ang(v,u,w)
            refs=['g1','g2','g3','g4','h1'];matched=ang(a,c,b)+'='+ang(u,w,v);first=ang(a,c,b);second=ang(u,w,v)
    elif kind=='ASA':
        raw.extend((length(a,b)+'='+length(u,v),ang(b,a,c)+'='+ang(v,u,w),ang(a,b,c)+'='+ang(u,v,w)));rule='congruence_ASA';refs=['g1','g2','g3','g4','g5'];matched=length(a,c)+'='+length(u,w);first=length(a,c);second=length(u,w)
    elif kind=='SSS':
        raw.extend((length(a,b)+'='+length(u,v),length(b,c)+'='+length(v,w),length(a,c)+'='+length(u,w)));rule='congruence_SSS';refs=['g1','g2','g3','g4','g5'];matched=ang(b,a,c)+'='+ang(v,u,w);first=ang(b,a,c);second=ang(v,u,w)
    else:
        raw.extend((ang(a,c,b)+'=90',ang(u,w,v)+'=90'))
        if kind=='HL':raw.extend((length(a,b)+'='+length(u,v),length(a,c)+'='+length(u,w)));rule='right_HL'
        elif kind=='HA':raw.extend((length(a,b)+'='+length(u,v),ang(b,a,c)+'='+ang(v,u,w)));rule='right_HA'
        else:raw.extend((length(a,c)+'='+length(u,w),ang(b,a,c)+'='+ang(v,u,w)));rule='right_LA'
        refs=['g1','g2','g3','g4','g5','g6'];matched=length(a,b)+'='+length(u,v) if kind=='LA' else length(b,c)+'='+length(v,w);first=length(a,b) if kind=='LA' else length(b,c);second=length(u,v) if kind=='LA' else length(v,w)
    measure=30+(3*i+j)%40 if first.startswith('ang') else 4+i+j;raw.append(first+'='+str(measure));numeric=second+'='+str(measure)
    steps=[step(rule,refs,congruent),step('cpctc',['s1'],matched),step('combine',['s2','g'+str(len(raw))],numeric,['-1','1'])]
    rules=['congruence_SAS','congruence_ASA','congruence_SSS','right_HL','right_HA','right_LA','cpctc','triangle_sum','combine','rearrange','copy']
    points={a:[-5,0],b:[-.5,0],c:[-3,3],u:[1,0],v:[5.5,0],w:[3,3]}
    if kind in ('HL','HA','LA'):points={a:[-5,0],b:[-1,3],c:[-1,0],u:[1,0],v:[5,3],w:[5,0]}
    segments=[(a,b,''),(b,c,''),(c,a,''),(u,v,''),(v,w,''),(w,u,'')]
    response={'kind':'geometry_proof','mode':'derive','method':'direct','symbols':{'points':[a,b,c,d,e,f],'lines':[]},'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':[congruent,numeric],'allowedRules':rules,'ruleHelp':{key:HELP[key] for key in rules},'geometryDiagram':diagram(points,segments,i,j,['Схема только обозначает два треугольника; равенство доказывается указанными данными, не совмещением рисунков.'])}
    answer={'steps':steps,'final':['s1','s3']}
    if kind=='missing':response.update(allowAdditional=True,completion={'first':[a,b,c],'second':[u,v,w]});answer['extra']=[extra]
    prompt=('Исходный наборSSA не является общим признаком равенства. Самостоятельно добавь ОДНО НОВОЕ соответствующее равенство стороны или угла, достаточное вместе с данными; оно обозначитсяh1. Докажи УСЛОВНЫЙ вывод с этим дополнением, а не объявляй исходныйSSAдостаточным.' if kind=='missing' else 'Самостоятельно установи соответствие вершин, докажи равенство треугольников применимым признаком, затем выведи требуемый соответствующий элемент и численное равенство.')
    return {'ru':prompt+' Дано: '+'; '.join(raw)+'. Цели: '+congruent+' и '+numeric+f'. Пиши собственные шаги, факты и зависимости. Вариант №{10*i+j+1}.','en':prompt,'answer':json.dumps(answer,ensure_ascii=False),'response':response,
            'hints':['SAS требует угол между двумя сторонами, ASA — оба угла при концах данной стороны, SSS — все три пары сторон. Для специальных правых признаков явно нужны ОБА прямых угла.',
                     'CPCTC доступен только после доказанного congruent с правильным соответствием. Дополнениеh1в задаче на недостающее условие — отдельная гипотеза, не безусловное данное.'],
            'solution':['Сопоставляем вершины: '+a+'↔'+u+', '+b+'↔'+v+', '+c+'↔'+w+'.',
                        *(('Для условного задания можно добавить h1: '+extra+'. ИсходногоSSAсамого по себе недостаточно.',) if extra else ()),
                        's1: '+congruent+' по '+rule+' из '+','.join(refs)+'. Каждая использованная сторона/угол соответствует этой записи.',
                        's2: '+matched+' по CPCTC изs1. Затем комбинируем с последним данным измерением и получаем '+numeric+'.',
                        'Другие корректные признаки/цепочки также принимаются. Это применение критериев; общий вывод самих критериев не подменяется названием правила.']}
def sas(i,j):return make(i,j,'SAS')
def asa(i,j):return make(i,j,'ASA')
def sss(i,j):return make(i,j,'SSS')
def right_hl(i,j):return make(i,j,'HL')
def right_ha(i,j):return make(i,j,'HA')
def right_la(i,j):return make(i,j,'LA')
def missing_ssa(i,j):return make(i,j,'missing')

BODY=material('Строй конкретное доказательство равенства: соответствие, полный набор данных признака, затем соответствующий элемент.',
 ('congruent(A,B,C,D,E,F) означает фиксированное соответствие A↔D,B↔E,C↔F. Одновременная перестановка обеих троек или смена мест треугольников сохраняет утверждение; независимая перестановка только одной тройки обычно меняет его.',
  'SAS: две пары сторон и угол между ними. ASA: сторона и оба прилежащих к ней угла. SSS: три пары сторон. Невырожденность обоих треугольников должна быть дана или выведена; набор произвольных отрезков не равен двум треугольникам.',
  'В прямоугольных специальным HL нужны два прямых угла, гипотенузы и катеты. HA использует гипотенузу и острый угол; LA — соответствующие катет и острый угол. Положение катета/гипотенузы определяется относительно прямого угла, не картинки.',
  'SSAв общем случае недостаточно: угол не между двумя сторонами может допускать две формы. В задачах на дополнение самостоятельно вводится новое равенствоh1; вывод остаётся условным сh1, а не доказанным из прежних данных.',
  'Лишь после доказанного congruent разрешёнCPCTC: соответствующие стороны/углы равны. Данное измерение переносится через собственное равенство, а не через внешнее сходство рисунка.',
  'Границы: здесь проверяются конкретные применения и дополнения условий. Общие доказательства SAS/ASA/SSS и всех специальных критериев в этой серии не принимаются; соответствующие доказательные цели сохраняютP.'),
 (('Даны AB=DE,AC=DF,∠A=∠D и два треугольника.', 'Стороны сходятся при A,D, значит угол между ними и SAS применим дляA↔D,B↔E,C↔F.', 'Из congruentвыводимBC=EF. ЕслиBC=7, алгебраическая комбинация даётEF=7.', 'Одного готовогоEF=7без доказанного равенства недостаточно.'),
  ('Даны AB=DE,AC=DF,∠B=∠E.', 'УголBне находится междуAB,AC. ЭтоSSA, неSAS.', 'Дополнение∠A=∠DдаётSAS; другое допустимое дополнениеBC=EFдаётSSS.', 'Вывод в обоих случаях зависит от новогоh1; исходное утверждение не стало безусловным.')),
 (('Переставляю вершины только справа.','Проверяются пары всех сторон и углов выбранного соответствия.'),('Не указываю правый угол второго треугольника.','Специальный правый признак требует оба.'),('ИспользуюCPCTCдоравенства.','Нужна ссылка на уже доказанноеcongruent.')),
 (('SSAвсегда работает?','Нет.'),('Можно добавить саму целькакh1?','Нет, только новое соответствующее равенство.'),('Снимаетсялиh1какнепотребное?','Нет, это явное добавленное условие задачи.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Собственные доказательства равенства','title':'Признак, соответствие, вывод и недостающее условие','description':BODY['intro'],'formula':'','lesson':BODY,'order':432,'sat':'','satReady':False,'prerequisites':['g7-authored-angle-proofs']}]
FAMILIES={TOPIC_ID:(sas,asa,sss,right_hl,right_ha,right_la,missing_ssa)}
LEVELS_BY_TOPIC={TOPIC_ID:tuple('hard' for _ in range(7))}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':status,'evidence':evidence} for code,status,evidence in (
 ('7.1.1.21','P','Собственные конкретные SAS/ASA/SSSсертификаты проверяют невырожденность, соответствие и все данные; дляSSAдобавляется собственное достаточное условие. Общие доказательства самих критериев не оцениваются.'),
 ('7.1.1.22','F','Собственная цепочка признак→congruent→CPCTC→числовой вывод проверяется по всем зависимостям; выбор соответствия и дополнительные условия не подставляются, альтернативные корректные пути допустимы.'),
 ('7.1.1.26','F','Применение специальных признаков прямоугольных проверяется авторскими HL/HA/LA цепочками: два прямых угла, соответствующие гипотенуза/катет и острый угол, явное соответствие вершин, CPCTC и самостоятельный числовой вывод. Общие SAS/ASA/SSS и условное дополнение ложного SSA дают смешанные и недостаточные данные; общие доказательства самих специальных признаков отдельно остаются P по7.1.1.25.'),
 ('7.1.1.25','P','КонкретныеHL/HA/LAпроверяют оба прямых угла, гипотенузу/катет и соответствие. Общие доказательства специальных критериев остаются вне языка этой серии.'))]
