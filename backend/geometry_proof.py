"""Bounded, deterministic proof kernel for labelled elementary geometry.

No coordinate sampling, target-step ordering, language model or code evaluation
is used. Given facts are trusted problem premises; every authored dependency is
checked before its conclusion enters the proof environment.
"""
from dataclasses import dataclass
from collections import Counter
from fractions import Fraction as Q
import json
import re

from .grading import AnswerError

MAX_LENGTH=8192;MAX_STEPS=32;MAX_REFS=6;MAX_CLAIM=240;MAX_TOKENS=120;MAX_DEPTH=16
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,7}\Z')
ATOM=re.compile(r'(ang|len|sides|rays|pieces|anglesum|extsum)\(([A-Za-z][A-Za-z0-9_]{0,7}(?:,[A-Za-z][A-Za-z0-9_]{0,7}){0,2})\)')
TOKEN=re.compile(r'(?:ang|len|sides|rays|pieces|anglesum|extsum)\([A-Za-z][A-Za-z0-9_]{0,7}(?:,[A-Za-z][A-Za-z0-9_]{0,7}){0,2}\)|\d+(?:\.\d*)?|\.\d+|[()+*/\-]')
PREDICATES={'triangle':3,'congruent':6,'opposite':3,'noncollinear':3,'between':3,'inside':4,'aux_parallel':5,'distinct':2,'unique_line':2,'midpoint':3,'equilateral':3,'isosceles':3,'rectangle':4,'parallelogram':4,'square':4,'rhombus':4,'convex_quad':4,'parallel_sides':4,'diag_cross':5,'convex_polygon':1,'vertex_of':2,'fan':2,'diagonals_equal':4,'diagonals_perp':4,'external':2,'unique_parallel':2}
PREDICATES.update(external_aux=6,transversal=7,intersection_cases=8,intersection_left=8,intersection_right=8,copied_alternate=9,same_line=4)

@dataclass(frozen=True)
class Fact:
    kind:str
    data:tuple=()

@dataclass(frozen=True)
class Entry:
    fact:Fact
    assumptions:frozenset=frozenset()
    discharged:bool=False
    linear:tuple|None=None

def symbols(response):
    value=response.get('symbols',{});points=value.get('points',[]);lines=value.get('lines',[]);polygons=value.get('polygons',[])
    if not isinstance(points,list) or not 1<=len(points)<=24 or not isinstance(lines,list) or len(lines)>16 or not isinstance(polygons,list) or len(polygons)>4 or any(not isinstance(name,str) or not NAME.fullmatch(name) for name in points+lines+polygons) or len(set(points+lines+polygons))!=len(points+lines+polygons):raise AnswerError('Неизвестные обозначения геометрической задачи.')
    return set(points),set(lines)

def atom_key(raw,points,polygons=frozenset()):
    match=ATOM.fullmatch(raw)
    if not match:raise AnswerError('Нужны ang(A,O,B) или len(A,B).')
    kind=match[1];args=match[2].split(',')
    if kind not in ('ang','len'):
        if len(args)!=1 or args[0] not in polygons:raise AnswerError('Счётчики и суммы относятся к объявленному многоугольнику.')
        return kind+'('+args[0]+')'
    if len(args)!=(3 if kind=='ang' else 2) or any(name not in points for name in args):raise AnswerError('В выражении использованы неизвестные точки.')
    if kind=='ang':
        if args[1] in (args[0],args[2]):raise AnswerError('Вершина угла должна отличаться от точек его лучей.')
        ends=sorted((args[0],args[2]));args=[ends[0],args[1],ends[1]]
    else:args=sorted(args)
    return kind+'('+','.join(args)+')'

def _add(a,b,coefficient=Q(1)):
    result=dict(a)
    for key,value in b.items():result[key]=result.get(key,Q(0))+coefficient*value
    return {key:value for key,value in result.items() if value}
def _scale(a,value):return {key:coefficient*value for key,coefficient in a.items() if coefficient*value}
def affine(raw,points,polygons=frozenset()):
    source=raw.replace(' ','').replace('−','-').replace(',0',',0')
    tokens=TOKEN.findall(source)
    if not source or len(tokens)>MAX_TOKENS or ''.join(tokens)!=source:raise AnswerError('Разрешены числа, ang()/len(), +,− и умножение/деление на число.')
    at=0;depth=0
    def scalar(value):
        if set(value)-{''}:raise AnswerError('Нужна аффинная формула: произведение геометрических величин запрещено.')
        return value.get('',Q(0))
    def bounded(value):
        if len(value)>24 or any(coefficient.numerator.bit_length()>160 or coefficient.denominator.bit_length()>160 for coefficient in value.values()):raise AnswerError('Выражение слишком сложное.')
        return value
    def expression():
        nonlocal at
        value=product()
        while at<len(tokens) and tokens[at] in ('+','-'):
            operator=tokens[at];at+=1;value=bounded(_add(value,product(),Q(1 if operator=='+' else -1)))
        return value
    def product():
        nonlocal at
        value=unary()
        while at<len(tokens) and tokens[at] in ('*','/'):
            operator=tokens[at];at+=1;other=unary()
            if operator=='/':
                divisor=scalar(other)
                if not divisor:raise AnswerError('Делить на ноль нельзя.')
                value=bounded(_scale(value,1/divisor))
            elif not set(value)-{''}:value=bounded(_scale(other,scalar(value)))
            else:value=bounded(_scale(value,scalar(other)))
        return value
    def unary():
        nonlocal at,depth
        depth+=1
        if depth>MAX_DEPTH:raise AnswerError('Слишком глубокие скобки выражения.')
        if at>=len(tokens):raise AnswerError('Выражение не закончено.')
        token=tokens[at];at+=1
        if token in ('+','-'):value=_scale(unary(),Q(1 if token=='+' else -1))
        elif token=='(':
            value=expression()
            if at>=len(tokens) or tokens[at]!=')':raise AnswerError('Закрой скобки выражения.')
            at+=1
        elif token.startswith(('ang(','len(','sides(','rays(','pieces(','anglesum(','extsum(')):value={atom_key(token,points,polygons):Q(1)}
        elif re.fullmatch(r'\d+(?:\.\d*)?|\.\d+',token):
            if len(token)>24:raise AnswerError('Число слишком длинное.')
            value={'':Q(token)}
        else:raise AnswerError('Неподдерживаемое выражение.')
        depth-=1;return value
    value=expression()
    if at!=len(tokens):raise AnswerError('Лишние символы выражения.')
    return bounded(value)

