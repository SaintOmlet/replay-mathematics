"""General, learner-authored right-triangle metric proofs in a bounded language."""
import json
import math

from .curriculum_extensions import material
from .geometry_logic_stage4 import ang, length

TOPIC_ID='g8-authored-right-triangle-metric-proofs'
LEGACY_LESSONS={}
HELP={
 'copy':'Переписать один равносильный факт.', 'rearrange':'Переписать равносильное равенство.',
 'construct_height':'Из right_triangle(A,B,C) самостоятельно ввести altitude(A,B,C,H): H — новая внутренняя проекция C на гипотенузу AB.',
 'construct_equilateral_height':'Из equilateral(A,B,C) ввести eq_altitude(A,B,C,H): H — новая середина AB и основание высоты C.',
 'triangle_extract':'Получить невырожденный треугольник исходной фигуры или одной из двух частей высоты.',
 'height_right':'Из собственной высоты получить прямоугольность ACH или BCH с прямым углом H.',
 'right_angle':'Из right_triangle(A,B,C) получить ang(A,C,B)=90.',
 'acute_complement':'Сумма двух острых углов прямоугольного треугольника равна 90.',
 'height_rays':'Внутренняя проекция не меняет лучи AB и BA при записи углов A и B.',
 'height_partition':'Записать AB=AH+HB для внутренней проекции.',
 'similar_AA':'Два невырожденных треугольника и два равенства соответствующих углов обосновывают подобие с указанным соответствием.',
 'similar_products':'Из своего подобия получить перекрёстное произведение соответствующих сторон.',
 'polynomial_combine':'Сложить указанные исходные равенства с собственными ПОЛИНОМИАЛЬНЫМИ множителями в порядке ссылок. Разделяй множители точкой с запятой: запятые внутри len(A,B) сохраняются.',
 'positive_length':'Длина стороны доказанного невырожденного треугольника положительна.',
 'positive_constant':'Положительная рациональная константа, sqrt(2), sqrt(3) или их положительное произведение.',
 'positive_product':'Из двух положительных выражений получить положительность их произведения.',
 'cancel_positive':'Сократить доказанное равенство на отдельное доказанное строго положительное выражение; нужны обе ссылки.',
 'positive_square_root':'Из u²=v², u>0, v>0 вывести u=v. Все три посылки обязательны.',
 'pythagoras':'Применить уже доказанную теорему Пифагора (в семье доказательства самой теоремы это правило отключено).',
 'trig_definition':'Определение sin/cos/tg/ctg острого угла данного прямоугольного треугольника, записанное перекрёстным произведением.',
 'trig_positive':'Все четыре функции острого угла прямоугольного треугольника положительны.',
 'isosceles_angles':'Из треугольника и равенства двух его сторон получить равенство противолежащих углов.',
 'equilateral_half':'В собственной высоте равностороннего треугольника гипотенуза малой части равна удвоенной половине основания.',
 'equilateral_angles':'Углы равностороннего треугольника по 60; собственная высота делит угол вершины пополам: 30 и 60 в частях.'
}


