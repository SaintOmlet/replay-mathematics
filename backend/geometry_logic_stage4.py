"""Authored logical parts and independently checked elementary proofs."""
import json
from .curriculum_extensions import material

TOPICS=[];FAMILIES={};LEVELS_BY_TOPIC={};GOAL_EVIDENCE=[];LEGACY_LESSONS={}
RULE_HELP={
 'copy':'Переписать один доступный факт без изменения смысла.',
 'rearrange':'Равносильная перестановка/масштабирование одного равенства; строгому неравенству нельзя менять знак отрицательным множителем.',
 'combine':'Сложить указанные написанные равенства с собственными ненулевыми рациональными коэффициентами; для неравенств коэффициенты только положительные.',
 'straight_angle':'Из opposite(P,O,Q) получить ang(P,O,Q)=180.',
 'angle_addition':'Из inside(X,P,O,Q) получить разбиение ang(P,O,Q)=ang(P,O,X)+ang(X,O,Q).',
 'linear_pair':'Из противоположных лучей и неколлинеарности получить сумму двух смежных углов180°.',
 'triangle_sum':'Применить ранее доказанную сумму углов к данному треугольнику (при доказательстве самой суммы правило отключено).',
 'positive_angle':'Внутренний угол невырожденного треугольника строго положителен.',
 'triangle_noncollinear':'Вершины невырожденного треугольника неколлинеарны.',
 'construct_parallel':'Из triangle(P,Q,R) самостоятельно ввести aux_parallel(P,Q,R,U,V): новые U,V на прямой через P, параллельной QR; луч PU направлен как RQ, PV как QR.',
 'aux_partition':'Для своей aux_parallel записать три соседних угла при её вершине, в сумме180°.',
 'aux_left_alternate':'Для своей aux_parallel применить равенство накрест лежащих при секущей PQ.',
 'aux_right_alternate':'Для своей aux_parallel применить равенство накрест лежащих при секущей PR.',
 'assume_negation':'Только точное формальное not(цель), не произвольное более сильное неравенство.',
 'contradiction':'Из P и not(P) получить false.',
 'algebra_contradiction':'Из доказанного невозможного постоянного равенства/неравенства получить false.',
 'discharge':'Из false, зависящего от отрицания цели, снять это предположение и получить цель.'}

def names(i,j,count):
    alphabet='ABCDEFGHJKLMNPQRSTUVWXYZ';start=(i*3+j)%len(alphabet)
    return [alphabet[(start+k)%len(alphabet)] for k in range(count)]
def ang(a,o,b):return f'ang({a},{o},{b})'
def length(a,b):return f'len({a},{b})'
def step(rule,refs,claim,weights=None):
    value={'rule':rule,'refs':refs,'claim':claim}
    if weights is not None:value['weights']=weights
    return value
def rotated(points,i,j):
    result={}
    for name,(x,y) in points.items():
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        result[name]=[x,y]
    return result
def diagram(points,segments,i,j,notes=None):
    return {'type':'triangle','points':rotated(points,i,j),'segments':[{'from':a,'to':b,'label':label} for a,b,label in segments], 'notes':notes or ['Схема задаёт обозначения; доказательство должно ссылаться на записанные факты, а не на измерение картинки.']}