def algebra(kind,coefficients):
    coefficients={key:value for key,value in coefficients.items() if value}
    if coefficients:
        pivot=coefficients[sorted(coefficients)[0]];divisor=pivot if kind=='eq' else abs(pivot);coefficients=_scale(coefficients,1/divisor)
    return Fact(kind,tuple(sorted(coefficients.items())))
def parse_fact(raw,response,*,nested=False):
    points,lines=symbols(response);polygons=set(response.get('symbols',{}).get('polygons',[]))
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_CLAIM:raise AnswerError('Факт должен содержать от1до240 знаков.')
    source=re.sub(r'\s+','',raw).replace('−','-')
    if source=='false':return Fact('false')
    if source.startswith('not(') and source.endswith(')'):
        if nested:raise AnswerError('Вложенные отрицания в этом языке не поддерживаются.')
        return Fact('not',(parse_fact(source[4:-1],response,nested=True),))
    match=re.fullmatch(r'([a-z_]+)\(([A-Za-z0-9_,]+)\)',source)
    if match and match[1] in PREDICATES:
        kind=match[1];args=match[2].split(',')
        if len(args)!=PREDICATES[kind]:raise AnswerError('Неверное число аргументов геометрического факта.')
        allowed=[points,lines] if kind in ('external','unique_parallel') else [polygons] if kind=='convex_polygon' else [points,polygons] if kind=='vertex_of' else [polygons,points] if kind=='fan' else [points]*len(args)
        if any(name not in allowed[index] for index,name in enumerate(args)):raise AnswerError('Неизвестная точка или прямая.')
        if kind in ('triangle','noncollinear','equilateral','distinct','unique_line'):args=sorted(args)
        elif kind=='opposite':args=[min(args[0],args[2]),args[1],max(args[0],args[2])]
        elif kind=='inside':args=[args[0],min(args[1],args[3]),args[2],max(args[1],args[3])]
        elif kind=='midpoint':args=[args[0],*sorted(args[1:])]
        elif kind=='between':args=[min(args[0],args[2]),args[1],max(args[0],args[2])]
        elif kind=='isosceles':args=[args[0],*sorted(args[1:])]
        elif kind=='congruent':
            import itertools
            if len(set(args[:3]))!=3 or len(set(args[3:]))!=3:raise AnswerError('В каждом сопоставляемом треугольнике нужны три различные вершины.')
            first,second=args[:3],args[3:];alternatives=[]
            for order in itertools.permutations(range(3)):
                p=tuple(first[k] for k in order);q=tuple(second[k] for k in order);alternatives.extend((p+q,q+p))
            args=list(min(alternatives))
        elif kind in ('parallel_sides','same_line'):
            if args[0]==args[1] or args[2]==args[3]:raise AnswerError('Каждую прямую задают две различные точки.')
            args=list(sum(sorted((tuple(sorted(args[:2])),tuple(sorted(args[2:])))),()))
        elif kind=='diag_cross':
            quad=args[:4];cycles=[tuple(quad[k:]+quad[:k]) for k in range(4)]+[tuple(list(reversed(quad))[k:]+list(reversed(quad))[:k]) for k in range(4)];args=[*min(cycles),args[4]]
        elif kind in ('rectangle','parallelogram','square','rhombus','convex_quad','diagonals_equal','diagonals_perp'):
            alternatives=[tuple(args[k:]+args[:k]) for k in range(4)]+[tuple(list(reversed(args))[k:]+list(reversed(args))[:k]) for k in range(4)];args=list(min(alternatives))
        if kind in ('triangle','noncollinear','equilateral','distinct','unique_line','opposite','inside','aux_parallel','midpoint','isosceles','rectangle','parallelogram','square','rhombus','convex_quad','parallel_sides','diag_cross') and len(set(args))!=len(args):raise AnswerError('Элементы этой конфигурации должны быть различными.')
        if kind in ('external_aux','transversal','intersection_cases','intersection_left','intersection_right','copied_alternate') and len(set(args))!=len(args):raise AnswerError('В этой конфигурации точки должны быть различными.')
        return Fact(kind,tuple(args))
    relation=re.search(r'!=|>=|<=|=|>|<',source)
    if not relation or re.search(r'!=|>=|<=|=|>|<',source[relation.end():]):raise AnswerError('Укажи одно равенство, неравенство или разрешённый предикат.')
    left,right=affine(source[:relation.start()],points,polygons),affine(source[relation.end():],points,polygons);operator=relation[0]
    result=algebra('eq' if operator in ('=','!=') else 'gt' if operator in ('>','<') else 'ge',_add(right,left,Q(-1)) if operator in ('<','<=') else _add(left,right,Q(-1)))
    return Fact('not',(result,)) if operator=='!=' else result

