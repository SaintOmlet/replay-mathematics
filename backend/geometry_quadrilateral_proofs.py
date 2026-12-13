"""General polygon sums and authored proofs of quadrilateral properties."""
import json
from .curriculum_extensions import material
from .geometry_logic_stage4 import names,ang,length,step,diagram
from .geometry_congruence_proofs import HELP as BASE_HELP

TOPICS=[];FAMILIES={};LEVELS_BY_TOPIC={};GOAL_EVIDENCE=[];LEGACY_LESSONS={}
HELP={**BASE_HELP,
 'construct_fan':'Из convex_polygon(P) и vertex_of(V,P) построить fan(P,V): соединить V со всеми остальными вершинами.',
 'fan_rays':'У своего веера число лучей rays(P) равно sides(P)−1: сама выбранная вершина исключена.',
 'fan_pieces':'Соседние упорядоченные лучи образуют pieces(P)=rays(P)−1 треугольных промежутков.',
 'fan_partition':'Сумма углов многоугольника равна сумме углов всех треугольников своего веера: anglesum(P)=180*pieces(P).',
 'polygon_supplements':'Суммы внутренних и выбранных смежных внешних углов вместе дают180*sides(P).',
 'para_convex':'Из данного параллелограмма выписать convex_quad(A,B,C,D).',
 'para_definition':'Из определения параллелограмма выписать одну из ДВУХ пар parallel_sides(A,B,C,D).',
 'para_sides':'Применить ранее доказанное равенство противоположных сторон параллелограмма; при доказательстве этого свойства правило отключено.',
 'para_angles':'Применить ранее доказанные противоположные/смежные углы параллелограмма; при доказательстве этих свойств правило отключено.',
 'quad_triangles':'Три вершины данного строго выпуклого четырёхугольника задают невырожденный треугольник.',
 'quad_angle_split':'Диагональ данного выпуклого четырёхугольника разбивает угол при своём конце на два внутренних.',
 'quad_angles_sum':'Применить уже доказанную общую сумму к четырёхугольнику: сумма его четырёх внутренних углов360°.',
 'parallel_angles':'Из convex_quad и одной parallel_sides получить равные накрест лежащие углы при диагонали.',
 'parallel_from_alternate':'Из convex_quad и равных соответствующих внутренних накрест лежащих при диагонали вывести parallel_sides.',
 'parallel_from_same_side':'Из convex_quad и суммы180° двух углов при стороне вывести параллельность другой пары противоположных сторон.',
 'para_from_definition':'Из convex_quad и обеих параллельных противоположных пар получить parallelogram.',
 'para_both_sides':'Применить ранее доказанный признак по двум парам равных противоположных сторон; в доказательстве самого признака отключён.',
 'diag_triangles':'Из diag_cross(A,B,C,D,M) выписать треугольник из M и концов одной стороны, но не коллинеарные A,M,C.',
 'diag_vertical':'Из пересечения диагоналей выписать равенство вертикальных углов при M.',
 'parallel_intersection_angles':'Параллельные противоположные стороны и пересекающиеся диагонали дают равные накрест лежащие углы с вершинами на сторонах.',
 'para_diagonal_halves':'Применить ранее доказанное деление диагоналей параллелограмма пополам; при доказательстве самого свойства отключено.',
 'diagonals_equal_definition':'Распаковать diagonals_equal(A,B,C,D) в len(A,C)=len(B,D).',
 'diagonal_right_angle':'Из диагоналей, пересекающихся под прямым углом, выписать любой прямой угол между соседними лучами при M.',
 'rectangle_definition':'Из convex_quad и ВСЕХ четырёх доказанных прямых углов получить rectangle.',
 'rectangle_convex':'Распаковать выпуклость данного прямоугольника.',
 'rectangle_angle':'По определению данного прямоугольника выписать один его прямой угол.',
 'rhombus_para':'Распаковать данное определение ромба: он параллелограмм со всеми равными сторонами.',
 'rhombus_definition':'Из parallelogram и трёх равенств, связывающих ВСЕ четыре стороны, получить rhombus.',
 'square_definition':'Один и тот же четырёхугольник rectangle и rhombus ⇒ square.',
 'equal_angles_sides':'Из данного треугольника и равных двух его внутренних углов получить равенство противоположных сторон.'}

