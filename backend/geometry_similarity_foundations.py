"""General authored AA/SAS/SSS proofs and right-triangle special criteria."""
import json
from .curriculum_extensions import material
from .geometry_logic_stage4 import ang, length
from .geometry_metric_curriculum import HELP as METRIC_HELP

TOPIC_ID='g9-authored-similarity-foundations';LEGACY_LESSONS={}
HELP={**METRIC_HELP,
 'construct_scaled':'Из двух треугольников ввести scaled_copy(D,E,F,A,B,G,H): новые G на луче DE с DG=AB и H на луче DF с GH∥EF. Строго положительная длина даёт существование; готового подобия в посылке нет.',
 'scaled_triangle':'Для собственной масштабной конструкции получить невырожденный DGH.',
 'scaled_base':'Для собственной конструкции получить DG=AB.',
 'scaled_angles':'Использовать направления лучей и параллельность GH∥EF для любой пары соответствующих углов DEF и DGH.',
 'scaled_products':'Общий Фалес для двух лучей и параллельных даёт DE·DH=DF·DG или DE·GH=EF·DG; подобие не предполагалось.',
 'scaled_right':'Из собственной масштабной конструкции и прямоугольности исходного DEF получить прямоугольность соответствующего DGH.',
 'congruence_ASA':'Два невырожденных треугольника, две пары углов и сторона между ними с указанным соответствием.',
 'congruence_SAS':'Два треугольника, две пары равных сторон и равенство углов МЕЖДУ ними.',
 'congruence_SSS':'Два треугольника и три пары соответствующих равных сторон.',
 'similarity_definition':'Из своего равенства ABC≅DGH и своей масштабной конструкции DGH получить ABC∼DEF: углы совпадают, все стороны имеют один положительный масштаб по Фалесу. Это определение, а не готовый доказываемый признак.'}