def _expected(text,response):return parse_fact(text,response)
def raw_linear(text,response):
    source=re.sub(r'\s+','',text).replace('−','-')
    if source.startswith('not('):return None
    match=re.search(r'>=|<=|=|>|<',source)
    if not match or '!=' in source:return None
    points,_=symbols(response);polygons=set(response.get('symbols',{}).get('polygons',[]));left=affine(source[:match.start()],points,polygons);right=affine(source[match.end():],points,polygons)
    return tuple(sorted((_add(right,left,Q(-1)) if match[0] in ('<','<=') else _add(left,right,Q(-1))).items()))
def _ang(a,o,b):return f'ang({a},{o},{b})'
def _len(a,b):return f'len({a},{b})'
def _single(entries,kind):return len(entries)==1 and entries[0].fact.kind==kind
def _facts(entries):return [entry.fact for entry in entries]

def congruence_rule(rule,entries,claim,response):
    facts=_facts(entries)
    if rule=='cpctc' and _single(entries,'congruent'):
        p,q=facts[0].data[:3],facts[0].data[3:]
        candidates=[_len(p[i],p[j])+'='+_len(q[i],q[j]) for i,j in ((0,1),(1,2),(0,2))]
        candidates += [_ang(p[(k+1)%3],p[k],p[(k+2)%3])+'='+_ang(q[(k+1)%3],q[k],q[(k+2)%3]) for k in range(3)]
        return any(claim==_expected(text,response) for text in candidates)
    if claim.kind!='congruent':return False
    p,q=claim.data[:3],claim.data[3:]
    triangles=[fact for fact in facts if fact.kind=='triangle'];equalities=[fact for fact in facts if fact.kind=='eq']
    if len(triangles)!=2 or len(triangles)+len(equalities)!=len(facts) or Counter(triangles)!=Counter([Fact('triangle',tuple(sorted(p))),Fact('triangle',tuple(sorted(q)))]):return False
    def side(i,j):return _expected(_len(p[i],p[j])+'='+_len(q[i],q[j]),response)
    def angular(k):return _expected(_ang(p[(k+1)%3],p[k],p[(k+2)%3])+'='+_ang(q[(k+1)%3],q[k],q[(k+2)%3]),response)
    def right(triangle,k):return _expected(_ang(triangle[(k+1)%3],triangle[k],triangle[(k+2)%3])+'=90',response)
    proposed=Counter(equalities)
    if rule=='congruence_SSS':return len(equalities)==3 and proposed==Counter([side(0,1),side(1,2),side(0,2)])
    if rule=='congruence_SAS':return len(equalities)==3 and any(proposed==Counter([side(k,(k+1)%3),side(k,(k+2)%3),angular(k)]) for k in range(3))
    if rule=='congruence_ASA':return len(equalities)==3 and any(proposed==Counter([side(i,j),angular(i),angular(j)]) for i,j in ((0,1),(1,2),(0,2)))
    if rule in ('right_HL','right_HA','right_LA') and len(equalities)==4:
        for k in range(3):
            others=[i for i in range(3) if i!=k];base=[right(p,k),right(q,k)]
            if rule=='right_HL' and any(proposed==Counter(base+[side(*others),side(k,leg)]) for leg in others):return True
            if rule=='right_HA' and any(proposed==Counter(base+[side(*others),angular(acute)]) for acute in others):return True
            if rule=='right_LA' and any(proposed==Counter(base+[side(k,leg),angular(acute)]) for leg in others for acute in others):return True
    return False

def quad_orders(q):
    q=list(q);return [tuple(q[k:]+q[:k]) for k in range(4)]+[tuple(list(reversed(q))[k:]+list(reversed(q))[:k]) for k in range(4)]
def _pred(kind,args,response):return _expected(kind+'('+','.join(args)+')',response)
def _quad_angles(q):return [_ang(q[(k-1)%4],q[k],q[(k+1)%4]) for k in range(4)]
def alternate_quad_angles(q,parallel,response):
    claims=[]
    for a,b,c,d in quad_orders(q):
        if parallel!=_pred('parallel_sides',(a,b,c,d),response):continue
        claims.extend((_expected(_ang(b,a,c)+'='+_ang(a,c,d),response),_expected(_ang(a,b,d)+'='+_ang(b,d,c),response)))
    return claims

