"""Synthetic seventh-grade right-triangle properties and their converses."""
import itertools
import json
import math

from . import geometry_metric_proof as kernel
from .curriculum_extensions import material
from .geometry_logic_stage4 import ang, length
from .geometry_metric_curriculum import HELP as METRIC_HELP
from .geometry_similarity_foundations import HELP as SIMILARITY_HELP

TOPIC_ID='g7-authored-right-triangle-properties';LEGACY_LESSONS={}
HELP={**METRIC_HELP,**{key:SIMILARITY_HELP[key] for key in ('congruence_SAS','congruence_ASA','congruence_SSS')},
 'reflexive':'Тождество величины самой себе, без посылок.',
 'triangle_sum':'Для данного невырожденного треугольника сумма внутренних углов180°.',
 'cpctc':'Из собственного доказанного равенства треугольников взять соответствующие стороны или углы.',
 'construct_right_double':'Из right_triangle(A,B,C) построить right_double(A,B,C,D): D — новая точка противоположного от B луча CD с CD=CB. Это откладывание отрезка, не готовое свойство30°.',
 'right_double_triangle':'Получить ABC,ACD или ABD для своей конфигурации с удвоенным катетом.',
 'right_double_halves':'Для своего right_double записать BC=CD или BD=BC+CD.',
 'right_double_linear':'Для своего удвоенного катета записать смежную сумму ang(A,C,B)+ang(A,C,D)=180.',
 'right_double_split':'Для своего удвоенного катета C лежит строго внутри угла BAD; записать его разбиение на BAC и CAD.',
 'construct_median_double':'Из right_triangle(A,B,C) построить median_double(A,B,C,M,D): новая середина M гипотенузы AB, затем новая D на противоположном от C луче MD с MD=MC.',
 'median_aux_triangle':'Получить невырожденные части AMC,BMC или после удвоения также BMD,DCB.',
 'median_halves':'Из медианной конфигурации получить AM=MB; после удвоения также CM=MD и CD=CM+MD.',
 'median_vertical':'Из своего удвоения медианы получить равенство вертикальных углов AMC и BMD.',
 'median_rays':'Переписать угол MAC как BAC, MBC как ABC: M лежит внутри AB.',
 'median_split':'Для медианы разбить ACB на ACM+MCB; после удвоения также CBD на CBM+MBD. Вторая формула использует исходную прямоугольность.',
 'equal_angles_sides':'Из невырожденного треугольника и равенства двух углов получить равенство противолежащих сторон.',
 'right_triangle_definition':'Из невырожденного треугольника и доказанного угла90° сформулировать соответствующую прямоугольность.'}


def construct(rule,entries,claim,response,introduced):
    if len(entries)!=1 or entries[0].fact.kind!='right_triangle':return False
    if rule=='construct_right_double' and claim.kind=='right_double':
        a,b,c,d=claim.data;new=(d,)
    elif rule=='construct_median_double' and claim.kind=='median_double':
        a,b,c,m,d=claim.data;new=(m,d)
    else:return False
    if entries[0].fact!=kernel.parse(f'right_triangle({a},{b},{c})',response) or not {a,b,c}<=introduced or len(set(new))!=len(new) or any(name in introduced or name not in response.get('freshPoints',[]) for name in new):return False
    introduced.update(new);return True