def polygon_sums(i,j):
    vertices=names(i,j,5);p='Poly'+str(i%4);v=vertices[0];raw=[f'convex_polygon({p})',f'vertex_of({v},{p})'];first=f'anglesum({p})=180*sides({p})-360';second=f'extsum({p})=360'
    steps=[step('construct_fan',['g1','g2'],f'fan({p},{v})'),step('fan_rays',['s1'],f'rays({p})=sides({p})-1'),step('fan_pieces',['s1'],f'pieces({p})=rays({p})-1'),step('fan_partition',['s1'],f'anglesum({p})=180*pieces({p})'),step('combine',['s2','s3','s4'],first,['180','180','1']),step('polygon_supplements',['g1'],f'extsum({p})+anglesum({p})=180*sides({p})'),step('combine',['s6','s5'],second,['1','-1'])]
    points={name:point for name,point in zip(vertices,[(0,3),(3,1),(2,-2),(-2,-2),(-3,1)])};segments=[(vertices[k],vertices[(k+1)%5],'') for k in range(5)]
    rules=['construct_fan','fan_rays','fan_pieces','fan_partition','polygon_supplements','combine','rearrange','copy']
    response={'kind':'geometry_proof','mode':'derive','method':'direct','symbols':{'points':vertices,'lines':[],'polygons':[p]},'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':[first,second],'allowedRules':rules,'ruleHelp':{rule:HELP[rule] for rule in rules},'polygonVertices':{p:vertices},'geometryDiagram':diagram(points,segments,i,j,['Картинка — только частный пример. В доказательстве sides('+p+') — произвольное целое n≥3, не число нарисованных вершин.'])}
    return wrap(i,j,'Для произвольного строго выпуклого n-угольника выведи ОБЕ общие суммы. Построй свой веер из выбранной вершины; отдельно запиши число лучей, промежутков и сумму углов частей. В исходных данных нет готового значения n−2 или готовой суммы.',response,steps,['s5','s7'])

def wrap(i,j,prompt,response,steps,final):
    return {'ru':prompt+' Дано: '+'; '.join(g['fact'] for g in response['givens'])+'. Требуется: '+' и '.join(response['goals'])+f'. Все шаги и коэффициенты пиши самостоятельно. Вариант №{10*i+j+1}.','en':prompt,'answer':json.dumps({'steps':steps,'final':final},ensure_ascii=False),'response':response,
            'hints':['Раздели определение, доказательство свойства и применение уже доказанной леммы. Прямое готовое правило доказываемого свойства в этой семье выключено.',
                     'Нужно выписать каждый промежуточный факт с применимыми посылками. Равенство фигур или сторон по виду схемы не является основанием.'],
            'solution':['Используем только исходные факты и разрешённые определения/ранее доказанные леммы.',*['s'+str(k+1)+': '+entry['claim']+'; '+entry['rule']+' из '+','.join(entry['refs']) for k,entry in enumerate(steps)],'Все цели получены общей цепочкой, а не проверкой одного численного примера; другие корректные цепочки также принимаются.']}