def polygon_quad_rule(rule,entries,claim,response):
    facts=_facts(entries)
    if rule=='diagonals_equal_definition' and _single(entries,'diagonals_equal'):
        a,b,c,d=facts[0].data;return claim==_expected(_len(a,c)+'='+_len(b,d),response)
    if rule in ('rectangle_convex','rectangle_angle') and _single(entries,'rectangle'):
        return claim==_pred('convex_quad',facts[0].data,response) if rule=='rectangle_convex' else any(claim==_expected(angle+'=90',response) for angle in _quad_angles(facts[0].data))
    if rule=='rhombus_para' and _single(entries,'rhombus'):return claim==_pred('parallelogram',facts[0].data,response)
    if rule=='equal_angles_sides' and len(facts)==2:
        triangle=next((fact for fact in facts if fact.kind=='triangle'),None);equal=next((fact for fact in facts if fact.kind=='eq'),None)
        if triangle is None or equal is None:return False
        p=triangle.data
        return any(equal==_expected(_ang(p[k],p[i],p[j])+'='+_ang(p[i],p[j],p[k]),response) and claim==_expected(_len(p[j],p[k])+'='+_len(p[i],p[k]),response) for i,j,k in ((0,1,2),(0,2,1),(1,2,0)))
    if rule=='construct_fan' and len(facts)==2:
        convex=next((f for f in facts if f.kind=='convex_polygon'),None);vertex=next((f for f in facts if f.kind=='vertex_of'),None)
        return convex is not None and vertex is not None and vertex.data[1]==convex.data[0] and claim==Fact('fan',(convex.data[0],vertex.data[0]))
    if rule in ('fan_rays','fan_pieces','fan_partition') and _single(entries,'fan'):
        p=facts[0].data[0];text=f'rays({p})=sides({p})-1' if rule=='fan_rays' else f'pieces({p})=rays({p})-1' if rule=='fan_pieces' else f'anglesum({p})=180*pieces({p})';return claim==_expected(text,response)
    if rule=='polygon_supplements' and _single(entries,'convex_polygon'):
        p=facts[0].data[0];return claim==_expected(f'extsum({p})+anglesum({p})=180*sides({p})',response)
    if rule in ('para_convex','para_definition','para_sides','para_angles') and _single(entries,'parallelogram'):
        q=facts[0].data;a,b,c,d=q;angles=_quad_angles(q)
        if rule=='para_convex':return claim==_pred('convex_quad',q,response)
        if rule=='para_definition':return claim in [_pred('parallel_sides',(a,b,c,d),response),_pred('parallel_sides',(b,c,d,a),response)]
        if rule=='para_sides':return claim in [_expected(_len(a,b)+'='+_len(c,d),response),_expected(_len(b,c)+'='+_len(d,a),response)]
        return any(claim==_expected(text,response) for text in (angles[0]+'='+angles[2],angles[1]+'='+angles[3],*[angles[k]+'+'+angles[(k+1)%4]+'=180' for k in range(4)]))
    if rule in ('quad_triangles','quad_angle_split','quad_angles_sum') and _single(entries,'convex_quad'):
        q=facts[0].data
        if rule=='quad_triangles':return claim.kind=='triangle' and set(claim.data)<set(q)
        if rule=='quad_angles_sum':return claim==_expected('+'.join(_quad_angles(q))+'=360',response)
        return any(claim==_expected(_ang(q[(k-1)%4],q[k],q[(k+1)%4])+'='+_ang(q[(k-1)%4],q[k],q[(k+2)%4])+'+'+_ang(q[(k+2)%4],q[k],q[(k+1)%4]),response) for k in range(4))
    if rule in ('parallel_angles','parallel_from_alternate','parallel_from_same_side') and len(facts)==2:
        convex=next((f for f in facts if f.kind=='convex_quad'),None)
        if convex is None:return False
        other=next((f for f in facts if f is not convex),None)
        if rule=='parallel_angles':return other.kind=='parallel_sides' and claim in alternate_quad_angles(convex.data,other,response)
        if claim.kind!='parallel_sides' or other.kind!='eq':return False
        if rule=='parallel_from_alternate':return other in alternate_quad_angles(convex.data,claim,response)
        return any(claim==_pred('parallel_sides',(b,c,d,a),response) and other==_expected(_ang(d,a,b)+'+'+_ang(a,b,c)+'=180',response) for a,b,c,d in quad_orders(convex.data))
    if rule in ('para_from_definition','para_both_sides') and claim.kind=='parallelogram' and len(facts)==3:
        a,b,c,d=claim.data;expected=[_pred('convex_quad',claim.data,response)]
        expected += [_pred('parallel_sides',(a,b,c,d),response),_pred('parallel_sides',(b,c,d,a),response)] if rule=='para_from_definition' else [_expected(_len(a,b)+'='+_len(c,d),response),_expected(_len(b,c)+'='+_len(d,a),response)]
        return Counter(facts)==Counter(expected)
    if rule in ('diag_triangles','diag_vertical') and _single(entries,'diag_cross'):
        q=facts[0].data[:4];m=facts[0].data[4]
        if rule=='diag_triangles':return claim.kind=='triangle' and any(set(claim.data)=={q[k],q[(k+1)%4],m} for k in range(4))
        return any(claim==_expected(_ang(q[k],m,q[(k+1)%4])+'='+_ang(q[(k+2)%4],m,q[(k+3)%4]),response) for k in range(4))
    if rule in ('parallel_intersection_angles','para_diagonal_halves','diagonal_right_angle') and len(facts)==2:
        intersection=next((f for f in facts if f.kind=='diag_cross'),None)
        if intersection is None:return False
        q=intersection.data[:4];m=intersection.data[4];other=next(f for f in facts if f is not intersection)
        if rule=='para_diagonal_halves':return other==_pred('parallelogram',q,response) and any(claim==_expected(_len(q[k],m)+'='+_len(q[k+2],m),response) for k in range(2))
        if rule=='diagonal_right_angle':return other==_pred('diagonals_perp',q,response) and any(claim==_expected(_ang(q[k],m,q[(k+1)%4])+'=90',response) for k in range(4))
        if other.kind!='parallel_sides':return False
        return any(other==_pred('parallel_sides',(a,b,c,d),response) and claim in [_expected(_ang(b,a,m)+'='+_ang(d,c,m),response),_expected(_ang(a,b,m)+'='+_ang(c,d,m),response)] for a,b,c,d in quad_orders(q))
    if rule=='rectangle_definition' and claim.kind=='rectangle' and len(facts)==5:
        return Counter(facts)==Counter([_pred('convex_quad',claim.data,response),*[_expected(angle+'=90',response) for angle in _quad_angles(claim.data)]])
    if rule=='rhombus_definition' and claim.kind=='rhombus' and len(facts)==4:
        if _pred('parallelogram',claim.data,response) not in facts:return False
        eqs=[f for f in facts if f.kind=='eq']
        if len(eqs)!=3:return False
        q=claim.data;sides=[_len(q[k],q[(k+1)%4]) for k in range(4)];graph={k:set() for k in range(4)}
        for fact in eqs:
            matches=[(i,j) for i in range(4) for j in range(i+1,4) if fact==_expected(sides[i]+'='+sides[j],response)]
            if not matches:return False
            for i,j in matches:graph[i].add(j);graph[j].add(i)
        seen={0}
        for _ in range(4):seen|={other for k in seen for other in graph[k]}
        return len(seen)==4
    if rule=='square_definition' and claim.kind=='square' and len(facts)==2:return Counter(facts)==Counter([_pred('rectangle',claim.data,response),_pred('rhombus',claim.data,response)])
    return False

