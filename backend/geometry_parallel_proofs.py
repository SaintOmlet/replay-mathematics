"""Noncircular parallel-line proofs with scoped intersection cases."""
import json
from .curriculum_extensions import material
from .geometry_logic_stage4 import names,ang,length,step,diagram
from .geometry_congruence_proofs import HELP as BASE_HELP

TOPIC_ID='g7-authored-parallel-foundations';LEGACY_LESSONS={}
HELP={**BASE_HELP,
 'construct_exterior_aux':'Из triangle(A,B,C),opposite(B,C,D) построить external_aux(A,B,C,D,E,F): E — серединаAC, F лежит заEнаBEсEF=BE. E,F — новые обозначения.',
 'external_aux_triangles':'В собственной внешней конструкции выписать triangle(A,E,B),triangle(C,E,F) либо triangle(F,C,D).',
 'external_aux_lengths':'Выписать AE=EC или BE=EF из определения конструкции.',
 'external_aux_vertical':'Выписать равенство вертикальных при пересечении AC и BF в E.',
 'external_aux_rays':'Заменить луч AE на AC или CE на CA в соответствующем угле своей конструкции.',
 'external_aux_inside':'Вывести inside(F,A,C,D): CF направлен как положительная сумма CA и продолженияBC, поэтому лежит внутри внешнего угла.',
 'external_aux_opposites':'Из конструкции выписать противоположные лучи приEили неколлинеарность нужного треугольника.',
 'elementary_exterior_bound':'Применить ранее доказанную БЕЗ параллельных строгую лемму внешнего угла: triangle(A,B,C),opposite(B,C,D) ⇒ ang(A,C,D)>ang(C,A,B).',
 'construct_intersection':'Из transversal(A,O,B,C,P,D,S) и not(parallel_sides(A,B,C,D)) ввести intersection_cases(...,Q): пересечение существует слева ИЛИ справа от секущей. Q — новое обозначение, не произвольная точка.',
 'case_left':'Начать ЛЕВУЮ ветвь данного intersection_cases, вывод только intersection_left с теми же аргументами.',
 'case_right':'Начать ПРАВУЮ ветвь данного intersection_cases, вывод только intersection_right с теми же аргументами.',
 'intersection_topology':'В отдельной ветви выписать треугольник O,P,Q, противоположные лучи для внешнего угла или совпадающий угол луча пересечения.',
 'cases_join':'Из одного intersection_cases и falseВКАЖДОЙотдельной ветви получитьfalseбез обеих ветвевых гипотез. Смешанные ветви не принимаются.',
 'transversal_geometry':'Из данной конфигурации выписать противоположные лучи AOB,CPD,OPSили неколлинеарность AOP/CPO.',
 'copy_alternate':'Из данной transversal скопировать её накрест лежащий угол вP: copied_alternate(A,O,B,C,P,D,S,U,V), U,V — новые метки противоположных лучей. Параллельность ещё не утверждается.',
 'copied_configuration':'Из своей copied_alternate выписать новую transversal(A,O,B,U,P,V,S).',
 'copied_angle':'Из своей скопированной конструкции выписать ang(A,O,P)=ang(O,P,V).',
 'alternate_criterion':'Применить ранее доказанный признак внутренних накрест лежащих к данной конфигурации и их равенству. В доказательстве самого признака выключен.',
 'alternate_property':'Применить ранее доказанное свойство внутренних накрест лежащих к данной конфигурации и параллельности. В доказательстве самого свойства выключен.',
 'parallel_unique':'По аксиоме ЕДИНСТВЕННОСТИ параллельной черезP: две конфигурации с общей верхней прямой/секущей и две параллельности дают same_line(C,D,U,V).',
 'coincident_angle':'Две конфигурации фиксируют одинаковую сторону секущей. Послеsame_lineправые лучи нижней прямой совпадают, поэтому ang(O,P,D)=ang(O,P,V).'}