def quad_task(i,j,family):
    a,b,c,d,m=names(i,j,5);q=[a,b,c,d];Q=','.join(q);angles=[ang(d,a,b),ang(a,b,c),ang(b,c,d),ang(c,d,a)];A,B,C,D=angles
    para=f'parallelogram({Q})';convex=f'convex_quad({Q})';rect=f'rectangle({Q})';rhomb=f'rhombus({Q})';square=f'square({Q})';crossing=f'diag_cross({Q},{m})'
    side1=length(a,b)+'='+length(c,d);side2=length(b,c)+'='+length(d,a);parallel1=f'parallel_sides({a},{b},{c},{d})';parallel2=f'parallel_sides({b},{c},{d},{a})';adj=length(a,b)+'='+length(b,c)
    raw=[para];points={a:[0,0],b:[6,0],c:[8,3],d:[2,3]}
    if family in ('rect_diagonals','rect_one_right'):points={a:[0,0],b:[6,0],c:[6,3],d:[0,3]}
    if family in ('rhombus_adjacent','rhombus_perp','rhombus_bisector'):points={a:[0,0],b:[5,0],c:[8,4],d:[3,4]}
    if family=='sides':goals=[side1,side2];title='Докажи ОБА равенства противоположных сторон параллелограмма через диагональ и равенство треугольников.'
    elif family=='angles':goals=[A+'='+C,B+'='+D,A+'+'+B+'=180'];title='Докажи равенство ОБЕИХ пар противоположных углов и сумму180° смежных, используя параллельность и разбиение углов диагоналями.'
    elif family=='diagonals':raw.append(crossing);goals=[length(a,m)+'='+length(c,m),length(b,m)+'='+length(d,m)];title='M — пересечение диагоналей. Докажи, что ОБЕ делятся пополам; готовое правило половин отключено.'
    elif family=='criterion_sides':raw=[convex,side1,side2];goals=[para];title='Докажи признак параллелограмма по двум парам равных противоположных сторон. Готовый признак отключён.'
    elif family=='criterion_pair':raw=[convex,parallel1,side1];goals=[para];title='Докажи признак: одна и та же пара противоположных сторон равна и параллельна.'
    elif family=='criterion_diagonals':raw=[convex,crossing,length(a,m)+'='+length(c,m),length(b,m)+'='+length(d,m)];goals=[para];title='Докажи признак параллелограмма по делению ОБЕИХ диагоналей пополам.'
    elif family=='criterion_angles':raw=[convex,A+'='+C,B+'='+D];goals=[para];title='Докажи признак по равенству ОБЕИХ пар противоположных углов, а не одной пары.'
    elif family=='rect_diagonals':raw.append(f'diagonals_equal({Q})');goals=[rect];title='Докажи, что параллелограмм с равными диагоналями — прямоугольник: сначала получи равенство треугольников, затем ВСЕ четыре прямых угла.'
    elif family=='rect_one_right':raw.append(A+'=90');goals=[rect];title='В параллелограмме один угол прямой. Выведи остальные три и докажи определение прямоугольника.'
    elif family=='rhombus_adjacent':raw.append(adj);goals=[rhomb];title='Докажи, что параллелограмм с равными соседними сторонами — ромб: свяжи равенствами все четыре стороны.'
    elif family=='rhombus_perp':raw.extend((crossing,f'diagonals_perp({Q})'));goals=[rhomb];title='Докажи признак ромба по перпендикулярным диагоналям параллелограмма через равенство малых треугольников.'
    elif family=='rhombus_bisector':raw.append(ang(d,a,c)+'='+ang(c,a,b));goals=[rhomb];title='Диагональ AC параллелограмма делит угол A пополам. Докажи, что это ромб.'
    elif family=='square_rect':raw=[rect,adj];points={a:[0,0],b:[4,0],c:[4,4],d:[0,4]};goals=[square];title='В прямоугольнике соседние стороны равны. Докажи, что он квадрат: отдельно выведи параллелограмм и ромб.'
    else:raw=[rhomb,A+'=90'];points={a:[0,0],b:[4,0],c:[4,4],d:[0,4]};goals=[square];title='В ромбе один прямой угол. Докажи, что он квадрат, выведя все четыре прямых угла.'
    if any('diag_cross' in fact for fact in raw):points[m]=[(points[a][k]+points[c][k])/2 for k in range(2)]
    steps=[]
    def put(rule,refs,claim,weights=None):steps.append(step(rule,refs,claim,weights));return 's'+str(len(steps))
    def cv(gpara):return put('para_convex',[gpara],convex)
    def pp(gpara):return put('para_definition',[gpara],parallel1),put('para_definition',[gpara],parallel2)
    def triangles(gconv,first=(a,b,c),second=(c,d,a)):
        return put('quad_triangles',[gconv],'triangle('+','.join(first)+')'),put('quad_triangles',[gconv],'triangle('+','.join(second)+')')
    def rhomb_from_adjacent(gpara,gadj):
        opposite1=put('para_sides',[gpara],side1);opposite2=put('para_sides',[gpara],side2)
        bc_cd=put('combine',[opposite1,gadj],length(b,c)+'='+length(c,d),['1','-1']);cd_da=put('combine',[opposite2,bc_cd],length(c,d)+'='+length(d,a),['1','-1'])
        return put('rhombus_definition',[gpara,gadj,bc_cd,cd_da],rhomb)
    def rectangle_from_right(gpara,gangle,gconv=None):
        gconv=gconv or cv(gpara);ac=put('para_angles',[gpara],A+'='+C);bd=put('para_angles',[gpara],B+'='+D);sumab=put('para_angles',[gpara],A+'+'+B+'=180')
        rightb=put('combine',[sumab,gangle],B+'=90',['1','-1']);rightc=put('combine',[gangle,ac],C+'=90',['1','-1']);rightd=put('combine',[rightb,bd],D+'=90',['1','-1'])
        return put('rectangle_definition',[gconv,gangle,rightb,rightc,rightd],rect)
    if family=='sides':
        gconv=cv('g1');t1,t2=triangles(gconv);p1,p2=pp('g1');x=put('parallel_angles',[gconv,p1],ang(b,a,c)+'='+ang(a,c,d));y=put('parallel_angles',[gconv,p2],ang(b,c,a)+'='+ang(c,a,d));common=put('reflexive',[],length(a,c)+'='+length(c,a));cong=put('congruence_ASA',[t1,t2,x,y,common],f'congruent({a},{b},{c},{c},{d},{a})');final=[put('cpctc',[cong],side1),put('cpctc',[cong],side2)]
    elif family=='angles':
        gconv=cv('g1');p1,p2=pp('g1');x=put('parallel_angles',[gconv,p1],ang(c,a,b)+'='+ang(a,c,d));y=put('parallel_angles',[gconv,p2],ang(d,a,c)+'='+ang(b,c,a));pa=put('quad_angle_split',[gconv],A+'='+ang(d,a,c)+'+'+ang(c,a,b));pc=put('quad_angle_split',[gconv],C+'='+ang(b,c,a)+'+'+ang(a,c,d));ac=put('combine',[pa,pc,x,y],A+'='+C,['1','-1','1','1'])
        x=put('parallel_angles',[gconv,p1],ang(a,b,d)+'='+ang(b,d,c));y=put('parallel_angles',[gconv,p2],ang(d,b,c)+'='+ang(b,d,a));pb=put('quad_angle_split',[gconv],B+'='+ang(a,b,d)+'+'+ang(d,b,c));pd=put('quad_angle_split',[gconv],D+'='+ang(c,d,b)+'+'+ang(b,d,a));bd=put('combine',[pb,pd,x,y],B+'='+D,['1','-1','1','1']);total=put('quad_angles_sum',[gconv],'+'.join(angles)+'=360');sumab=put('combine',[total,ac,bd],A+'+'+B+'=180',['1/2','1/2','1/2']);final=[ac,bd,sumab]
    elif family=='diagonals':
        t1=put('diag_triangles',['g2'],f'triangle({a},{b},{m})');t2=put('diag_triangles',['g2'],f'triangle({c},{d},{m})');p1=put('para_definition',['g1'],parallel1);x=put('parallel_intersection_angles',[p1,'g2'],ang(b,a,m)+'='+ang(d,c,m));y=put('parallel_intersection_angles',[p1,'g2'],ang(a,b,m)+'='+ang(c,d,m));side=put('para_sides',['g1'],side1);cong=put('congruence_ASA',[t1,t2,x,y,side],f'congruent({a},{b},{m},{c},{d},{m})');final=[put('cpctc',[cong],goals[0]),put('cpctc',[cong],goals[1])]
    elif family=='criterion_sides':
        t1,t2=triangles('g1');common=put('reflexive',[],length(a,c)+'='+length(c,a));cong=put('congruence_SSS',[t1,t2,'g2','g3',common],f'congruent({a},{b},{c},{c},{d},{a})');x=put('cpctc',[cong],ang(b,a,c)+'='+ang(a,c,d));y=put('cpctc',[cong],ang(b,c,a)+'='+ang(c,a,d));p1=put('parallel_from_alternate',['g1',x],parallel1);p2=put('parallel_from_alternate',['g1',y],parallel2);final=[put('para_from_definition',['g1',p1,p2],para)]
    elif family=='criterion_pair':
        t1,t2=triangles('g1');common=put('reflexive',[],length(a,c)+'='+length(c,a));x=put('parallel_angles',['g1','g2'],ang(b,a,c)+'='+ang(a,c,d));cong=put('congruence_SAS',[t1,t2,common,x,'g3'],f'congruent({a},{b},{c},{c},{d},{a})');y=put('cpctc',[cong],ang(b,c,a)+'='+ang(c,a,d));p2=put('parallel_from_alternate',['g1',y],parallel2);final=[put('para_from_definition',['g1','g2',p2],para)]
    elif family=='criterion_diagonals':
        t1=put('diag_triangles',['g2'],f'triangle({a},{b},{m})');t2=put('diag_triangles',['g2'],f'triangle({c},{d},{m})');x=put('diag_vertical',['g2'],ang(a,m,b)+'='+ang(c,m,d));cong=put('congruence_SAS',[t1,t2,'g3','g4',x],f'congruent({a},{b},{m},{c},{d},{m})');s1=put('cpctc',[cong],side1)
        t1=put('diag_triangles',['g2'],f'triangle({b},{c},{m})');t2=put('diag_triangles',['g2'],f'triangle({d},{a},{m})');x=put('diag_vertical',['g2'],ang(b,m,c)+'='+ang(d,m,a));cong=put('congruence_SAS',[t1,t2,'g3','g4',x],f'congruent({b},{c},{m},{d},{a},{m})');s2=put('cpctc',[cong],side2);final=[put('para_both_sides',['g1',s1,s2],para)]
    elif family=='criterion_angles':
        total=put('quad_angles_sum',['g1'],'+'.join(angles)+'=360');ab=put('combine',[total,'g2','g3'],A+'+'+B+'=180',['1/2','1/2','1/2']);bc=put('combine',[total,'g2','g3'],B+'+'+C+'=180',['1/2','-1/2','1/2']);p2=put('parallel_from_same_side',['g1',ab],parallel2);p1=put('parallel_from_same_side',['g1',bc],parallel1);final=[put('para_from_definition',['g1',p1,p2],para)]
    elif family=='rect_diagonals':
        gconv=cv('g1');t1,t2=triangles(gconv,(a,b,c),(b,a,d));s=put('para_sides',['g1'],side2);common=put('reflexive',[],length(a,b)+'='+length(b,a));diags=put('diagonals_equal_definition',['g2'],length(a,c)+'='+length(b,d));cong=put('congruence_SSS',[t1,t2,s,common,diags],f'congruent({a},{b},{c},{b},{a},{d})');equal=put('cpctc',[cong],B+'='+A);sumab=put('para_angles',['g1'],A+'+'+B+'=180');right=put('combine',[sumab,equal],A+'=90',['1/2','-1/2']);final=[rectangle_from_right('g1',right,gconv)]
    elif family=='rect_one_right':final=[rectangle_from_right('g1','g2')]
    elif family=='rhombus_adjacent':final=[rhomb_from_adjacent('g1','g2')]
    elif family=='rhombus_perp':
        half=put('para_diagonal_halves',['g1','g2'],length(a,m)+'='+length(c,m));common=put('reflexive',[],length(b,m)+'='+length(b,m));t1=put('diag_triangles',['g2'],f'triangle({a},{b},{m})');t2=put('diag_triangles',['g2'],f'triangle({c},{b},{m})');r1=put('diagonal_right_angle',['g3','g2'],ang(a,m,b)+'=90');r2=put('diagonal_right_angle',['g3','g2'],ang(c,m,b)+'=90');angleeq=put('combine',[r1,r2],ang(a,m,b)+'='+ang(c,m,b),['1','-1']);cong=put('congruence_SAS',[t1,t2,half,common,angleeq],f'congruent({a},{b},{m},{c},{b},{m})');adjacent=put('cpctc',[cong],adj);final=[rhomb_from_adjacent('g1',adjacent)]
    elif family=='rhombus_bisector':
        gconv=cv('g1');triangle=put('quad_triangles',[gconv],f'triangle({a},{c},{d})');p1=put('para_definition',['g1'],parallel1);alternate=put('parallel_angles',[gconv,p1],ang(c,a,b)+'='+ang(a,c,d));equal=put('combine',['g2',alternate],ang(d,a,c)+'='+ang(a,c,d),['1','1']);cd_ad=put('equal_angles_sides',[triangle,equal],length(c,d)+'='+length(a,d));s1=put('para_sides',['g1'],side1);s2=put('para_sides',['g1'],side2);adjacent=put('combine',[s1,cd_ad,s2],adj,['1','1','-1']);final=[rhomb_from_adjacent('g1',adjacent)]
    elif family=='square_rect':
        gconv=put('rectangle_convex',['g1'],convex);rights=[put('rectangle_angle',['g1'],angle+'=90') for angle in angles[:3]];ab=put('combine',rights[:2],A+'+'+B+'=180',['1','1']);bc=put('combine',rights[1:],B+'+'+C+'=180',['1','1']);p2=put('parallel_from_same_side',[gconv,ab],parallel2);p1=put('parallel_from_same_side',[gconv,bc],parallel1);gpara=put('para_from_definition',[gconv,p1,p2],para);grhomb=rhomb_from_adjacent(gpara,'g2');final=[put('square_definition',['g1',grhomb],square)]
    else:
        gpara=put('rhombus_para',['g1'],para);grect=rectangle_from_right(gpara,'g2');final=[put('square_definition',[grect,'g1'],square)]
    rule_names=set(HELP)-{'assume_negation','contradiction','discharge','algebra_contradiction','construct_parallel','aux_partition','aux_left_alternate','aux_right_alternate','construct_fan','fan_rays','fan_pieces','fan_partition','polygon_supplements','right_HL','right_HA','right_LA'}
    if family=='sides':rule_names-={'para_sides','para_diagonal_halves'}
    if family=='angles':rule_names.discard('para_angles')
    if family=='diagonals':rule_names.discard('para_diagonal_halves')
    if family=='criterion_sides':rule_names.discard('para_both_sides')
    source={'type':'quadrilateral','points':points,'segments':[{'from':q[k],'to':q[(k+1)%4]} for k in range(4)],'notes':['Используй обозначения и данные. Координатная схема иллюстрирует конфигурацию, но не заменяет общий вывод.']}
    response={'kind':'geometry_proof','mode':'derive','method':'direct','symbols':{'points':list(points),'lines':[]},'givens':[{'id':'g'+str(k+1),'fact':fact,'text':fact} for k,fact in enumerate(raw)],'goals':goals,'allowedRules':sorted(rule_names),'ruleHelp':{rule:HELP[rule] for rule in sorted(rule_names)},'geometryDiagram':source}
    return wrap(i,j,title,response,steps,final)