def parallel_foundation_rule(rule,entries,claim,response):
    facts=_facts(entries)
    if rule.startswith('external_aux_') and _single(entries,'external_aux'):
        a,b,c,d,e,f=facts[0].data
        texts={
            'external_aux_triangles':[f'triangle({a},{e},{b})',f'triangle({c},{e},{f})',f'triangle({f},{c},{d})'],
            'external_aux_lengths':[_len(a,e)+'='+_len(e,c),_len(b,e)+'='+_len(e,f)],
            'external_aux_vertical':[_ang(a,e,b)+'='+_ang(c,e,f)],
            'external_aux_rays':[_ang(b,a,e)+'='+_ang(b,a,c),_ang(f,c,e)+'='+_ang(a,c,f)],
            'external_aux_inside':[f'inside({f},{a},{c},{d})'],
            'external_aux_opposites':[f'opposite({a},{e},{c})',f'opposite({b},{e},{f})',f'noncollinear({a},{e},{b})']}.get(rule,[])
        return any(claim==_expected(text,response) for text in texts)
    if rule=='elementary_exterior_bound' and len(facts)==2:
        tri=next((fact for fact in facts if fact.kind=='triangle'),None);op=next((fact for fact in facts if fact.kind=='opposite'),None)
        if tri is None or op is None:return False
        first,c,last=op.data;inside=[name for name in (first,last) if name in tri.data];outside=[name for name in (first,last) if name not in tri.data]
        if c not in tri.data or len(inside)!=1 or len(outside)!=1:return False
        b=inside[0];d=outside[0];a=next(name for name in tri.data if name not in (b,c))
        return claim==_expected(_ang(a,c,d)+'>'+_ang(c,a,b),response)
    if rule=='transversal_geometry' and _single(entries,'transversal'):
        a,o,b,c,p,d,s=facts[0].data
        return any(claim==_expected(text,response) for text in [f'opposite({a},{o},{b})',f'opposite({c},{p},{d})',f'opposite({o},{p},{s})',f'noncollinear({a},{o},{p})',f'noncollinear({c},{p},{o})'])
    if rule=='intersection_topology' and len(facts)==1 and facts[0].kind in ('intersection_left','intersection_right'):
        a,o,b,c,p,d,s,q=facts[0].data;left=facts[0].kind=='intersection_left'
        texts=[f'triangle({o},{p},{q})',f'opposite({q},{p},{d})' if left else f'opposite({q},{o},{a})',_ang(p,o,q)+'='+_ang(a,o,p) if left else _ang(o,p,q)+'='+_ang(o,p,d)]
        return any(claim==_expected(text,response) for text in texts)
    if rule in ('copied_configuration','copied_angle') and _single(entries,'copied_alternate'):
        a,o,b,c,p,d,s,u,v=facts[0].data
        return claim==_pred('transversal',(a,o,b,u,p,v,s),response) if rule=='copied_configuration' else claim==_expected(_ang(a,o,p)+'='+_ang(o,p,v),response)
    if rule in ('alternate_criterion','alternate_property') and len(facts)==2:
        config=next((fact for fact in facts if fact.kind=='transversal'),None)
        if config is None:return False
        a,o,b,c,p,d,s=config.data;other=next(fact for fact in facts if fact is not config);equal=_expected(_ang(a,o,p)+'='+_ang(o,p,d),response);parallel=_pred('parallel_sides',(a,b,c,d),response)
        return other==equal and claim==parallel if rule=='alternate_criterion' else other==parallel and claim==equal
    if rule in ('parallel_unique','coincident_angle'):
        configs=[fact for fact in facts if fact.kind=='transversal']
        if len(configs)!=2:return False
        first,second=configs;a,o,b,c,p,d,s=first.data;aa,oo,bb,u,pp,v,ss=second.data
        if (a,o,b,p,s)!=(aa,oo,bb,pp,ss):return False
        line=_pred('same_line',(c,d,u,v),response)
        if rule=='parallel_unique':return len(facts)==4 and Counter(facts)==Counter([first,second,_pred('parallel_sides',(a,b,c,d),response),_pred('parallel_sides',(a,b,u,v),response)]) and claim==line
        return len(facts)==3 and line in facts and claim==_expected(_ang(o,p,d)+'='+_ang(o,p,v),response)
    return False

def new_foundation_construction(rule,entries,claim,response,introduced):
    facts=_facts(entries);fresh=[]
    if rule=='construct_exterior_aux' and claim.kind=='external_aux' and len(facts)==2:
        a,b,c,d,e,f=claim.data;needed=[_pred('triangle',(a,b,c),response),_pred('opposite',(b,c,d),response)]
        if Counter(facts)!=Counter(needed):return False
        fresh=[e,f]
    elif rule=='construct_intersection' and claim.kind=='intersection_cases' and len(facts)==2:
        config=Fact('transversal',claim.data[:7]);a,o,b,c,p,d,s,q=claim.data;negative=Fact('not',(_pred('parallel_sides',(a,b,c,d),response),))
        if Counter(facts)!=Counter([config,negative]):return False
        fresh=[q]
    elif rule=='copy_alternate' and claim.kind=='copied_alternate' and _single(entries,'transversal'):
        if claim.data[:7]!=facts[0].data:return False
        fresh=list(claim.data[7:])
    else:return False
    if any(name in introduced or name not in response.get('freshPoints',[]) for name in fresh):return False
    introduced.update(fresh);return True