def exterior_foundation(i,j):
    a,b,c,d,e,f=names(i,j,6);raw=[f'triangle({a},{b},{c})',f'opposite({b},{c},{d})'];remote=ang(b,a,c);part=ang(a,c,f);remainder=ang(f,c,d);external=ang(a,c,d);goal=external+'>'+remote;aux=f'external_aux({a},{b},{c},{d},{e},{f})'
    steps=[step('construct_exterior_aux',['g1','g2'],aux),step('external_aux_triangles',['s1'],f'triangle({a},{e},{b})'),step('external_aux_triangles',['s1'],f'triangle({c},{e},{f})'),step('external_aux_lengths',['s1'],length(a,e)+'='+length(e,c)),step('external_aux_lengths',['s1'],length(b,e)+'='+length(e,f)),step('external_aux_vertical',['s1'],ang(a,e,b)+'='+ang(c,e,f)),step('congruence_SAS',['s2','s3','s4','s5','s6'],f'congruent({a},{e},{b},{c},{e},{f})'),step('cpctc',['s7'],ang(b,a,e)+'='+ang(f,c,e)),step('external_aux_rays',['s1'],ang(b,a,e)+'='+remote),step('external_aux_rays',['s1'],ang(f,c,e)+'='+part),step('combine',['s8','s9','s10'],part+'='+remote,['1','-1','1']),step('external_aux_inside',['s1'],f'inside({f},{a},{c},{d})'),step('angle_addition',['s12'],external+'='+part+'+'+remainder),step('external_aux_triangles',['s1'],f'triangle({f},{c},{d})'),step('positive_angle',['s14'],remainder+'>0'),step('combine',['s13','s11','s15'],goal,['1','1','1'])]
    rules=['construct_exterior_aux','external_aux_triangles','external_aux_lengths','external_aux_vertical','external_aux_rays','external_aux_inside','external_aux_opposites','congruence_SAS','cpctc','positive_angle','angle_addition','linear_pair','combine','copy','rearrange'];points={a:[0,3],b:[-2,0],c:[2,0],d:[4,0]}
    response=specification(i,j,raw,[goal],rules,points,[(a,b,''),(b,c,''),(c,a,''),(c,d,'продолжение')],[e,f]);return task(i,j,'Докажи строгую лемму внешнего угла НЕ используя сумму треугольника, признаки или свойства параллельных. Построй серединуACи продолжиBEнаравнуюдлину; сравни малые треугольники поSAS, затем используй сложение и положительность угла.',response,steps,['s16'])

def specification(i,j,raw,goals,rules,points,segments,fresh=(),method='direct'):
    return {'kind':'geometry_proof','mode':'derive','method':method,'symbols':{'points':list(points)+list(fresh),'lines':[]},'freshPoints':list(fresh),'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':goals,'allowedRules':rules,'ruleHelp':{rule:HELP[rule] for rule in rules},'geometryDiagram':diagram(points,segments,i,j,['Схема задаёт метки и положение лучей, не измеренные углы. transversal(A,O,B,C,P,D,S): A,O,B и C,P,D — прямые, O,P,S — секущая; A,Cсоднойсторонысекущей,B,Dсдругой.'])}
def task(i,j,prompt,response,steps,final):
    return {'ru':prompt+' Дано: '+'; '.join(item['fact'] for item in response['givens'])+'. Цель: '+' и '.join(response['goals'])+f'. Пиши свои факты, ссылки и коэффициенты. Вариант №{10*i+j+1}.','en':prompt,'answer':json.dumps({'steps':steps,'final':final},ensure_ascii=False),'response':response,
            'hints':['Не подменяй отрицание параллельности готовым угловым выводом: нужно рассмотреть оба положения возможного пересечения и проверить каждую ветвь.',
                     'При построении свойства через единственность сначала установи параллельность своей скопированной прямой признаком; совпадение прямых и совпадение нужных лучей — отдельные шаги.'],
            'solution':['Доказательство общее; готовое правило именно доказываемого результата в своей семье отключено.',*['s'+str(k+1)+': '+entry['claim']+'; '+entry['rule']+' из '+','.join(entry['refs']) for k,entry in enumerate(steps)],'Все итоговые предположения сняты. В случае разбора положений каждая несовместимая ветвь закрывается отдельно.']}