def rule(name,entries,claim,response):
    facts=[entry.fact for entry in entries]
    expected=lambda text:kernel.parse(text,response)
    if name=='right_triangle_definition' and len(facts)==2 and claim.kind=='right_triangle':
        a,b,c=claim.data
        return set(facts)=={expected(f'triangle({a},{b},{c})'),expected(ang(a,c,b)+'=90')}
    if name=='equal_angles_sides' and len(facts)==2:
        triangle=next((fact for fact in facts if fact.kind=='triangle'),None);eq=next((fact for fact in facts if fact.kind=='eq'),None)
        if triangle is None or eq is None:return False
        return any(eq==expected(ang(v,a,b)+'='+ang(a,b,v)) and claim==expected(length(v,a)+'='+length(v,b)) for v,a,b in itertools.permutations(triangle.data))
    if len(facts)!=1:return False
    fact=facts[0];texts=[]
    if fact.kind=='right_double':
        a,b,c,d=fact.data
        if name=='right_double_triangle':texts=[f'triangle({a},{b},{c})',f'triangle({a},{c},{d})',f'triangle({a},{b},{d})']
        if name=='right_double_halves':texts=[length(b,c)+'='+length(c,d),length(b,d)+'='+length(b,c)+'+'+length(c,d)]
        if name=='right_double_linear':texts=[ang(a,c,b)+'+'+ang(a,c,d)+'=180']
        if name=='right_double_split':texts=[ang(b,a,d)+'='+ang(b,a,c)+'+'+ang(c,a,d)]
    if fact.kind in ('median','median_double'):
        a,b,c,m=fact.data[:4];d=fact.data[4] if fact.kind=='median_double' else None
        if name=='median_aux_triangle':texts=[f'triangle({a},{m},{c})',f'triangle({b},{m},{c})']+([f'triangle({b},{m},{d})',f'triangle({d},{c},{b})'] if d else [])
        if name=='median_halves':texts=[length(a,m)+'='+length(b,m)]+([length(c,m)+'='+length(m,d),length(c,d)+'='+length(c,m)+'+'+length(m,d)] if d else [])
        if name=='median_vertical' and d:texts=[ang(a,m,c)+'='+ang(b,m,d)]
        if name=='median_rays':texts=[ang(m,a,c)+'='+ang(b,a,c),ang(m,b,c)+'='+ang(a,b,c)]
        if name=='median_split':texts=[ang(a,c,b)+'='+ang(a,c,m)+'+'+ang(m,c,b)]+([ang(c,b,d)+'='+ang(c,b,m)+'+'+ang(m,b,d)] if d else [])
    return any(claim==expected(text) for text in texts)