def opposite_sides(i,j):return quad_task(i,j,'sides')
def opposite_angles(i,j):return quad_task(i,j,'angles')
def diagonal_halves(i,j):return quad_task(i,j,'diagonals')
def criterion_sides(i,j):return quad_task(i,j,'criterion_sides')
def criterion_pair(i,j):return quad_task(i,j,'criterion_pair')
def criterion_diagonals(i,j):return quad_task(i,j,'criterion_diagonals')
def criterion_angles(i,j):return quad_task(i,j,'criterion_angles')
def rectangle_diagonals(i,j):return quad_task(i,j,'rect_diagonals')
def rectangle_one_right(i,j):return quad_task(i,j,'rect_one_right')
def rhombus_adjacent(i,j):return quad_task(i,j,'rhombus_adjacent')
def rhombus_perpendicular(i,j):return quad_task(i,j,'rhombus_perp')
def rhombus_bisector(i,j):return quad_task(i,j,'rhombus_bisector')
def square_rectangle(i,j):return quad_task(i,j,'square_rect')
def square_rhombus(i,j):return quad_task(i,j,'square_rhomb')

BODY=material('Доказывай общие свойства и признаки четырёхугольников через собственное разбиение, равенство треугольников и проверяемые определения.',
 ('Для строго выпуклого n-угольника выбери вершину и проведи лучи ко всем остальным: n−1лучей. Между соседними лучами n−2промежутка, каждый — треугольник. Суммы углов частей точно разбивают углы многоугольника, поэтому получается180°(n−2), затем сумма выбранных смежных внешних360°.',
  'В символическом языке sides(P) — произвольное число сторон≥3, rays(P) — число лучей своего веера, pieces(P) — число треугольников, anglesum(P)/extsum(P) — суммы. Нарисованный пятиугольник — лишь иллюстрация, в доказательстве nне фиксируется5.',
  'Параллелограмм по определению выпуклый и имеет обе пары параллельных противоположных сторон. Диагональ создаёт два треугольника; свойства параллельных и общая сторона дают ASA, затем противоположные стороны через CPCTC. Углы доказываются разбиением диагоналями, а не готовым правилом.',
  'Для деления диагоналей пополам используй две пары накрест лежащих и уже доказанное равенство противоположных сторон: малые треугольники равны поASA. Признаки доказываются в обратном направлении; нельзя считать параллелограмм исходным, если это цель.',
  'Две пары равных сторон даютSSSи накрест лежащие, а затем обе параллельные пары. Одна и та же равная/параллельная пара даётSAS. Половины диагоналей дают две пары малыхSASтреугольников и равные стороны. Обе пары противоположных углов вместе с общей суммой дают смежные180°.',
  'Равные диагонали ПАРАЛЛЕЛОГРАММА даютSSSтреугольники и равные смежные углы; отсюда все90°и прямоугольник. Без предпосылки параллелограмма это неверно: равнобедренная трапеция — контрпример.',
  'Ромб получается из параллелограмма и связанной системы равенств всех четырёх сторон. Перпендикулярные диагонали требуют также их половин; биссектриса диагонали даёт равные углы треугольника и равные стороны. Квадрат — один и тот же прямоугольник и ромб.',
  'В каждой семье отключено готовое правило именно доказываемого свойства. Ранее доказанные свойства разрешаются как леммы в последующих задачах; это явно отмечено в справке правил. Не проверяются свободный русский текст и произвольные невыпуклые разбиения.'),
 (('Общий вывод суммы углов.', 'rays(P)=sides(P)−1,pieces(P)=rays(P)−1,anglesum(P)=180pieces(P).', 'Сложение с коэффициентами180,180,1даётanglesum(P)=180sides(P)−360.', 'Внешние смежны внутренним: extsum(P)+anglesum(P)=180sides(P), поэтомуextsum(P)=360.'),
  ('Почему равные диагонали параллелограмма дают прямоугольник?', 'Два треугольника при одной стороне равны поSSS: общая сторона, противоположные стороны, равные диагонали.', 'ПоCPCTCсмежные углы равны, но в параллелограмме их сумма180°; каждый90°.', 'Выведи остальные прямые углы и только затем применяй определение прямоугольника.'),
  ('Почему одной пары равных противоположных сторон недостаточно?', 'Без параллельности или второй равной пары SSS/SASне применимы.', 'Можно построить выпуклый непараллелограмм с одной такой парой.', 'Проверяемые признаки в этой серии требуют ВСЕХ своих посылок; обратное свойство не добавляется автоматически.')),
 (('Используюpara_sidesв доказательствеpara_sides.','Правило отключено; нужен переход через равенство треугольников.'),('Параллелограмм предполагаю заранее при доказательстве признака.','В данных толькоconvex_quadи конкретные отношения.'),('Из одинаковых диагоналей сразуполучаюrectangle.','Нужен параллелограмм либо другой достаточный набор.')),
 (('Сколько лучей из одной вершины к остальным?','n−1.'),('Всегда ли параллелограмм — прямоугольник?','Нет.'),('Должны ли совпадать четырёхугольники вrectangleиrhombusдляsquare?','Да, одно и то же расположение четырёх вершин.')))