def make(i,j,family):
    a,o,b,c,p,d,s,q,u,v=names(i,j,10);cfg=f'transversal({a},{o},{b},{c},{p},{d},{s})';parallel=f'parallel_sides({a},{b},{c},{d})';alpha=ang(a,o,p);beta=ang(o,p,d);gamma=ang(c,p,s);delta=ang(c,p,o)
    points={a:[-4,2],o:[0,2],b:[4,2],c:[-4,-2],p:[0,-2],d:[4,-2],s:[0,-5]};segments=[(a,b,'ℓ'),(c,d,'m'),(o,s,'t')];steps=[]
    def put(rule,refs,claim,weights=None):steps.append(step(rule,refs,claim,weights));return 's'+str(len(steps))
    if family=='alternate_criterion':
        raw=[cfg,alpha+'='+beta];goal=parallel;fresh=[q];method='contradiction';negative=put('assume_negation',[],'not('+goal+')');cases=put('construct_intersection',['g1',negative],f'intersection_cases({a},{o},{b},{c},{p},{d},{s},{q})')
        failures=[]
        for left in (True,False):
            branch=put('case_left' if left else 'case_right',[cases],f'intersection_{"left" if left else "right"}({a},{o},{b},{c},{p},{d},{s},{q})');tri=put('intersection_topology',[branch],f'triangle({o},{p},{q})');opposite=put('intersection_topology',[branch],f'opposite({q},{p},{d})' if left else f'opposite({q},{o},{a})')
            bound=put('elementary_exterior_bound',[tri,opposite],beta+'>'+ang(p,o,q) if left else alpha+'>'+ang(o,p,q));alias=put('intersection_topology',[branch],ang(p,o,q)+'='+alpha if left else ang(o,p,q)+'='+beta);bad=put('combine',[bound,alias,'g2'],'0>0',['1','1','1' if left else '-1']);failures.append(put('algebra_contradiction',[bad],'false'))
        joined=put('cases_join',[cases,*failures],'false');final=[put('discharge',[joined],goal)];rules=['assume_negation','construct_intersection','case_left','case_right','intersection_topology','elementary_exterior_bound','combine','algebra_contradiction','cases_join','discharge','copy','rearrange'];prompt='Докажи ОСНОВНОЙ признак внутренних накрест лежащих от противного через ОБА положения пересечения. Разрешённая строгая лемма внешнего угла ранее выведена черезSASбезпараллельных; сумма треугольника и готовый признак здесь недоступны.'
    elif family=='alternate_property':
        raw=[cfg,parallel];goal=alpha+'='+beta;fresh=[u,v];method='direct';construct=put('copy_alternate',['g1'],f'copied_alternate({a},{o},{b},{c},{p},{d},{s},{u},{v})');newcfg=put('copied_configuration',[construct],f'transversal({a},{o},{b},{u},{p},{v},{s})');equal=put('copied_angle',[construct],alpha+'='+ang(o,p,v));newparallel=put('alternate_criterion',[newcfg,equal],f'parallel_sides({a},{b},{u},{v})');same=put('parallel_unique',['g1',newcfg,'g2',newparallel],f'same_line({c},{d},{u},{v})');transfer=put('coincident_angle',['g1',newcfg,same],beta+'='+ang(o,p,v));final=[put('combine',[equal,transfer],goal,['1','-1'])];rules=['copy_alternate','copied_configuration','copied_angle','alternate_criterion','parallel_unique','coincident_angle','combine','copy','rearrange'];prompt='Докажи ОСНОВНОЕ свойство внутренних накрест лежащих через копирование угла и аксиому единственности параллельной. Готового свойства здесь нет; сначала докажи параллельность своей новой прямой признаком.'
    else:
        fresh=[];method='direct';property_family=family.endswith('property');corresponding=family.startswith('corresponding');raw=[cfg,parallel if property_family else alpha+'='+gamma if corresponding else alpha+'+'+delta+'=180'];goal=alpha+'='+gamma if property_family and corresponding else alpha+'+'+delta+'=180' if property_family else parallel
        alternate=put('alternate_property',['g1','g2'],alpha+'='+beta) if property_family else None
        opposite=put('transversal_geometry',['g1'],f'opposite({c},{p},{d})');noncollinear=put('transversal_geometry',['g1'],f'noncollinear({c},{p},{o})');supplement=put('linear_pair',[opposite,noncollinear],delta+'+'+beta+'=180')
        if corresponding:
            secondop=put('transversal_geometry',['g1'],f'opposite({o},{p},{s})');second=put('linear_pair',[secondop,noncollinear],delta+'+'+gamma+'=180');vertical=put('combine',[supplement,second],beta+'='+gamma,['1','-1'])
            if property_family:final=[put('combine',[alternate,vertical],goal,['1','1'])]
            else:eq=put('combine',['g2',vertical],alpha+'='+beta,['1','-1']);final=[put('alternate_criterion',['g1',eq],goal)]
        elif property_family:final=[put('combine',[supplement,alternate],goal,['1','1'])]
        else:eq=put('combine',['g2',supplement],alpha+'='+beta,['1','-1']);final=[put('alternate_criterion',['g1',eq],goal)]
        rules=['alternate_property','alternate_criterion','transversal_geometry','linear_pair','combine','copy','rearrange'];prompt=('Докажи свойство' if property_family else 'Докажи признак')+(' соответственных' if corresponding else ' внутренних односторонних')+' через уже доказанную основную накрест лежащую пару и СВОИ смежные/вертикальные равенства. Не меняй направление утверждения.'
    response=specification(i,j,raw,[goal],rules,points,segments,fresh,method);return task(i,j,prompt,response,steps,final)