def proof_task(i,j,family):
    method='contradiction' if family=='contradiction' else 'direct';fresh=[];goals=[];steps=[];final=[]
    if family in ('adjacent','vertical','contradiction'):
        a,o,b,c,d=names(i,j,5)
        points={a:[-3,0],o:[0,0],b:[3,0],c:[1,2],d:[-1,-2]};segments=[(a,b,'ℓ'),(c,d,'m')]
        if family=='adjacent':
            raw=[f'opposite({a},{o},{b})',f'inside({c},{a},{o},{b})'];goal=ang(a,o,c)+'+'+ang(c,o,b)+'=180';goals=[goal]
            steps=[step('straight_angle',['g1'],ang(a,o,b)+'=180'),step('angle_addition',['g2'],ang(a,o,b)+'='+ang(a,o,c)+'+'+ang(c,o,b)),step('combine',['s1','s2'],goal,['1','-1'])];final=['s3'];rules=['straight_angle','angle_addition','combine','rearrange','copy']
            prompt=f'Из определений противоположных лучей и сложения углов докажи сумму смежных углов. Их свойство нельзя использовать готовым правилом.'
        else:
            raw=[f'opposite({a},{o},{b})',f'opposite({c},{o},{d})',f'noncollinear({a},{o},{c})',f'noncollinear({b},{o},{c})',f'inside({c},{a},{o},{b})',f'inside({b},{c},{o},{d})'];goal=ang(a,o,c)+'='+ang(b,o,d);goals=[goal]
            equations=[ang(a,o,c)+'+'+ang(c,o,b)+'=180',ang(c,o,b)+'+'+ang(b,o,d)+'=180']
            if family=='contradiction':steps.append(step('assume_negation',[],'not('+goal+')'))
            offset=len(steps);steps.extend([step('linear_pair',['g1','g3'],equations[0]),step('linear_pair',['g2','g4'],equations[1]),step('combine',[f's{offset+1}',f's{offset+2}'],goal,['1','-1'])]);final=[f's{offset+3}']
            rules=['linear_pair','straight_angle','angle_addition','combine','rearrange','copy']
            if family=='contradiction':steps.extend([step('contradiction',['s1','s4'],'false'),step('discharge',['s5'],goal)]);final=['s6'];rules+=['assume_negation','contradiction','discharge','algebra_contradiction']
            prompt='Докажи равенство вертикальных углов '+('МЕТОДОМ ОТ ПРОТИВНОГО: формально отрицай ровно цель, получи противоречие и сними предположение.' if family=='contradiction' else 'из свойств смежных. Готового правила «вертикальные равны» в списке нет.')
    else:
        a,b,c,d,e,f,g=names(i,j,7);points={a:[0,3],b:[-2,0],c:[2,0]};segments=[(a,b,''),(b,c,''),(c,a,'')];raw=[f'triangle({a},{b},{c})'];triangle_sum=ang(c,a,b)+'+'+ang(a,b,c)+'+'+ang(b,c,a)+'=180'
        if family=='triangle_sum':
            fresh=[d,e,f,g];aux=f'aux_parallel({a},{b},{c},{d},{e})';goal=triangle_sum;goals=[goal]
            steps=[step('construct_parallel',['g1'],aux),step('aux_partition',['s1'],ang(d,a,b)+'+'+ang(b,a,c)+'+'+ang(c,a,e)+'=180'),step('aux_left_alternate',['s1'],ang(d,a,b)+'='+ang(a,b,c)),step('aux_right_alternate',['s1'],ang(c,a,e)+'='+ang(b,c,a)),step('combine',['s2','s3','s4'],goal,['1','-1','-1'])];final=['s5']
            rules=['construct_parallel','aux_partition','aux_left_alternate','aux_right_alternate','combine','rearrange','copy'];prompt='Самостоятельно введи параллельную через одну из вершин и докажи сумму внутренних углов общего треугольника. Готовое правило triangle_sum отключено; вспомогательные точки выбери из разрешённых новых имён.'
        elif family=='numeric':
            alpha=25+(i*3+j)%45;beta=30+(j*2+i)%45;answer=180-alpha-beta;raw.extend((ang(a,b,c)+'='+str(alpha),ang(b,c,a)+'='+str(beta)));goal=ang(c,a,b)+'='+str(answer);goals=[goal]
            steps=[step('triangle_sum',['g1'],triangle_sum),step('combine',['s1','g2','g3'],goal,['1','-1','-1'])];final=['s2'];rules=['triangle_sum','combine','rearrange','copy'];prompt='Не только вычисли недостающий угол, а запиши обоснованные переходы от данного треугольника и двух измерений к цели.'
        else:
            points[d]=[4,0];segments.append((c,d,'продолжение'));raw.append(f'opposite({b},{c},{d})');exterior=ang(a,c,d);remote_a=ang(c,a,b);remote_b=ang(a,b,c);goal=exterior+'='+remote_a+'+'+remote_b
            steps=[step('triangle_sum',['g1'],triangle_sum),step('triangle_noncollinear',['g1'],f'noncollinear({a},{b},{c})'),step('linear_pair',['g2','s2'],ang(b,c,a)+'+'+exterior+'=180'),step('combine',['s3','s1'],goal,['1','-1'])];rules=['triangle_sum','triangle_noncollinear','linear_pair','combine','positive_angle','rearrange','copy']
            if family=='exterior':goals=[goal];final=['s4'];prompt='По определению внешнего угла (противоположные лучи) докажи его равенство сумме двух удалённых внутренних. Готового правила внешнего угла нет.'
            else:
                goals=[exterior+'>'+remote_a,exterior+'>'+remote_b];steps.extend([step('positive_angle',['g1'],remote_b+'>0'),step('combine',['s4','s5'],goals[0],['1','1']),step('positive_angle',['g1'],remote_a+'>0'),step('combine',['s4','s7'],goals[1],['1','1'])]);final=['s6','s8'];prompt='Докажи ОБА следствия: внешний угол строго больше каждого удалённого внутреннего. Проверяется положительность внутренних углов и каждая зависимость.'
    all_points=list(points)+fresh
    response={'kind':'geometry_proof','mode':'derive','method':method,'symbols':{'points':all_points,'lines':[]},'freshPoints':fresh,'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':goals,'allowedRules':rules,'ruleHelp':{key:RULE_HELP[key] for key in rules},'geometryDiagram':diagram(points,segments,i,j)}
    return {'ru':prompt+' Дано: '+', '.join(raw)+'. Требуется: '+' и '.join(goals)+f'. Используй собственные формулы и ссылки на g1,… или уже написанные s1,… . Вариант №{10*i+j+1}.','en':prompt,
            'answer':json.dumps({'steps':steps,'final':final},ensure_ascii=False),'response':response,'hints':['Сначала запиши факт, который действительно следует из указанных данных выбранным правилом; название правила без собственных формул не является шагом.',
            'Ссылки направлены только назад. Для combine укажи свой коэффициент к каждой именно написанной формуле. Формальное отрицание равенства не разрешает предполагать произвольное строгое неравенство.'],
            'solution':['Работаем с общими геометрическими фактами, не с измерениями рисунка.',*['s'+str(k+1)+': '+entry['claim']+'; правило '+entry['rule']+', ссылки '+','.join(entry['refs']) for k,entry in enumerate(steps)],'Каждый итоговый факт получен из данных без неснятых предположений. Принимается любой другой корректный путь из разрешённых правил.']}