ID='g8-authored-polygon-and-quadrilateral-proofs'
TOPICS=[{'id':ID,'grade':8,'section':'Собственные доказательства многоугольников','title':'Общие суммы, свойства и признаки четырёхугольников','description':BODY['intro'],'formula':'','lesson':BODY,'order':434,'sat':'','satReady':False,'prerequisites':['g7-authored-triangle-congruence']}]
FAMILIES={ID:(polygon_sums,opposite_sides,opposite_angles,diagonal_halves,criterion_sides,criterion_pair,criterion_diagonals,criterion_angles,rectangle_diagonals,rectangle_one_right,rhombus_adjacent,rhombus_perpendicular,rhombus_bisector,square_rectangle,square_rhombus)}
LEVELS_BY_TOPIC={ID:tuple('hard' for _ in range(15))}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':ID,'status':'P' if code=='8.1.1.2' else 'F','evidence':evidence} for code,evidence in (
 ('8.1.1.2','Общий символический веер для произвольного строго выпуклогоn≥3: самостоятельно вводятся число лучей, промежутков, сумма углов частей и коэффициенты, выводятся обе общие суммы без числовой подстановкиn. Локальная полная формулировка не подтверждает ограничение выпуклым случаем; невыпуклые простые разбиения и ориентированные внешние углы не проверяются, сохранёнP.'),
 ('8.1.1.4','Противоположные стороны, обе пары углов, смежные180°и половины обеих диагоналей выводятся собственными цепочками; соответствующее готовое правило в своей семье отключено.'),
 ('8.1.1.5','Самостоятельно доказаны все четыре стандартных достаточных набора: две равные противоположные пары; одна и та же равная и параллельная пара; деление обеих диагоналей пополам; равенство обеих противоположных пар углов. Исходная выпуклость и все зависимости проверяются.'),
 ('8.1.1.6','Собственные доказательства прямоугольника по прямому углу/равным диагоналям параллелограмма, ромба по соседним сторонам/перпендикулярности/биссектрисе диагоналей, квадрата из прямоугольника с равными соседними или ромба с прямым углом; все определения требуют полный набор посылок.'))]