def alternate_criterion(i,j):return make(i,j,'alternate_criterion')
def alternate_property(i,j):return make(i,j,'alternate_property')
def corresponding_criterion(i,j):return make(i,j,'corresponding_criterion')
def corresponding_property(i,j):return make(i,j,'corresponding_property')
def same_side_criterion(i,j):return make(i,j,'same_criterion')
def same_side_property(i,j):return make(i,j,'same_property')

BODY=material('Доказывай все три признака и свойства параллельных без взаимной круговой ссылки: от независимой строгой леммы к признаку, затем к свойству через единственность.',
 ('Сначала внешняя строгая лемма выводится БЕЗ суммы треугольника и параллельных. СерединаACи продолжениеBEсEF=BEдаютSASмалыхтреугольников. Получается копия удалённого угла внутри внешнего; оставшийся угол положителен, значит внешний строго больше.',
  'У предполагаемых непараллельных прямых есть точка пересечения по одну или другую сторону секущей. В одной ветви один из данных накрест лежащих оказывается внешним относительно другого, в другой — наоборот. Равенство противоречит строгой лемме в КАЖДОЙ ветви.',
  'intersection_cases — два геометрических положения. case_left/case_rightвводят отдельные гипотезы с областями действия. cases_joinснимает их только послеfalseвобеихветвях; факты двух несовместимых ветвей смешивать запрещено. Затемdischargeснимает отрицание параллельности.',
  'Имея признак, доказываем свойство иначе: через одну точку копируем нужный угол, признаком получаем новую параллельную, а по ЕДИНСТВЕННОСТИ она совпадает с уже данной. Совпадение правильных лучей даёт исходное угловое равенство.',
  'Соответственные сводятся к внутренним накрест лежащим через вертикальные, внутренние односторонние — через смежную сумму180°. Направление свойства и признака проверяется исходными фактами, а не названием рисунка.',
  'Новые метки — новые обозначения конструкции, не произвольно выбранные координаты. Теоремы применяются к общей конфигурации; ориентированный рисунок только показывает, какие лучи образуют угол. Язык и правила остаются ограниченными, не оценивают произвольный русский текст.'),
 (('Почему нельзя сначала доказывать признак свойством, а потом свойство этим признаком?', 'Без независимого основания получится круговая цепь.', 'Здесь признак основан на строгой внешней лемме, полученной изSASи сложения/положительности углов.', 'Свойство уже может использовать доказанный признак и отдельную аксиому единственности.'),
  ('Отрицание параллельности: что делать с пересечением?', 'Рассмотри два положения точки пересечения относительно секущей.', 'Покажиfalseвлевойветви и отдельноfalseвправой; нельзя взять один удобный факт из каждой и объединить их как одновременные.', 'Толькоcases_joinудаляет две ветвевые гипотезы, после чего разрешеноdischarge.'),
  ('Соответственные равны: как получить признак?', 'Сначала через две смежные суммы получи равенство вертикальных при втором пересечении.', 'Из данного равенства соответственных и этого равенства выведи накрест лежащую пару.', 'Примени основной уже доказанный признак; он не был использован при собственном доказательстве.')),
 (('Используюtargetправиловего же доказательстве.','Оно отключено.'),('Закрываю только одну ветвь пересечения.','Нужны обе, с отдельными зависимостями.'),('Говорю «прямые совпали», не проверивпараллельностьновой.','Единственность применима лишь после двух параллельностей через одну внешнюю точку.')),
 (('Нужна ли сумма треугольника в независимой внешней лемме?','Нет.'),('Почему совпадает именно нужный луч, а не противоположный?','Обе конфигурации фиксируют одну сторону секущей.'),('Отпротивного можно сразу предположить любой знак разности углов?','Нет, отрицание цели не разрешает произвольного усиления.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Обоснованные признаки и свойства параллельных','title':'Два случая, независимая лемма и единственность параллельной','description':BODY['intro'],'formula':'','lesson':BODY,'order':436,'sat':'','satReady':False,'prerequisites':['g7-authored-triangle-congruence']}]
FAMILIES={TOPIC_ID:(exterior_foundation,alternate_criterion,alternate_property,corresponding_criterion,corresponding_property,same_side_criterion,same_side_property)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*7}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':text} for code,text in (
 ('7.1.2.4','Основной признак накрест лежащих самостоятельно доказан от противного через оба положения пересечения и независимую SASлемму внешнего угла; сумма треугольника и готовый targetпризнак отключены. Соответственные и односторонние признаки выведены собственными смежными/вертикальными переходами.'),
 ('7.1.2.6','Основное свойство выведено копированием угла, уже доказанным признаком, аксиомой единственности параллельной и совпадением нужных лучей. Остальные свойства получаются собственными смежными/вертикальными цепочками; прямое targetправиловсвоейсемье отключено.'))]