def adjacent(i,j):return proof_task(i,j,'adjacent')
def vertical(i,j):return proof_task(i,j,'vertical')
def contradiction(i,j):return proof_task(i,j,'contradiction')
def triangle_sum(i,j):return proof_task(i,j,'triangle_sum')
def exterior(i,j):return proof_task(i,j,'exterior')
def exterior_bounds(i,j):return proof_task(i,j,'exterior_bounds')
def numeric(i,j):return proof_task(i,j,'numeric')

def parts_task(i,j,false_converse):
    a,b,c,d,m=names(i,j,5);counterrule=None;counterpoints=[];counter={};context=[]
    if false_converse:
        case=(10*i+j)%3;shape,predicate,rule,coords=[('прямоугольник','rectangle','equal_diags_not_rectangle',[(0,0),(8,0),(6,3),(2,3)]),('ромб','rhombus','perp_diags_not_rhombus',[(0,3),(2,0),(0,-1),(-2,0)]),('квадрат','square','equal_diags_not_square',[(0,0),(6,0),(6,3),(0,3)])][case]
        consequent='diagonals_perp' if case==1 else 'diagonals_equal';premises=[f'{predicate}({a},{b},{c},{d})'];conclusions=[f'{consequent}({a},{b},{c},{d})'];category='theorem';truth='false';counterrule=rule;counterpoints=[a,b,c,d];counter={name:[str(x+i),str(y+j)] for name,(x,y) in zip(counterpoints,coords)}
        statement=f'В невырожденном выпуклом четырёхугольнике {a}{b}{c}{d}: «Если это {shape}, то его диагонали '+('перпендикулярны' if case==1 else 'равны')+'». Обращение нужно проверить в том же классе выпуклых четырёхугольников.'
        points={name:p for name,p in zip(counterpoints,[(0,0),(5,0),(4,3),(1,4)])};segments=[(counterpoints[k],counterpoints[(k+1)%4],'') for k in range(4)]
    else:
        case=(10*i+j)%4;truth='true'
        if case==0:
            premises=[f'distinct({a},{b})'];conclusions=[f'unique_line({a},{b})'];category='axiom';statement=f'«Через любые две РАЗЛИЧНЫЕ точки {a},{b} проходит ровно одна прямая». Здесь unique_line обозначает существование и единственность общей прямой.';points={a:[0,0],b:[4,0]};segments=[(a,b,'')]
        elif case==1:
            premises=[f'midpoint({m},{a},{b})'];conclusions=[f'between({a},{m},{b})',length(a,m)+'='+length(m,b)];category='definition';statement=f'«Точка {m} называется серединой отрезка {a}{b} тогда и только тогда, когда она лежит между его концами и расстояния до концов равны». Разбей прямое направление определения на условие и заключение, затем обрати.';points={a:[0,0],m:[2,0],b:[4,0]};segments=[(a,b,'')]
        elif case==2:
            premises=[f'isosceles({a},{b},{c})'];conclusions=[length(a,b)+'='+length(a,c)];category='definition';context=[f'triangle({a},{b},{c})'];statement=f'«В данном треугольнике {a}{b}{c} равнобедренным с вершиной {a} называется треугольник с {a}{b}={a}{c}». Термин isosceles здесь означает это равенство, без исключения равностороннего.';points={a:[0,3],b:[-2,0],c:[2,0]};segments=[(a,b,''),(b,c,''),(c,a,'')]
        else:
            premises=[length(a,b)+'='+length(a,c)];conclusions=[ang(a,b,c)+'='+ang(b,c,a)];category='theorem';context=[f'triangle({a},{b},{c})'];statement=f'«В данном треугольнике {a}{b}{c}, если {a}{b}={a}{c}, то углы при {b} и {c} равны». Наличие самого треугольника — общий контекст, его не нужно переносить из условия в заключение.';points={a:[0,3],b:[-2,0],c:[2,0]};segments=[(a,b,''),(b,c,''),(c,a,'')]
    answer={'premises':premises,'conclusions':conclusions,'conversePremises':conclusions,'converseConclusions':premises,'category':category,'converseTruth':truth,'counterexample':counter}
    response={'kind':'geometry_proof','mode':'parts','symbols':{'points':[a,b,c,d,m],'lines':[]},'context':context,'counterexampleRule':counterrule,'counterexamplePoints':counterpoints,'geometryDiagram':diagram(points,segments,i,j,['Чертёж только обозначает объекты; пример на нём не доказывает универсальное обращение.']),
              'languageHelp':['Условия и заключения вводятся отдельными фактами, не готовой русской фразой. Разрешены: triangle(A,B,C), distinct(A,B), unique_line(A,B), midpoint(M,A,B), between(A,M,B), isosceles(A,B,C), rectangle(A,B,C,D), rhombus(...), square(...), diagonals_equal(...), diagonals_perp(...), ang(A,O,B), len(A,B).','Вместо букв примера используй только обозначения своей задачи. Углы записываются вершиной в середине; стороны — концами.']}
    return {'ru':statement+' Самостоятельно запиши все посылки и выводы, обе части обратного утверждения, вид (аксиома/определение/теорема) и истинность обращения. Если обращение ложно, введи свой выпуклый координатный контрпример: истинное условие обращения, ложный вывод. Вариант №'+str(10*i+j+1)+'.','en':statement,
            'answer':json.dumps(answer,ensure_ascii=False),'response':response,'hints':['Обращение меняет местами только логическое условие и заключение; общий контекст остаётся прежним.',
            'Истинность исходного утверждения не означает истинности обращения. Для ложного обращения нужен конкретный контрпример, не отрицание условия.'],
            'solution':['Условие: '+', '.join(premises)+'. Заключение: '+', '.join(conclusions)+'.',
                        'У обращения условие — прежний вывод, заключение — прежнее условие. Общий контекст не переносим.',
                        'Вид: '+category+'. Обращение '+('истинно (обратный признак/определение/единственность).' if truth=='true' else 'ложно; собственный контрпример проверяется точными предикатами и может отличаться от примера.'),
                        'Порядок фактов не существенен, но состав каждой части и направление импликации должны быть правильными.']}