def rule_valid(rule,entries,claim,weights,response):
    facts=_facts(entries)
    if rule=='copy':return len(facts)==1 and claim==facts[0]
    if rule=='reflexive':return not facts and claim==Fact('eq',())
    if rule in ('congruence_SSS','congruence_SAS','congruence_ASA','right_HL','right_HA','right_LA','cpctc'):return congruence_rule(rule,entries,claim,response)
    if rule in ('diagonals_equal_definition','rectangle_convex','rectangle_angle','rhombus_para','equal_angles_sides','construct_fan','fan_rays','fan_pieces','fan_partition','polygon_supplements','para_convex','para_definition','para_sides','para_angles','quad_triangles','quad_angle_split','quad_angles_sum','parallel_angles','parallel_from_alternate','parallel_from_same_side','para_from_definition','para_both_sides','diag_triangles','diag_vertical','parallel_intersection_angles','para_diagonal_halves','diagonal_right_angle','rectangle_definition','rhombus_definition','square_definition'):return polygon_quad_rule(rule,entries,claim,response)
    if rule.startswith('external_aux_') or rule in ('elementary_exterior_bound','transversal_geometry','intersection_topology','copied_configuration','copied_angle','alternate_criterion','alternate_property','parallel_unique','coincident_angle'):return parallel_foundation_rule(rule,entries,claim,response)
    if rule=='rearrange':return len(facts)==1 and facts[0].kind in ('eq','gt','ge') and claim==facts[0]
    if rule=='combine':
        if not 1<=len(facts)<=MAX_REFS or len(weights)!=len(facts) or any(fact.kind not in ('eq','gt','ge') for fact in facts):return False
        coefficients=[]
        for raw in weights:
            if not isinstance(raw,str) or len(raw)>24 or not re.fullmatch(r'[+-]?\d+(?:/\d+)?',raw):return False
            try:value=Q(raw)
            except (ValueError,ZeroDivisionError):return False
            if not value:return False
            coefficients.append(value)
        if any(fact.kind!='eq' and coefficient<0 for fact,coefficient in zip(facts,coefficients)):return False
        kind='gt' if any(fact.kind=='gt' for fact in facts) else 'ge' if any(fact.kind=='ge' for fact in facts) else 'eq';result={}
        for entry,coefficient in zip(entries,coefficients):result=_add(result,dict(entry.linear if entry.linear is not None else entry.fact.data),coefficient)
        return claim==algebra(kind,result)
    if rule=='straight_angle' and _single(entries,'opposite'):
        a,o,b=facts[0].data;return claim==_expected(_ang(a,o,b)+'=180',response)
    if rule=='angle_addition' and _single(entries,'inside'):
        c,a,o,b=facts[0].data;return claim==_expected(_ang(a,o,b)+'='+_ang(a,o,c)+'+'+_ang(c,o,b),response)
    if rule=='linear_pair' and len(facts)==2:
        opposite=next((fact for fact in facts if fact.kind=='opposite'),None);noncollinear=next((fact for fact in facts if fact.kind=='noncollinear'),None)
        if not opposite or not noncollinear:return False
        a,o,b=opposite.data;others=set(noncollinear.data)-{a,o,b}
        if o not in noncollinear.data or len(others)!=1 or not ({a,b}&set(noncollinear.data)):return False
        c=next(iter(others));return claim==_expected(_ang(a,o,c)+'+'+_ang(c,o,b)+'=180',response)
    if rule in ('triangle_sum','positive_angle','triangle_noncollinear','triangle_distinct') and _single(entries,'triangle'):
        a,b,c=facts[0].data
        if rule=='triangle_sum':return claim==_expected(_ang(b,a,c)+'+'+_ang(a,b,c)+'+'+_ang(a,c,b)+'=180',response)
        if rule=='triangle_noncollinear':return claim==Fact('noncollinear',facts[0].data)
        if rule=='triangle_distinct':return claim.kind=='distinct' and set(claim.data)<set(facts[0].data)
        return any(claim==_expected(_ang(x,o,y)+'>0',response) for o,x,y in ((a,b,c),(b,a,c),(c,a,b)))
    if rule in ('aux_partition','aux_left_alternate','aux_right_alternate') and _single(entries,'aux_parallel'):
        a,b,c,d,e=facts[0].data
        text=(_ang(d,a,b)+'+'+_ang(b,a,c)+'+'+_ang(c,a,e)+'=180' if rule=='aux_partition' else _ang(d,a,b)+'='+_ang(a,b,c) if rule=='aux_left_alternate' else _ang(c,a,e)+'='+_ang(b,c,a))
        return claim==_expected(text,response)
    if rule=='contradiction' and len(facts)==2:return claim.kind=='false' and (facts[0]==Fact('not',(facts[1],)) or facts[1]==Fact('not',(facts[0],)))
    if rule=='algebra_contradiction' and len(facts)==1:
        fact=facts[0];value=dict(fact.data) if fact.kind in ('eq','gt','ge') else None
        return claim.kind=='false' and value is not None and not set(value)-{''} and (value.get('',Q(0))!=0 if fact.kind=='eq' else value.get('',Q(0))<=0 if fact.kind=='gt' else value.get('',Q(0))<0)
    return False

def decode(raw):
    if not isinstance(raw,str) or not raw or len(raw)>MAX_LENGTH:raise AnswerError('Общий предел доказательства8192 знака.')
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise AnswerError('Названия полей доказательства повторяются.')
            value[key]=item
        return value
    try:return json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать доказательство.') from None