def task(i,j,mode):
    a,b,c,h='A'+str(i),'B'+str(j),'C'+str(10*i+j),'H'+str(10*i+j)
    hyp,x,y,p,q,z=length(a,b),length(a,c),length(b,c),length(a,h),length(b,h),length(c,h)
    alpha,beta=ang(b,a,c),ang(a,b,c)
    steps=[]
    def put(rule,refs,claim,weights=None):
        value={'rule':rule,'refs':refs,'claim':claim}
        if weights is not None:value['weights']=weights
        steps.append(value);return 's'+str(len(steps))
    rules=list(HELP);raw=[f'right_triangle({a},{b},{c})'];fresh=[h]
    height=None
    def add_height():
        nonlocal height
        if height is None:height=put('construct_height',['g1'],f'altitude({a},{b},{c},{h})')
        return height
    def projection(first):
        height=add_height();v,w=(a,b) if first else (b,a);leg=x if first else y;projection=p if first else q
        small=put('height_right',[height],f'right_triangle({v},{c},{h})')
        t1=put('triangle_extract',['g1'],f'triangle({v},{w},{c})');t2=put('triangle_extract',[small],f'triangle({v},{c},{h})')
        r1=put('right_angle',['g1'],ang(v,c,w)+'=90');r2=put('right_angle',[small],ang(v,h,c)+'=90')
        eq=put('polynomial_combine',[r1,r2],ang(v,c,w)+'='+ang(v,h,c),['1','-1'])
        common=put('height_rays',[height],ang(w,v,c)+'='+ang(h,v,c))
        similar=put('similar_AA',[t1,t2,eq,common],f'similar({v},{w},{c},{v},{c},{h})')
        return put('similar_products',[similar],leg+'^2='+hyp+'*'+projection)
    if mode in ('pythagoras','projections'):
        first=projection(True);second=projection(False)
        if mode=='pythagoras':
            partition=put('height_partition',[height],p+'+'+q+'='+hyp)
            final=[put('polynomial_combine',[first,second,partition],x+'^2+'+y+'^2='+hyp+'^2',['1','1',hyp])]
            rules.remove('pythagoras');prompt='Самостоятельно докажи теорему Пифагора для произвольного прямоугольного треугольника через СВОЮ высоту и ДВА подобия. Готовая теорема и готовые проекционные формулы недоступны.'
        else:
            final=[first,second];prompt='Докажи ОБЕ проекционные формулы катетов через собственную высоту и самостоятельно обоснованные подобия. Готовые метрические формулы не даны.'
    elif mode=='height_product':
        height=add_height();r1=put('height_right',[height],f'right_triangle({a},{c},{h})');r2=put('height_right',[height],f'right_triangle({b},{c},{h})')
        t1=put('triangle_extract',[r1],f'triangle({a},{c},{h})');t2=put('triangle_extract',[r2],f'triangle({c},{b},{h})')
        z1=put('right_angle',[r1],ang(a,h,c)+'=90');z2=put('right_angle',[r2],ang(b,h,c)+'=90')
        eq1=put('polynomial_combine',[z1,z2],ang(a,h,c)+'='+ang(b,h,c),['1','-1'])
        complement1=put('acute_complement',['g1'],alpha+'+'+beta+'=90');complement2=put('acute_complement',[r2],ang(c,b,h)+'+'+ang(b,c,h)+'=90')
        ray1=put('height_rays',[height],beta+'='+ang(h,b,c));ray2=put('height_rays',[height],alpha+'='+ang(h,a,c))
        eq2=put('polynomial_combine',[complement1,complement2,ray1,ray2],ang(h,a,c)+'='+ang(b,c,h),['1','-1','-1','-1'])
        sim=put('similar_AA',[t1,t2,eq1,eq2],f'similar({a},{c},{h},{c},{b},{h})')
        final=[put('similar_products',[sim],z+'^2='+p+'*'+q)]
        prompt='Докажи h²=pq из собственного подобия ДВУХ малых треугольников. Равенство острых углов также нужно получить, используя суммы 90° и направления лучей.'
    elif mode in ('identity','ratios','reciprocal','tangent_identity','cotangent_identity'):
        fresh=[];f={name:alpha.replace('ang',name) for name in ('sin','cos','tg','ctg')}
        if mode in ('identity','tangent_identity','cotangent_identity'):
            si=put('trig_definition',['g1'],f['sin']+'*'+hyp+'='+y);co=put('trig_definition',['g1'],f['cos']+'*'+hyp+'='+x)
            py=put('pythagoras',['g1'],x+'^2+'+y+'^2='+hyp+'^2')
            multiple=put('polynomial_combine',[si,co,py],hyp+'^2*('+f['sin']+'^2+'+f['cos']+'^2-1)=0',[f['sin']+'*'+hyp+'+'+y,f['cos']+'*'+hyp+'+'+x,'1'])
            pos=put('positive_length',['g1'],hyp+'>0');poscopy=put('copy',[pos],hyp+'>0');square=put('positive_product',[pos,poscopy],hyp+'^2>0')
            unit=put('cancel_positive',[multiple,square],f['sin']+'^2+'+f['cos']+'^2=1')
            final=[unit];prompt='Выведи sin²α+cos²α=1 из определений и теоремы Пифагора. Деление на квадрат гипотенузы нужно обосновать отдельной положительностью.'
            if mode in ('tangent_identity','cotangent_identity'):
                name='tg' if mode=='tangent_identity' else 'ctg';num='sin' if name=='tg' else 'cos';den='cos' if name=='tg' else 'sin';side=x if name=='tg' else y;opposite=y if name=='tg' else x
                definition=put('trig_definition',['g1'],f[name]+'*'+side+'='+opposite)
                numerator=si if num=='sin' else co;denominator=co if den=='cos' else si
                mult=put('polynomial_combine',[denominator,definition,numerator],hyp+'*('+f[name]+'*'+f[den]+'-'+f[num]+')=0',[f[name],'1','-1'])
                ratio=put('cancel_positive',[mult,pos],f[name]+'*'+f[den]+'='+f[num])
                poly=put('polynomial_combine',[unit,ratio],f[den]+'^2*(1+'+f[name]+'^2)=1',['1','('+f[name]+'*'+f[den]+'+'+f[num]+')'])
                final=[poly];prompt='Докажи '+('cos²α(1+tg²α)=1' if name=='tg' else 'sin²α(1+ctg²α)=1')+' из определений и Пифагора. Промежуточное основное тождество и отношение также выводятся своими шагами.'
        elif mode=='ratios':
            si=put('trig_definition',['g1'],f['sin']+'*'+hyp+'='+y);co=put('trig_definition',['g1'],f['cos']+'*'+hyp+'='+x);pos=put('positive_length',['g1'],hyp+'>0');final=[]
            for name,num,den,side,opposite,ns,ds in [('tg','sin','cos',x,y,si,co),('ctg','cos','sin',y,x,co,si)]:
                definition=put('trig_definition',['g1'],f[name]+'*'+side+'='+opposite)
                mult=put('polynomial_combine',[ds,definition,ns],hyp+'*('+f[name]+'*'+f[den]+'-'+f[num]+')=0',[f[name],'1','-1'])
                final.append(put('cancel_positive',[mult,pos],f[name]+'*'+f[den]+'='+f[num]))
            prompt='Выведи ОБА отношения tgα·cosα=sinα и ctgα·sinα=cosα из определений, не предполагая их заранее. Сокращение гипотенузы требует положительности.'
        else:
            ta=put('trig_definition',['g1'],f['tg']+'*'+x+'='+y);ct=put('trig_definition',['g1'],f['ctg']+'*'+y+'='+x)
            mult=put('polynomial_combine',[ta,ct],x+'*('+f['tg']+'*'+f['ctg']+'-1)=0',[f['ctg'],'1'])
            pos=put('positive_length',['g1'],x+'>0');final=[put('cancel_positive',[mult,pos],f['tg']+'*'+f['ctg']+'=1')]
            prompt='Выведи tgα·ctgα=1 непосредственно из определений. Явно докажи положительность сокращаемого катета.'
    else:
        # Values follow from a general isosceles right or equilateral triangle,
        # never from numerical coordinates in the display.
        special45=mode=='special45';target30=mode=='special30'
        if special45:
            fresh=[];raw.append(x+'='+y);leg=x;den=hyp;other=y
            py=put('pythagoras',['g1'],x+'^2+'+y+'^2='+hyp+'^2')
            sq=put('polynomial_combine',[py,'g2'],hyp+'^2=2*'+leg+'^2',['-1','-('+x+'+'+y+')'])
            ph=put('positive_length',['g1'],hyp+'>0');pl=put('positive_length',['g1'],leg+'>0');root=put('positive_constant',[],'sqrt(2)>0');prod=put('positive_product',[root,pl],'sqrt(2)*'+leg+'>0')
            relation=put('positive_square_root',[sq,ph,prod],hyp+'=sqrt(2)*'+leg)
            tri=put('triangle_extract',['g1'],f'triangle({a},{b},{c})')
            angles=put('isosceles_angles',[tri,'g2'],alpha+'='+beta)
            complement=put('acute_complement',['g1'],alpha+'+'+beta+'=90')
            put('polynomial_combine',[angles,complement],alpha+'=45',['1/2','1/2'])
            acute=alpha;denfactor={'sin':'sqrt(2)','cos':'sqrt(2)','tg':'1','ctg':'1'};numfactor={'sin':'1','cos':'1','tg':'1','ctg':'1'}
            relationleg=put('copy',['g2'],y+'='+leg)
            substitutions={hyp:(relation,'sqrt(2)'),y:(relationleg,'1')};angle_note='45°'
        else:
            raw=[f'equilateral({a},{b},{c})'];height=put('construct_equilateral_height',['g1'],f'eq_altitude({a},{b},{c},{h})');small=put('height_right',[height],f'right_triangle({a},{c},{h})')
            relationhyp=put('equilateral_half',[height],x+'=2*'+p)
            py=put('pythagoras',[small],p+'^2+'+z+'^2='+x+'^2')
            sq=put('polynomial_combine',[py,relationhyp],z+'^2=3*'+p+'^2',['1',x+'+2*'+p])
            ph=put('positive_length',[small],z+'>0');pl=put('positive_length',[small],p+'>0');root=put('positive_constant',[],'sqrt(3)>0');prod=put('positive_product',[root,pl],'sqrt(3)*'+p+'>0')
            relation=put('positive_square_root',[sq,ph,prod],z+'=sqrt(3)*'+p)
            acute=ang(a,c,h) if target30 else ang(h,a,c);put('equilateral_angles',[height],acute+('=30' if target30 else '=60'))
            leg=p;den=x;other=z;substitutions={x:(relationhyp,'2'),z:(relation,'sqrt(3)')}
            denfactor={'sin':'2','cos':'2','tg':('sqrt(3)' if target30 else '1'),'ctg':('1' if target30 else 'sqrt(3)')}
            numfactor={'sin':('1' if target30 else 'sqrt(3)'),'cos':('sqrt(3)' if target30 else '1'),'tg':('1' if target30 else 'sqrt(3)'),'ctg':('sqrt(3)' if target30 else '1')};angle_note='30°' if target30 else '60°'
        final=[];givenref='g1' if special45 else small
        for name in ('sin','cos','tg','ctg'):
            f=acute.replace('ang',name)
            opposite=(other if special45 else p if target30 else z);adjacent=(leg if special45 else z if target30 else p)
            d=den if name in ('sin','cos') else adjacent if name=='tg' else opposite
            n=opposite if name in ('sin','tg') else adjacent
            definition=put('trig_definition',[givenref],f+'*'+d+'='+n)
            refs=[definition];weights=['1']
            if d!=leg:refs.append(substitutions[d][0]);weights.append('-'+f)
            if n!=leg:
                refs.append(substitutions[n][0]);weights.append('1')
            goal=denfactor[name]+'*'+f+'='+numfactor[name]
            mult=put('polynomial_combine',refs,leg+'*('+denfactor[name]+'*'+f+'-'+numfactor[name]+')=0',weights)
            final.append(put('cancel_positive',[mult,pl],goal))
        prompt='Выведи ВСЕ четыре точных тригонометрических значения угла '+angle_note+' через '+('общий равнобедренный прямоугольный треугольник' if special45 else 'свою высоту общего равностороннего треугольника')+'. В ответе допустимо перекрёстное выражение значения, например sqrt(3)*tg(...)=1. Знак корня и сокращение длины обоснуй.'
    goals=[steps[int(ref[1:])-1]['claim'] for ref in final]
    width=3+j;height=2+i
    if mode.startswith('special') and mode!='special45':points={a:[0,0],b:[2*width,0],c:[width,width*math.sqrt(3)]}
    else:
        # C lies on the circle with AB as diameter; special45 has equal legs.
        t=1 if mode=='special45' else (i+2)/(j+3);points={a:[0,0],b:[2*width,0],c:[2*width/(1+t*t),2*width*t/(1+t*t)]}
    response={'kind':'geometry_proof','mode':'metric','method':'direct','symbols':{'points':list(points)+fresh,'lines':[]},'freshPoints':fresh,'givens':[{'id':'g'+str(k+1),'fact':text,'text':text} for k,text in enumerate(raw)],'goals':goals,'allowedRules':rules,'ruleHelp':{r:HELP[r] for r in rules},'geometryDiagram':{'type':'triangle','points':points,'segments':[{'from':a,'to':b},{'from':b,'to':c},{'from':c,'to':a}],'notes':['Рисунок — только схема. Доказательство относится к произвольным данным фигурам, а не к измерению картинки.']}}
    return {'ru':prompt+' Обозначения: '+', '.join(list(points)+fresh)+'. Дано: '+', '.join(raw)+'. Цели: '+'; '.join(goals)+'.','en':prompt,'response':response,'answer':json.dumps({'steps':steps,'final':final},ensure_ascii=False),'hints':['Каждая ссылка относится к исходному факту g или уже введённому шагу s. Свой выбор соответствия вершин проверяется.', 'Полиномиальные множители вводи сам; при сокращении и извлечении корня нужна отдельная строгая положительность.'],'solution':['Доказательство является общим формальным выводом, координаты схемы не используются.', *['s'+str(k+1)+': '+s['claim']+' ['+s['rule']+'; '+', '.join(s['refs'])+']'+(' множители: '+'; '.join(s['weights']) if s.get('weights') else '') for k,s in enumerate(steps)]]}