def statement_parts(i,j):return parts_task(i,j,False)
def false_converse(i,j):return parts_task(i,j,True)

THEORY=('Условие импликации P⇒Q — предпосылка P; заключение — Q. Обращение Q⇒P не является автоматическим следствием исходного. Общий контекст «дан треугольник» сохраняется в обеих формулировках.',
        'Аксиома принимается в геометрической системе без доказательства, определение вводит смысл термина, теорема требует доказательства из принятых фактов. Истинность обращения проверяется отдельно; контрпример обязан удовлетворять условию обращения и нарушать вывод.',
        'Здесь доказательство — собственные строки: правило, ссылки на доступные факты, написанный вывод и при линейной комбинации собственные коэффициенты. Нумерацияg1,…исходных иs1,…своих шагов делает каждую зависимость проверяемой. Ссылаться вперёд, на себя и на несуществующие факты запрещено.',
        'ang(A,O,B) — мера меньшего угла с вершинойO, len(A,B) — длина отрезка. Разрешены точные аффинные формулы, без произведений двух неизвестных величин. Углы с переставленными крайними лучами и равенства с переставленными сторонами сохраняют смысл.',
        'Сложение углов и мера развёрнутого угла выводят сумму смежных; две такие суммы дают равенство вертикальных через вычитание общей части. При доказательстве суммы треугольника готовое правило суммы отключено: нужна своя параллельная, углы при ней и их замена.',
        'Построение aux_parallel(A,B,C,D,E) вводит новые точки прямой черезA, параллельнойBC: ADнаправленкакCB,AEкакBC. Оно даёт расположение трёх соседних углов и применение уже известных свойств параллельных. Пользователь выбирает новые имена и записывает все выводы.',
        'От противного в этой версии: единственное предположение — точное not(цель). Из него и допустимых данных нужно получитьPиnot(P), затемfalseи снять предположение. not(x=y) не означает автоматическиx>yилиx<y: оба варианта возможны, поэтому произвольное усиление запрещено.',
        'Границы: это ограниченный формальный язык элементарных углов, прямых, аффинных равенств и локальных правил. Он не оценивает свободный русский текст, произвольные аксиоматические теории, все способы от противного или полные доказательства любого школьного утверждения. Это не универсальная проверка владения свободным доказательством.')