def verify(raw,response):
    value=decode(raw)
    additional=response.get('allowAdditional') is True;keys={'steps','final','extra'} if additional else {'steps','final'}
    if not isinstance(value,dict) or set(value)!=keys or not isinstance(value['steps'],list) or not 1<=len(value['steps'])<=MAX_STEPS or not isinstance(value['final'],list) or not 1<=len(value['final'])<=4:raise AnswerError('Нужны1…32 собственных шага и1…4 ссылки итогового вывода.')
    symbols(response);givens=response.get('givens',[]);goals=[parse_fact(text,response) for text in response.get('goals',[])]
    if not 1<=len(goals)<=4 or not isinstance(givens,list) or len(givens)>16:raise AnswerError('Неизвестная постановка доказательства.')
    environment={};introduced=set(response['symbols']['points'])-set(response.get('freshPoints',[]));assumption=None;allowed=set(response.get('allowedRules',[]))
    for index,given in enumerate(givens,1):
        if given.get('id')!='g'+str(index):raise AnswerError('Нарушены номера исходных фактов.')
        environment[given['id']]=Entry(parse_fact(given['fact'],response),linear=raw_linear(given['fact'],response))
    extra_dependencies=frozenset()
    if additional:
        extra=value['extra'];completion=response.get('completion',{});p=completion.get('first',[]);q=completion.get('second',[])
        if response.get('method')=='contradiction' or not isinstance(extra,list) or len(extra)!=1 or len(p)!=3 or len(q)!=3:raise AnswerError('В этой условной задаче нужно самостоятельно добавить ровно одно недостающее равенство.')
        candidate=parse_fact(extra[0],response)
        possible=[_expected(_len(p[i],p[j])+'='+_len(q[i],q[j]),response) for i,j in ((0,1),(1,2),(0,2))]
        possible += [_expected(_ang(p[(k+1)%3],p[k],p[(k+2)%3])+'='+_ang(q[(k+1)%3],q[k],q[(k+2)%3]),response) for k in range(3)]
        if candidate not in possible or candidate in {entry.fact for entry in environment.values()}:raise AnswerError('Дополнением служит новое соответствующее равенство сторон или углов, а не готовая цель или повтор данного.')
        extra_dependencies=frozenset(('h1',));environment['h1']=Entry(candidate,extra_dependencies,False,raw_linear(extra[0],response))
    for index,step in enumerate(value['steps'],1):
        if not isinstance(step,dict) or not {'rule','refs','claim'}<=set(step) or set(step)-{'rule','refs','claim','weights'}:raise AnswerError(f'Шаг{index}: нужны правило, ссылки и собственный вывод.')
        rule=step['rule'];refs=step['refs'];weights=step.get('weights',[])
        if not isinstance(rule,str) or rule not in allowed or not isinstance(refs,list) or len(refs)>MAX_REFS or any(not isinstance(ref,str) or ref not in environment for ref in refs) or len(set(refs))!=len(refs) or not isinstance(weights,list) or len(weights)>MAX_REFS:raise AnswerError(f'Шаг{index}: правило недоступно либо ссылка не является предыдущим шагом/данным.')
        if rule!='combine' and weights:raise AnswerError('Коэффициенты используются только правилом combine.')
        claim=parse_fact(step['claim'],response);entries=[environment[ref] for ref in refs];dependencies=frozenset().union(*(entry.assumptions for entry in entries));discharged=any(entry.discharged for entry in entries)
        if rule=='assume_negation':
            if response.get('method')!='contradiction' or assumption or refs or len(goals)!=1 or claim!=Fact('not',(goals[0],)):raise AnswerError('Допускается только точное формальное отрицание единственной цели; произвольный более сильный факт предполагать нельзя.')
            assumption='s'+str(index);dependencies=frozenset((assumption,))
        elif rule in ('case_left','case_right'):
            kind='intersection_left' if rule=='case_left' else 'intersection_right';token=('caseL:' if rule=='case_left' else 'caseR:')+(refs[0] if refs else '')
            if len(entries)!=1 or entries[0].fact.kind!='intersection_cases' or claim!=Fact(kind,entries[0].fact.data):raise AnswerError('Ветвь должна быть ровно одним из двух геометрических положений данного пересечения.')
            dependencies=dependencies|frozenset((token,))
        elif rule=='cases_join':
            candidates=[(ref,entry) for ref,entry in zip(refs,entries) if entry.fact.kind=='intersection_cases'];false_entries=[entry for entry in entries if entry.fact.kind=='false']
            if len(entries)!=3 or len(candidates)!=1 or len(false_entries)!=2 or claim.kind!='false':raise AnswerError('Нужны разбиение на два случая и противоречие в КАЖДОЙ отдельной ветви.')
            case_ref,_=candidates[0];left='caseL:'+case_ref;right='caseR:'+case_ref
            le=next((entry for entry in false_entries if left in entry.assumptions and right not in entry.assumptions),None);re=next((entry for entry in false_entries if right in entry.assumptions and left not in entry.assumptions),None)
            if le is None or re is None or le.assumptions-{left}!=re.assumptions-{right}:raise AnswerError('Нельзя смешивать несовместимые ветви или пропускать одно положение пересечения.')
            dependencies=frozenset(le.assumptions-{left})
        elif rule=='discharge':
            if not assumption or len(entries)!=1 or entries[0].fact.kind!='false' or entries[0].assumptions!=frozenset((assumption,)) or claim!=goals[0]:raise AnswerError('Снятие предположения требует противоречия, действительно зависящего от отрицания цели.')
            dependencies=frozenset();discharged=True
        elif rule=='construct_parallel':
            if not _single(entries,'triangle') or claim.kind!='aux_parallel':raise AnswerError('Для конструкции нужны треугольник и запись aux_parallel(A,B,C,D,E).')
            a,b,c,d,e=claim.data
            if set((a,b,c))!=set(entries[0].fact.data) or d in introduced or e in introduced or d not in response.get('freshPoints',[]) or e not in response.get('freshPoints',[]):raise AnswerError('Вспомогательные точки должны быть новыми и принадлежать разрешённому набору.')
            introduced.update((d,e))
        elif rule in ('construct_exterior_aux','construct_intersection','copy_alternate'):
            if not new_foundation_construction(rule,entries,claim,response,introduced):raise AnswerError('Конструкция не следует из этих данных либо вспомогательные точки не новые.')
        elif not rule_valid(rule,entries,claim,weights,response):raise AnswerError(f'Шаг{index}: указанные посылки не обосновывают написанный вывод данным правилом.')
        environment['s'+str(index)]=Entry(claim,dependencies,discharged,raw_linear(step['claim'],response))
    final=value['final']
    if any(not isinstance(ref,str) or ref not in environment for ref in final) or len(set(final))!=len(final):raise AnswerError('Итог должен ссылаться на существующие доказанные факты.')
    entries=[environment[ref] for ref in final]
    if {entry.fact for entry in entries}!=set(goals) or any(entry.assumptions!=extra_dependencies for entry in entries):return False
    if response.get('method')=='contradiction' and any(not entry.discharged for entry in entries):return False
    return True