def make(i,j,mode):
    a,b,c,d,e,f,g,h=[name+str(10*i+j) for name in 'ABCDEFGH']
    ab,ac,bc,de,df,ef=[length(x,y) for x,y in ((a,b),(a,c),(b,c),(d,e),(d,f),(e,f))]
    dg,dh,gh=length(d,g),length(d,h),length(g,h)
    aa,bb,dd,ee=ang(b,a,c),ang(a,b,c),ang(e,d,f),ang(d,e,f)
    raw=[f'triangle({a},{b},{c})',f'triangle({d},{e},{f})'];steps=[]
    def put(rule,refs,claim,weights=None):
        step={'rule':rule,'refs':refs,'claim':claim}
        if weights is not None:step['weights']=weights
        steps.append(step);return 's'+str(len(steps))
    first,second='g1','g2';angleA=angleB=None
    criterion='AA' if mode in ('aa','right_acute') else 'SAS' if mode in ('sas','right_legs') else 'SSS'
    if mode=='aa':raw.extend((aa+'='+dd,bb+'='+ee));angleA,angleB='g3','g4'
    elif mode=='sas':raw.extend((ab+'*'+df+'='+ac+'*'+de,aa+'='+dd));angleA='g4'
    elif mode=='sss':raw.extend((ab+'*'+df+'='+ac+'*'+de,ab+'*'+ef+'='+bc+'*'+de))
    else:
        rightfirst=f'right_triangle({a},{b},{c})' if mode!='right_legs' else f'right_triangle({b},{c},{a})'
        rightsecond=f'right_triangle({d},{e},{f})' if mode!='right_legs' else f'right_triangle({e},{f},{d})'
        raw=[rightfirst,rightsecond]
        first=put('triangle_extract',['g1'],f'triangle({a},{b},{c})');second=put('triangle_extract',['g2'],f'triangle({d},{e},{f})')
        if mode=='right_acute':
            raw.append(aa+'='+dd);angleA='g3'
            one=put('acute_complement',['g1'],aa+'+'+bb+'=90');two=put('acute_complement',['g2'],dd+'+'+ee+'=90')
            angleB=put('polynomial_combine',[one,two,'g3'],bb+'='+ee,['1','-1','-1'])
        else:
            raw.append(ab+'*'+df+'='+ac+'*'+de)
            if mode=='right_legs':
                one=put('right_angle',['g1'],aa+'=90');two=put('right_angle',['g2'],dd+'=90');angleA=put('polynomial_combine',[one,two],aa+'='+dd,['1','-1'])
    aux=put('construct_scaled',[first,second],f'scaled_copy({d},{e},{f},{a},{b},{g},{h})')
    small=put('scaled_triangle',[aux],f'triangle({d},{g},{h})');base=put('scaled_base',[aux],dg+'='+ab)
    if criterion=='AA':
        da=put('scaled_angles',[aux],dd+'='+ang(g,d,h));db=put('scaled_angles',[aux],ee+'='+ang(d,g,h))
        matchA=put('polynomial_combine',[angleA,da],aa+'='+ang(g,d,h),['1','1']);matchB=put('polynomial_combine',[angleB,db],bb+'='+ang(d,g,h),['1','1'])
        congruent=put('congruence_ASA',[first,small,matchA,matchB,base],f'congruent({a},{b},{c},{d},{g},{h})')
    else:
        positive=put('positive_length',[second],de+'>0')
        proportion=put('scaled_products',[aux],de+'*'+dh+'='+df+'*'+dg)
        multiplied=put('polynomial_combine',['g3',proportion,base],de+'*('+dh+'-'+ac+')=0',['1','1',df])
        sideAC=put('cancel_positive',[multiplied,positive],dh+'='+ac)
        if criterion=='SAS':
            da=put('scaled_angles',[aux],dd+'='+ang(g,d,h));matchA=put('polynomial_combine',[angleA,da],aa+'='+ang(g,d,h),['1','1'])
            congruent=put('congruence_SAS',[first,small,base,sideAC,matchA],f'congruent({a},{b},{c},{d},{g},{h})')
        elif mode=='right_hypotenuse_leg':
            smallright=put('scaled_right',[aux,'g2'],f'right_triangle({d},{g},{h})')
            originalpy=put('pythagoras',['g1'],ac+'^2+'+bc+'^2='+ab+'^2');smallpy=put('pythagoras',[smallright],dh+'^2+'+gh+'^2='+dg+'^2')
            square=put('polynomial_combine',[originalpy,smallpy,base,sideAC],bc+'^2='+gh+'^2',['1','-1','-('+dg+'+'+ab+')',dh+'+'+ac])
            positive1=put('positive_length',[first],bc+'>0');positive2=put('positive_length',[small],gh+'>0');sideBC=put('positive_square_root',[square,positive1,positive2],bc+'='+gh)
            congruent=put('congruence_SSS',[first,small,base,sideAC,sideBC],f'congruent({a},{b},{c},{d},{g},{h})')
        else:
            proportion2=put('scaled_products',[aux],de+'*'+gh+'='+ef+'*'+dg)
            multiplied2=put('polynomial_combine',['g4',proportion2,base],de+'*('+gh+'-'+bc+')=0',['1','1',ef])
            sideBC=put('cancel_positive',[multiplied2,positive],gh+'='+bc)
            congruent=put('congruence_SSS',[first,small,base,sideAC,sideBC],f'congruent({a},{b},{c},{d},{g},{h})')
    final=put('similarity_definition',[congruent,aux],f'similar({a},{b},{c},{d},{e},{f})')
    rules=['construct_scaled','scaled_triangle','scaled_base','scaled_angles','scaled_products','congruence_'+('ASA' if criterion=='AA' else criterion),'similarity_definition','polynomial_combine','cancel_positive','positive_length','copy','rearrange']
    if mode.startswith('right_'):rules+=['triangle_extract','right_angle','acute_complement']
    if mode=='right_hypotenuse_leg':rules+=['scaled_right','pythagoras','positive_square_root']
    x=2+j;y=2+i;shift=15+i
    if mode=='right_legs':P={a:[0,0],b:[x,0],c:[0,y]}
    elif mode.startswith('right_'):P={a:[0,0],b:[x,0],c:[x/(1+(y/x)**2),y/(1+(y/x)**2)]}
    else:P={a:[0,0],b:[x,0],c:[(i-j)/3,y]}
    scale=(i+2)/(j+3);P.update({d:[shift,0],e:[shift+scale*P[b][0],scale*P[b][1]],f:[shift+scale*P[c][0],scale*P[c][1]]})
    title={'aa':'AA: два угла','sas':'SAS: две пропорциональные стороны и угол МЕЖДУ ними','sss':'SSS: три пропорциональные стороны','right_acute':'прямоугольные: один равный острый угол','right_legs':'прямоугольные: два пропорциональных катета','right_hypotenuse_leg':'прямоугольные: пропорциональные гипотенуза и катет'}[mode]
    response={'kind':'geometry_proof','mode':'metric','proofDomain':'similarity_foundations','method':'direct','symbols':{'points':list(P)+[g,h],'lines':[]},'freshPoints':[g,h],'givens':[{'id':'g'+str(k+1),'fact':claim,'text':claim} for k,claim in enumerate(raw)],'goals':[f'similar({a},{b},{c},{d},{e},{f})'],'allowedRules':rules,'ruleHelp':{key:HELP[key] for key in rules},'geometryDiagram':{'type':'triangle','points':P,'segments':[{'from':v,'to':w} for v,w in ((a,b),(b,c),(c,a),(d,e),(e,f),(f,d))],'notes':['Координаты только иллюстрируют две фигуры. Доказательство относится к произвольным треугольникам с данными формальными предпосылками.']}}
    prompt='Самостоятельно докажи признак '+title+'. Построй свою вспомогательную копию второй фигуры с базой, равной первой. Используй Фалеса и ранее доказанное равенство треугольников, а НЕ готовый признак подобия. Отношения задаются перекрёстными произведениями; сокращаемые длины строго положительны. Дано: '+', '.join(raw)+'. Цель: '+response['goals'][0]+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':[final]},ensure_ascii=False),'hints':['Для AA нужно ASA равенство с масштабной вспомогательной фигурой; для SAS и SSS сначала восстанови её соответствующие стороны из Фалеса.','Положительность DE нужна при сокращении; прямоугольный признак по гипотенузе и катету восстанавливает третий катет через Пифагора и положительный корень.'],'solution':['Фалес и параллельность обосновывают масштабную конструкцию без признаков подобия. Собственное равенство с вспомогательной фигурой затем даёт определение подобия.',*['s'+str(k+1)+': '+s['claim']+' ['+s['rule']+'; '+', '.join(s['refs'])+']'+(' множители: '+'; '.join(s['weights']) if s.get('weights') else '') for k,s in enumerate(steps)]]}