EXAMPLES=(('Докажи сумму смежных x,y.', 'Из противоположности лучей: развёрнутый уголz=180.', 'Из расположения внутреннего луча: z=x+y. Сложение первой формулы с коэффициентом1и второй с−1даётx+y=180.', 'Это собственный вывод из двух посылок; нельзя просто сослаться на саму доказываемую сумму.'),
          ('Почему «равные диагонали⇒прямоугольник» ложно?', 'A(0;0),B(8;0),C(6;3),D(2;3) — выпуклая равнобедренная трапеция.', 'Квадраты диагоналей45и45равны, ноAB∥CDприBCнепараллельнойAD; прямоугольника нет.', 'Условие обращения истинно, вывод ложен. Пример с неравными диагоналями не опроверг бы обращение.'),
          ('Как доказывать от противного равенство?', 'Предполагаем толькоnot(равенство). Нельзя подменять его более сильным строгим порядком.', 'Получаем равенство из допустимых геометрических/алгебраических переходов; с отрицанием выводимfalse.', 'Снимаем именно это предположение. Итог без снятия не является доказанным безусловным фактом.'))
def add(identifier,title,families,goals):
    body=material('Пиши собственные логические части и локально обоснованные шаги; проверяется каждый факт и каждая область предположения.',THEORY,EXAMPLES,
                  (('Знаю цель, поэтому записываю её данным.','Новое данное ввести нельзя: исходные факты фиксированы.'),('Обращаю любое истинное утверждение.','Нужен отдельный обратный признак или контрпример.'),('Послеnot(равенства) предполагаю любой знак.','Это незаконное усиление, дизъюнкция не разрешается произвольным выбором.')),
                  (('Можно сослаться на следующий шаг?','Нет.'),('После противоречия предположение снимается автоматически?','Нет, нуженdischargeи проверяемая зависимость.'),('Почему ограниченный редактор не универсален?','В нём фиксированы язык и правила; свободные/другие доказательства остаются вне проверки.')))
    TOPICS.append({'id':identifier,'grade':7,'section':'Собственная логика и доказательства','title':title,'description':body['intro'],'formula':'','lesson':body,'order':430+len(TOPICS),'sat':'','satReady':False,'prerequisites':[]});FAMILIES[identifier]=families;LEVELS_BY_TOPIC[identifier]=tuple('hard' for _ in families)
    for code,status,evidence in goals:GOAL_EVIDENCE.append({'subject':'geometry','code':code,'topic':identifier,'status':status,'evidence':evidence})