def describe(raw,response):
    try:
        value=decode(raw)
        if response.get('mode')=='parts':
            if not isinstance(value,dict):return '—'
            rows=[]
            for key,label in [('premises','Условие'),('conclusions','Вывод'),('conversePremises','Условие обращения'),('converseConclusions','Вывод обращения')]:
                if not isinstance(value.get(key),list) or any(not isinstance(item,str) for item in value[key]):return '—'
                rows.append(label+': '+'; '.join(value[key]))
            return '\n'.join(rows+[str(value.get('category','')),str(value.get('converseTruth',''))])
        if not isinstance(value,dict) or not isinstance(value.get('steps'),list):return '—'
        rows=['h'+str(index)+': '+str(fact)+' (добавленное условие)' for index,fact in enumerate(value.get('extra',[]),1)]
        rows += ['s'+str(index)+': '+str(step.get('claim',''))+' ['+str(step.get('rule',''))+'; '+','.join(step.get('refs',[]))+']' for index,step in enumerate(value['steps'],1) if isinstance(step,dict)]
        return '\n'.join(rows)
    except (AnswerError,TypeError,ValueError):return '—'

def check_counterexample(value,response):
    from .grading import parse_number
    names=response.get('counterexamplePoints',[])
    if not isinstance(value,dict) or set(value)!=set(names) or not 3<=len(names)<=4:raise AnswerError('Для ложного обращения нужны собственные координаты всех указанных точек.')
    points=[]
    for name in names:
        pair=value[name]
        if not isinstance(pair,list) or len(pair)!=2:raise AnswerError('У каждой точки контрпримера нужны обе координаты.')
        parsed=[]
        for raw in pair:
            if not isinstance(raw,str) or not raw.strip() or len(raw)>32:raise AnswerError('Координаты контрпримера вводятся точными числами/дробями.')
            coordinate=parse_number(raw)
            if coordinate is None or abs(coordinate)>10000:raise AnswerError('Координаты контрпримера по модулю не больше10000.')
            parsed.append(coordinate)
        points.append(tuple(parsed))
    def sub(a,b):return (a[0]-b[0],a[1]-b[1])
    def dot(a,b):return a[0]*b[0]+a[1]*b[1]
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    if len(points)!=4:return False
    edges=[sub(points[(k+1)%4],points[k]) for k in range(4)];turns=[cross(edges[k],edges[(k+1)%4]) for k in range(4)]
    if not (all(turn>0 for turn in turns) or all(turn<0 for turn in turns)):return False
    para=cross(edges[0],edges[2])==0 and cross(edges[1],edges[3])==0;rectangle=para and dot(edges[0],edges[1])==0;rhombus=para and len({dot(edge,edge) for edge in edges})==1;square=rectangle and rhombus
    diagonal1=sub(points[2],points[0]);diagonal2=sub(points[3],points[1]);equal=dot(diagonal1,diagonal1)==dot(diagonal2,diagonal2);perp=dot(diagonal1,diagonal2)==0
    rule=response.get('counterexampleRule')
    return equal and not rectangle if rule=='equal_diags_not_rectangle' else perp and not rhombus if rule=='perp_diags_not_rhombus' else equal and not square if rule=='equal_diags_not_square' else False

def check_parts(raw,response,target):
    value=decode(raw);expected=decode(target)
    keys={'premises','conclusions','conversePremises','converseConclusions','category','converseTruth','counterexample'}
    if not isinstance(value,dict) or set(value)!=keys:raise AnswerError('Нужны условие, заключение, обе части обращения, вид утверждения и истинность обращения.')
    for key in ('premises','conclusions','conversePremises','converseConclusions'):
        parts=value[key]
        if not isinstance(parts,list) or not 1<=len(parts)<=4:raise AnswerError('Каждая логическая часть содержит1…4 собственных факта.')
        parsed=[parse_fact(part,response) for part in parts]
        if len(set(parsed))!=len(parsed):raise AnswerError('Не дублируй один факт в логической части.')
        if set(parsed)!={parse_fact(part,response) for part in expected[key]}:return False
    if value['category'] not in ('axiom','theorem','definition') or value['converseTruth'] not in ('true','false'):raise AnswerError('Выбери вид утверждения и истинность обращения.')
    if value['category']!=expected['category'] or value['converseTruth']!=expected['converseTruth']:return False
    if expected['converseTruth']=='false':return check_counterexample(value['counterexample'],response)
    return value['counterexample']=={}

def matches(raw,response,target=None):
    if raw is None:return False
    if response.get('mode')=='metric':
        from .geometry_metric_proof import matches as metric_matches
        return metric_matches(raw,response,target)
    return check_parts(raw,response,target) if response.get('mode')=='parts' else verify(raw,response)