def pythagoras(i,j):return task(i,j,'pythagoras')
def projections(i,j):return task(i,j,'projections')
def height_product(i,j):return task(i,j,'height_product')
def identity(i,j):return task(i,j,'identity')
def ratios(i,j):return task(i,j,'ratios')
def reciprocal(i,j):return task(i,j,'reciprocal')
def tangent_identity(i,j):return task(i,j,'tangent_identity')
def cotangent_identity(i,j):return task(i,j,'cotangent_identity')
def special45(i,j):return task(i,j,'special45')
def special30(i,j):return task(i,j,'special30')
def special60(i,j):return task(i,j,'special60')

BODY=material('Строй самостоятельные общие доказательства Пифагора, метрических связей и точных тригонометрических значений.',('Собственная высота к гипотенузе даёт два прямоугольных треугольника. Для подобия нужно доказать две пары углов и указать соответствие вершин.', 'Из подобия выводятся AC²=AB·AH и BC²=AB·BH. Вместе с AH+HB=AB они дают теорему Пифагора без её применения при доказательстве.', 'Сравнив два малых треугольника, получаем CH²=AH·HB. Равенство их острых углов следует из двух дополнительных сумм 90°.', 'Определения функций записываются перекрёстными произведениями. Неизвестные величины в знаменателях запрещены. Сокращение требует отдельной строго положительной длины или произведения.', 'Из положительных u,v и u²=v² следует u=v. Без проверки знаков извлечение корня не допускается.', 'Значения 45° следуют из равнобедренного прямоугольного треугольника. Высота равностороннего даёт половину стороны и углы 30°/60°; Пифагор даёт положительную высоту sqrt(3)·половина стороны.', 'Язык ограничен 32 шагами, многочленами степени до 6 и длиной записи. Это проверяемые формальные сертификаты; произвольные текстовые доказательства не заявляются.'),(('Как вывести sin²α+cos²α=1?','Запиши sinα·c=a и cosα·c=b.', 'Умножь первые равенства на sinα·c+a и cosα·c+b; прибавь равенство a²+b²=c² в виде a²+b²−c²=0.', 'Получится c²(sin²α+cos²α−1)=0. Докажи c>0 и c²>0, затем сократи.'),('Выведи Пифагора без применения Пифагора.','Построй высоту CH к гипотенузе AB. Угол A общий для ABC и ACH; прямые углы C и H равны, поэтому ABC подобен ACH. Аналогично BAC подобен BCH.','Из перекрёстных произведений соответствующих сторон получи AC²=AB·AH и BC²=AB·BH. Отдельно запиши AH+HB=AB.','Сложи первые два равенства и умноженное на AB разбиение: AC²+BC²=AB(AH+HB)=AB². Для h²=AH·HB сравни уже два малых треугольника; их острые углы равны как дополнительные к одному углу.')),(('Подменяю вывод Пифагора готовым правилом.','В этой семье правило недоступно; докажи два подобия.'),('Сокращаю на неизвестную длину без знака.','Сначала получи её положительность из невырожденного треугольника.'),('Пишу коэффициенты через запятые.','Разделяй точкой с запятой; запятая внутри len(A,B) — часть выражения.')),(('Почему нужен положительный корень?','Равенство квадратов допускает противоположные знаки; длина положительна.'),))
BODY['theory'][0:0]=[
 'Независимое основание для AA — пропорциональные отрезки Фалеса, а не Пифагор и не координатная формула расстояния. Его элементарная основа: параллельные, отсекающие равные шаги на одном луче, отсекают равные шаги на другом; это следует из равенства вспомогательных треугольников по стороне и двум углам и свойств параллелограмма. Деление на n равных частей даёт отношение m/n; для произвольного положительного отношения берут вложенные рациональные верхние и нижние приближения, сохраняют порядок пересечений и используют непрерывность длин. Так получается общее правило для двух лучей и параллельных отрезков, включая продолжения: A′D/A′B′=A′E/A′C′=DE/B′C′. Подобие при этом не предполагалось.',
 'Вывод AA без круга: пусть ∠A=∠A′ и ∠B=∠B′. На луче A′B′ отложим A′D=AB, через D проведём DE∥B′C′ до пересечения с лучом A′C′. Тогда ∠DA′E=∠A, ∠A′DE=∠B. По стороне AB=A′D и двум прилежащим углам ABC≅A′DE с соответствием A↔A′,B↔D,C↔E. Поэтому AC=A′E и BC=DE. Подстановка в пропорциональность Фалеса даёт AB/A′B′=AC/A′C′=BC/B′C′. Именно этот доказанный вывод проверяет правило similar_AA; самостоятельное доказательство самого AA выделяется в отдельный учебный пакет.'
]
BODY['examples'].append({'prompt':'Обоснуй similar_AA до использования в доказательстве Пифагора.','steps':['В треугольнике A′B′C′ отложи на луче A′B′ отрезок A′D=AB и проведи DE∥B′C′. Отношение масштабов положительно; при большей длине D,E лежат на продолжениях лучей.','Два угла треугольника A′DE равны данным A,B. По ASA ABC≅A′DE, откуда AC=A′E, BC=DE.','Фалес для двух лучей и параллельных отрезков даёт A′D/A′B′=A′E/A′C′=DE/B′C′. Подставь три равных соответствующих стороны. Ни Пифагор, ни ещё не доказанное подобие здесь не используются.']})
BODY['checks'].append({'prompt':'Почему в доказательстве Пифагора нельзя включить готовое правило pythagoras?','answer':'Это была бы круговая ссылка. Здесь два подобия обоснованы независимо через Фалеса и ASA; из их пропорций и разбиения гипотенузы выводится сама теорема.'})
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Собственные метрические доказательства','title':'Пифагор и тригонометрия: своё общее доказательство','description':BODY['intro'],'formula':'','lesson':BODY,'order':366,'sat':'','satReady':False,'prerequisites':['g8-course-right-triangle']}]
FAMILIES={TOPIC_ID:(pythagoras,projections,height_product,identity,ratios,reciprocal,tangent_identity,cotangent_identity,special45,special30,special60)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*11}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':evidence} for code,evidence in [
 ('8.1.3.3','Самостоятельное общее доказательство Пифагора через свою высоту, два подобия AA, перекрёстные произведения и собственную полиномиальную комбинацию; правило Пифагора в доказательстве отключено. Вычислительное применение сохранено в прежних темах.'),
 ('8.1.3.4','Обе проекционные формулы катетов и h²=pq выводятся из самостоятельно обоснованного подобия, углов и внутреннего разбиения гипотенузы; готовых метрических посылок нет.'),
 ('8.1.3.6','Общие точные выводы всех четырёх функций 30°,45°,60° из равнобедренного прямоугольного и своей высоты равностороннего; собственный Пифагор, знаки корня и положительные сокращаемые длины.'),
 ('8.1.3.21','Собственные определения и полиномиальные множители выводят sin²+cos²=1 из Пифагора. Сокращение требует отдельно доказанного c²>0.'),
 ('8.1.3.22','Самостоятельные выводы основного тождества, отношений tg·cos=sin, ctg·sin=cos, взаимной обратности tg·ctg=1 и двух тождеств с 1+tg²/1+ctg². Положительность и доменные ограничения сохраняются.')]]