def make(i,j,mode):
    a,b,c,m,d=[name+str(10*i+j) for name in 'ABCMD'];ab,bc,ac,am,bm,cm,md,bd,ad,cd=[length(v,w) for v,w in ((a,b),(b,c),(a,c),(a,m),(b,m),(c,m),(m,d),(b,d),(a,d),(c,d))]
    A,B,C=ang(b,a,c),ang(a,b,c),ang(a,c,b)
    raw=[f'right_triangle({a},{b},{c})'];steps=[];fresh=[]
    def put(rule,refs,claim,weights=None):
        step={'rule':rule,'refs':refs,'claim':claim}
        if weights is not None:step['weights']=weights
        steps.append(step);return 's'+str(len(steps))
    rules=['copy','rearrange','reflexive','triangle_extract','right_angle','triangle_sum','polynomial_combine','congruence_SAS','cpctc','isosceles_angles','equal_angles_sides','right_triangle_definition']
    if mode=='acute_sum':
        triangle=put('triangle_extract',['g1'],f'triangle({a},{b},{c})');total=put('triangle_sum',[triangle],A+'+'+B+'+'+C+'=180');right=put('right_angle',['g1'],C+'=90');final=put('polynomial_combine',[total,right],A+'+'+B+'=90',['1','-1'])
        prompt='Выведи свойство дополнительных острых углов прямоугольного треугольника из суммы180° и данного прямого угла. Готовое acute_complement отключено.'
    elif mode in ('thirty','thirty_converse'):
        raw.append(A+'=30' if mode=='thirty' else ab+'=2*'+bc);fresh=[d]
        rules+=['construct_right_double','right_double_triangle','right_double_halves','right_double_linear','right_double_split']
        aux=put('construct_right_double',['g1'],f'right_double({a},{b},{c},{d})')
        original=put('right_double_triangle',[aux],f'triangle({a},{b},{c})');other=put('right_double_triangle',[aux],f'triangle({a},{d},{c})');large=put('right_double_triangle',[aux],f'triangle({a},{b},{d})')
        halves=put('right_double_halves',[aux],bc+'='+cd);right=put('right_angle',['g1'],C+'=90');adjacent=put('right_double_linear',[aux],C+'+'+ang(a,c,d)+'=180');secondright=put('polynomial_combine',[adjacent,right],ang(a,c,d)+'=90',['1','-1'])
        equalright=put('polynomial_combine',[right,secondright],C+'='+ang(a,c,d),['1','-1']);common=put('reflexive',[],ac+'='+ac)
        congruent=put('congruence_SAS',[original,other,halves,equalright,common],f'congruent({a},{b},{c},{a},{d},{c})')
        equallegs=put('cpctc',[congruent],ab+'='+ad);equalA=put('cpctc',[congruent],A+'='+ang(d,a,c));split=put('right_double_split',[aux],ang(b,a,d)+'='+A+'+'+ang(c,a,d))
        equalBD=put('isosceles_angles',[large,equallegs],ang(a,b,d)+'='+ang(b,d,a));total=put('triangle_sum',[large],ang(b,a,d)+'+'+ang(a,b,d)+'+'+ang(b,d,a)+'=180');partition=put('right_double_halves',[aux],bd+'='+bc+'+'+cd)
        if mode=='thirty':
            vertex=put('polynomial_combine',[split,equalA,'g2'],ang(b,a,d)+'=60',['1','-1','2'])
            atD=put('polynomial_combine',[total,vertex,equalBD],ang(b,d,a)+'=60',['1/2','-1/2','-1/2'])
            equalADangles=put('polynomial_combine',[vertex,atD],ang(b,a,d)+'='+ang(b,d,a),['1','-1'])
            side=put('equal_angles_sides',[large,equalADangles],bd+'='+ab)
            final=put('polynomial_combine',[side,halves,partition],ab+'=2*'+bc,['-1','-1','1'])
            prompt='Докажи: в прямоугольном треугольнике катет напротив30° равен половине гипотенузы. Удвой этот катет своим D, докажи SAS и нужные углы/стороны большого треугольника; Пифагор, тригонометрия и подобие недоступны.'
        else:
            side=put('polynomial_combine',[partition,'g2',halves],bd+'='+ab,['1','-1','-1'])
            equalDA=put('isosceles_angles',[large,side],ang(b,d,a)+'='+ang(b,a,d))
            vertex=put('polynomial_combine',[total,equalBD,equalDA],ang(b,a,d)+'=60',['1/3','-1/3','-2/3'])
            final=put('polynomial_combine',[split,equalA,vertex],A+'=30',['-1/2','1/2','1/2'])
            prompt='Докажи ОБРАТНОЕ: если катет прямоугольного равен половине гипотенузы, противолежащий угол30°. Не используй свойство30° как готовое обратное правило: удвой катет и обоснуй равностороннюю форму/половины угла.'
    elif mode=='median':
        fresh=[m,d];rules+=['construct_median_double','median_aux_triangle','median_halves','median_vertical','median_rays','median_split']
        aux=put('construct_median_double',['g1'],f'median_double({a},{b},{c},{m},{d})')
        first=put('median_aux_triangle',[aux],f'triangle({a},{m},{c})');second=put('median_aux_triangle',[aux],f'triangle({b},{m},{d})');halves=put('median_halves',[aux],am+'='+bm);double=put('median_halves',[aux],cm+'='+md);vertical=put('median_vertical',[aux],ang(a,m,c)+'='+ang(b,m,d))
        smallcong=put('congruence_SAS',[first,second,halves,double,vertical],f'congruent({a},{m},{c},{b},{m},{d})');side=put('cpctc',[smallcong],ac+'='+bd);angle=put('cpctc',[smallcong],ang(m,b,d)+'='+ang(m,a,c))
        rayA=put('median_rays',[aux],ang(m,a,c)+'='+A);rayB=put('median_rays',[aux],ang(c,b,m)+'='+B);split=put('median_split',[aux],ang(c,b,d)+'='+ang(c,b,m)+'+'+ang(m,b,d))
        original=put('triangle_extract',['g1'],f'triangle({a},{b},{c})');right=put('right_angle',['g1'],C+'=90');total=put('triangle_sum',[original],A+'+'+B+'+'+C+'=180');acute=put('polynomial_combine',[total,right],A+'+'+B+'=90',['1','-1'])
        otherRight=put('polynomial_combine',[split,angle,rayA,rayB,acute],ang(c,b,d)+'=90',['1','1','1','1','1']);equalright=put('polynomial_combine',[right,otherRight],C+'='+ang(c,b,d),['1','-1'])
        other=put('median_aux_triangle',[aux],f'triangle({d},{c},{b})');common=put('reflexive',[],bc+'='+bc);largecong=put('congruence_SAS',[original,other,side,common,equalright],f'congruent({a},{b},{c},{d},{c},{b})');diagonal=put('cpctc',[largecong],ab+'='+cd);partition=put('median_halves',[aux],cd+'='+cm+'+'+md)
        final=put('polynomial_combine',[diagonal,partition,double],ab+'=2*'+cm,['1','1','-1'])
        prompt='Докажи: медиана к гипотенузе прямоугольного треугольника равна половине гипотенузы. Самостоятельно введи середину M и удвоение CM до D; два SAS и разбиения углов должны дать равенство диагоналей. Теоремы прямоугольника8класса, Пифагор и окружность недоступны.'
    else:
        raw=[f'triangle({a},{b},{c})',f'median({a},{b},{c},{m})',cm+'='+am];rules+=['median_aux_triangle','median_halves','median_rays','median_split']
        first=put('median_aux_triangle',['g2'],f'triangle({a},{m},{c})');second=put('median_aux_triangle',['g2'],f'triangle({b},{m},{c})');halves=put('median_halves',['g2'],am+'='+bm);secondleg=put('polynomial_combine',['g3',halves],cm+'='+bm,['1','1'])
        isoA=put('isosceles_angles',[first,'g3'],ang(a,c,m)+'='+ang(m,a,c));isoB=put('isosceles_angles',[second,secondleg],ang(b,c,m)+'='+ang(m,b,c));rayA=put('median_rays',['g2'],ang(m,a,c)+'='+A);rayB=put('median_rays',['g2'],ang(m,b,c)+'='+B);split=put('median_split',['g2'],C+'='+ang(a,c,m)+'+'+ang(m,c,b))
        equality=put('polynomial_combine',[split,isoA,isoB,rayA,rayB],C+'='+A+'+'+B,['1','1','1','1','1']);total=put('triangle_sum',['g1'],A+'+'+B+'+'+C+'=180');final=put('polynomial_combine',[equality,total],C+'=90',['1/2','1/2'])
        prompt='Докажи ОБРАТНОЕ: если медиана CM равна половине AB (то есть CM=AM=BM), угол C прямой. Самостоятельно получи два равнобедренных треугольника, их углы и сумму180°; прямоугольность изначально НЕ дана.'
    if mode in ('thirty','thirty_converse'):
        radius=i+2;P={a:[0,math.sqrt(3)*radius],b:[radius,0],c:[0,0]}
    else:
        scale=i+2;t=(j+2)/(i+3);P={a:[0,0],b:[2*scale,0],c:[2*scale/(1+t*t),2*scale*t/(1+t*t)]}
        if mode=='median_converse':P[m]=[scale,0]
    response={'kind':'geometry_proof','mode':'metric','method':'direct','symbols':{'points':list(P)+fresh,'lines':[]},'freshPoints':fresh,'givens':[{'id':'g'+str(k+1),'fact':claim,'text':claim} for k,claim in enumerate(raw)],'goals':[steps[int(final[1:])-1]['claim']],'allowedRules':rules,'ruleHelp':{key:HELP[key] for key in rules},'geometryDiagram':{'type':'triangle','points':P,'segments':[{'from':a,'to':b},{'from':b,'to':c},{'from':c,'to':a}]+([{'from':c,'to':m}] if m in P else []),'notes':['Схема не заменяет доказательство: вывод общий и использует только формальные геометрические посылки.']}}
    prompt+=' Дано: '+', '.join(raw)+'. Цель: '+response['goals'][0]+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':[final]},ensure_ascii=False),'hints':['Здесь достаточно суммы углов, свойств равнобедренного и равенства SAS. У вспомогательной конструкции получай только её определения: равные отложенные отрезки, направления, вертикальные и составные углы.','Обратное утверждение имеет другие данные; доказываемый угол или свойство нельзя добавить как посылку.'],'solution':['Доказательство синтетическое: ни координатная формула расстояния, ни Пифагор, ни последующие признаки подобия не применяются.',*['s'+str(k+1)+': '+s['claim']+' ['+s['rule']+'; '+', '.join(s['refs'])+']'+(' множители: '+'; '.join(s['weights']) if s.get('weights') else '') for k,s in enumerate(steps)]]}