add('g7-authored-logical-statements','Условие, вывод, обращение и свой контрпример',(statement_parts,false_converse),[('7.1.1.3','F','Самостоятельно составляются наборы предпосылок/выводов и обе части обращения для аксиом, определений и теорем. Ложные обращения подтверждаются своим выпуклым координатным контрпримером, проверяемым точными предикатами.')])
add('g7-authored-angle-proofs','Собственные доказательства углов и треугольника',(adjacent,vertical,contradiction,triangle_sum,exterior,exterior_bounds,numeric),[
    ('7.1.1.4','F','Самостоятельные прямые доказательства и доказательства от противного проверяют каждый авторский шаг, правило и ссылки на доступные посылки. Признак параллельности доказывается через отрицание цели, собственное пересечение, обе изолированные ветви и снятие предположения; строгая внешняя лемма имеет независимое SAS-основание. Независимые проверки и браузерная сдача полного двухслучайного доказательства пройдены. Круговые выводы, пропущенные ветви и неснятые предположения отвергаются; разные корректные пути допустимы в явно ограниченном языке.'),
    ('7.1.1.10','F','Сумма смежных самостоятельно выводится из сложения и развёрнутого угла; вертикальные — из двух смежных сумм. Собственные формулы и коэффициенты, а не сортировка готовых шагов.'),
    ('7.1.1.16','F','Общая сумма треугольника доказывается своей вспомогательной параллельной, тремя соседними углами и свойствами параллельных; готовое правило суммы при доказательстве выключено. Есть применение к данным углам.'),
    ('7.1.1.18','F','Внешний угол задан противоположными лучами; самостоятельно выводится равенство сумме удалённых и ОБА строгих следствия через положительность внутренних. Проверены все зависимости и итоговые цели.')])