def aa(i,j):return make(i,j,'aa')
def sas(i,j):return make(i,j,'sas')
def sss(i,j):return make(i,j,'sss')
def right_acute(i,j):return make(i,j,'right_acute')
def right_legs(i,j):return make(i,j,'right_legs')
def right_hypotenuse_leg(i,j):return make(i,j,'right_hypotenuse_leg')
BODY=material('Докажи сами признаки подобия, сведя их к Фалесу и равенству со своей вспомогательной фигурой.',('Вспомогательная DGH строится так: G на луче DE, DG=AB, GH∥EF, H на луче DF. Существование при положительных сторонах и отношения DE·DH=DF·DG, DE·GH=EF·DG следуют из общего Фалеса; подобие не используется как посылка.', 'Для AA параллельные дают равенство двух углов DGH и DEF; вместе с данными это два угла ABC. По ASA ABC≅DGH.', 'Для SAS отношение AB·DF=AC·DE и Фалес дают DE(DH−AC)=0 после собственного умножения равенства DG=AB на DF. Из DE>0 следует DH=AC. Угол между соответствующими сторонами равен, поэтому SAS.', 'Для SSS аналогично получаются DH=AC и GH=BC; после равенства DG=AB применяется SSS.', 'Равенство ABC≅DGH означает равенство соответствующих углов и сторон. Для DGH и DEF уже известны один положительный масштаб и углы из конструкции: это определение подобия, а не готовый доказываемый признак.', 'Для прямоугольных один острый угол даёт второй через сумму90°. Два катета — SAS при равных прямых углах. Гипотенуза и катет — восстановление второго катета через Пифагора, положительный корень, затем SSS.', 'Множители polynomial_combine вводятся самостоятельно через точку с запятой. Нельзя сокращать неизвестную длину без положительности или ссылаться на готовый AA/SAS/SSS подобия. Язык ограничен32шагами.'),(('Докажи SAS подобия.','Из двух данных треугольников построй scaled_copy(D,E,F,A,B,G,H). Получи DG=AB и DE·DH=DF·DG.','Дано AB·DF=AC·DE. Сложи его с равенством Фалеса и умноженным на DF равенством DG−AB=0: DE(DH−AC)=0. Из DE>0 получи DH=AC.','Параллельность даёт ∠GDH=∠EDF. Данный равный угол и две стороны дают ABC≅DGH по SAS; масштабная конструкция и равенство дают ABC∼DEF.'),('Докажи AA подобия.','Построй ту же масштабную фигуру DGH с DG=AB.','Из параллельности и лучей её углы D,G равны углам D,E исходной DEF, а по данным — углам A,B фигуры ABC.','Два угла и заключённая сторона дают ASA равенство ABC≅DGH. Перенеси уже доказанные конструкцией углы и отношения к DEF.')),(('Для SAS беру угол не между сторонами.','Такого равенства треугольников не следует; SSA может быть неоднозначным.'),('Применяю подобие к его собственному доказательству.','Используй Фалеса и равенство с вспомогательной фигурой.'),('Сокращаю без DE>0.','Докажи положительность невырожденной стороны отдельным шагом.')),(('На что сводится AA?','На ASA равенство с масштабной фигурой.'),('Правые углы без других данных достаточны?','Нет, разные острые углы дают разные формы.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Самостоятельные признаки подобия','title':'Докажи AA, SAS, SSS и прямоугольные признаки','description':BODY['intro'],'formula':'','lesson':BODY,'order':368,'sat':'','satReady':False,'prerequisites':['g9-triangle-similarity-certificates','g8-universal-thales-proportions']}]
FAMILIES={TOPIC_ID:(aa,sas,sss,right_acute,right_legs,right_hypotenuse_leg)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*6}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Общие авторские доказательства трёх признаков AA/SAS/SSS через собственную масштабную вспомогательную фигуру, Фалеса и доказанное равенство ASA/SAS/SSS, без готовых признаков подобия. Прямоугольные случаи: острый угол, два катета, гипотенуза/катет с собственным восстановлением второго катета через Пифагора и положительный корень. Каждый множитель, соответствие, сокращение и итоговая ссылка авторские; прежние полные конкретные сертификаты и ложные SSA сохраняют применение.'} for code in ('9.1.4.14','9.1.4.15')]