def acute_sum(i,j):return make(i,j,'acute_sum')
def thirty(i,j):return make(i,j,'thirty')
def thirty_converse(i,j):return make(i,j,'thirty_converse')
def median(i,j):return make(i,j,'median')
def median_converse(i,j):return make(i,j,'median_converse')
BODY=material('Докажи свойства прямоугольного треугольника и ОБРАТНЫЕ утверждения средствами7класса.',('Сумма острых углов90° следует из суммы180° и данного прямого угла. Готовое правило дополнительных углов отключено в первой семье.', 'Для свойства30° удвой катет напротив этого угла за вершину прямого угла. Два малых треугольника равны по SAS; у большого равны боковые стороны, а угол вершины60°, поэтому он равносторонний.', 'Обратное свойство начинается с половины гипотенузы, а не с30°. То же удвоение даёт большой равносторонний треугольник; SAS делит его угол60° пополам.', 'Для медианы к гипотенузе отрази прямую вершину относительно середины M гипотенузы: D на противоположном луче MD, MD=MC. По SAS AMC≅BMD. Направления медианы и сумма острых углов дают второй прямой угол CBD. Второй SAS ABC≅DCB даёт AB=CD=2CM.', 'Обратно, CM=AM=BM делает AMC и BMC равнобедренными. Две части угла C равны углам A и B, значит C=A+B. Вместе с A+B+C=180° получаем C=90°.', 'Все конструкции и равенства вводятся своими шагами. Проверяется ограниченный формальный синтетический вывод, а не произвольный текст.'),(('Почему катет напротив30° — половина гипотенузы?','Удвой BC до BD через C. ABC и ADC равны SAS, поэтому AB=AD и угол BAD=60°.','Равнобедренный ABD имеет оба угла при основании60°, значит AB=BD.','Так как BD=BC+CD=2BC, получаем AB=2BC.'),('Почему обратное свойство медианы даёт прямой угол?','M — середина AB и CM=AM, поэтому CM=AM=BM.','Из равнобедренных AMC и BMC получи ACM=MAC=A и BCM=MBC=B. Сложи части угла C: C=A+B.','В общей сумме A+B+C=180° замени A+B на C: 2C=180°, C=90°.')),(('В обратном утверждении заранее использую прямой угол.','Он является целью; исходно дан только треугольник, медиана и равенство длин.'),('Считаю медиану половиной любой стороны.','Свойство относится к гипотенузе при прямом противоположном угле.'),('Использую Пифагор вместо доказательства7класса.','Здесь достаточно SAS и углов; это правило недоступно.')),(('Сумма острых углов?','90°.'),('Обратное к свойству30°?','Половине гипотенузы противолежит угол30°.'),('CM=AM=BM что означает для C?','Прямой угол при условии, что M — середина AB.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Свойства прямоугольного и обратные','title':'30°, медиана и обратные: своё доказательство','description':BODY['intro'],'formula':'','lesson':BODY,'order':369,'sat':'','satReady':False,'prerequisites':['g7-authored-special-triangle-properties','g7-authored-triangle-congruence']}]
FAMILIES={TOPIC_ID:(acute_sum,thirty,thirty_converse,median,median_converse)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':'7.1.1.27','topic':TOPIC_ID,'status':'F','evidence':'Самостоятельные общие синтетические выводы суммы острых углов90°, катета напротив30°=половина гипотенузы и обратного, медианы к гипотенузе=половина и обратного. Собственные удвоения отрезков, SAS, CPCTC, равнобедренные и суммы/разбиения углов; Пифагор, координатное расстояние, прямоугольник8класса и подобие не используются.'}]
