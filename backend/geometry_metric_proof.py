"""Bounded exact polynomial certificates for student-authored metric proofs.

This is a deliberately limited language, not a general theorem prover. Products
are formal polynomials; square-root constants are reduced exactly. Unknown
denominators are forbidden, and cancellation requires explicit positivity.
"""
from collections import Counter
from fractions import Fraction as Q
import itertools
import re

from .grading import AnswerError
from . import geometry_proof as base
from . import exact_radicals as radicals

MAX_TERMS=64;MAX_DEGREE=6;MAX_TOKENS=120;MAX_DEPTH=16
ATOM=re.compile(r'(?:len|ang|sin|cos|tg|ctg)\([A-Za-z][A-Za-z0-9_]{0,7}(?:,[A-Za-z][A-Za-z0-9_]{0,7}){1,2}\)|sqrt\([23]\)')
TOKEN=re.compile(ATOM.pattern+r'|\d+(?:\.\d*)?|\.\d+|[()+*/^\-]')
PREDICATES={'triangle':3,'right_triangle':3,'altitude':4,'eq_altitude':4,'equilateral':3,'similar':6,'congruent':6,'scaled_copy':7,'right_double':4,'median_double':5,'median':4,'side_cut':4,'side_trichotomy':3}

def clean(p):
    p={m:c for m,c in p.items() if c}
    if len(p)>MAX_TERMS or any(len(m)>MAX_DEGREE or c.numerator.bit_length()>160 or c.denominator.bit_length()>160 for m,c in p.items()):raise AnswerError('Многочлен превышает предел сложности.')
    return p

def add(p,q,k=Q(1)):
    out=dict(p)
    for m,c in q.items():out[m]=out.get(m,Q(0))+k*c
    return clean(out)

def scale(p,k):return clean({m:c*k for m,c in p.items()})

def mul(p,q):
    if len(p)*len(q)>4096:raise AnswerError('Слишком много произведений.')
    out={}
    for m,c in p.items():
        for n,d in q.items():
            terms=list(m+n);coefficient=c*d
            for radical,value in (('sqrt(2)',2),('sqrt(3)',3)):
                count=terms.count(radical);coefficient*=value**(count//2);terms=[t for t in terms if t!=radical]+([radical] if count%2 else [])
            key=tuple(sorted(terms));out[key]=out.get(key,Q(0))+coefficient
    return clean(out)

def power(p,n):
    out={():Q(1)}
    for _ in range(n):out=mul(out,p)
    return out

def polynomial(raw,response):
    if not isinstance(raw,str) or len(raw)>240:raise AnswerError('Выражение должно быть не длиннее240 знаков.')
    source=re.sub(r'\s+','',raw).replace('−','-');tokens=TOKEN.findall(source);at=0;depth=0
    if not source or len(tokens)>MAX_TOKENS or ''.join(tokens)!=source:raise AnswerError('Разрешены len/ang/sin/cos/tg/ctg, sqrt(2), sqrt(3), числа и + - * / ^.')
    points,_=base.symbols(response)
    def bounded(value):return clean(value)
    def expression():
        nonlocal at
        value=product()
        while at<len(tokens) and tokens[at] in ('+','-'):
            op=tokens[at];at+=1;value=add(value,product(),Q(1 if op=='+' else -1))
        return value
    def product():
        nonlocal at
        value=unary()
        while at<len(tokens) and tokens[at] in ('*','/'):
            op=tokens[at];at+=1;other=unary()
            if op=='*':value=mul(value,other)
            else:
                if set(other)-{()} or not other.get(()):raise AnswerError('Делить можно только на ненулевое рациональное число. Отношение запиши перекрёстным произведением.')
                value=scale(value,1/other[()])
        return value
    def unary():
        nonlocal at,depth
        depth+=1
        if depth>MAX_DEPTH or at>=len(tokens):raise AnswerError('Слишком глубокое или незаконченное выражение.')
        token=tokens[at];at+=1
        if token in ('+','-'):value=scale(unary(),Q(1 if token=='+' else -1))
        elif token=='(':
            value=expression()
            if at>=len(tokens) or tokens[at]!=')':raise AnswerError('Закрой скобки.')
            at+=1
        elif ATOM.fullmatch(token):
            if token.startswith('sqrt'):key=token
            else:
                kind,args=token.split('(');args=args[:-1].split(',');expected=2 if kind=='len' else 3
                if len(args)!=expected or any(name not in points for name in args) or len(set(args))!=len(args):raise AnswerError('У величины неверные или неизвестные точки.')
                if kind=='len':args.sort()
                else:args=[min(args[0],args[2]),args[1],max(args[0],args[2])]
                key=kind+'('+','.join(args)+')'
            value={(key,):Q(1)}
        elif re.fullmatch(r'\d+(?:\.\d*)?|\.\d+',token):
            if len(token)>24:raise AnswerError('Число слишком длинное.')
            value={():Q(token)}
        else:raise AnswerError('Неверный элемент выражения.')
        if at<len(tokens) and tokens[at]=='^':
            at+=1
            if at>=len(tokens) or not re.fullmatch(r'[0-6]',tokens[at]):raise AnswerError('Степень должна быть целым числом0…6.')
            exponent=int(tokens[at]);at+=1;value=power(value,exponent)
        depth-=1;return bounded(value)
    value=expression()
    if at!=len(tokens):raise AnswerError('Лишние элементы выражения.')
    return clean(value)

def equation(kind,p):
    p=clean(p)
    if p:
        # sqrt(2),sqrt(3) are exact constant coefficients, not independent
        # geometric variables. Normalizing over Q(sqrt(2),sqrt(3)) accepts
        # sqrt(3)*tg=1 and tg=sqrt(3)/3 as the same equality.
        if any(t.startswith('sqrt') for m in p for t in m):
            groups={}
            for monomial,coefficient in p.items():
                key=tuple(t for t in monomial if not t.startswith('sqrt'))
                value=radicals.rational(coefficient)
                for term in monomial:
                    if term.startswith('sqrt'):value*=radicals.sqrt(int(term[5:-1]))
                groups[key]=groups.get(key,radicals.rational(0))+value
            pivot=groups[sorted(groups)[0]]
            if kind!='eq' and pivot<0:pivot=-pivot
            normalized={}
            for monomial,coefficient in groups.items():
                for basis,value in (coefficient/pivot).terms:
                    key=tuple(sorted(monomial+tuple('sqrt('+str(prime)+')' for prime in basis)))
                    normalized[key]=value
            p=clean(normalized)
        else:
            pivot=p[sorted(p)[0]];p=scale(p,1/(pivot if kind=='eq' else abs(pivot)))
    return base.Fact(kind,tuple(sorted(p.items())))

def parse(raw,response):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>240:raise AnswerError('Факт должен содержать1…240 знаков.')
    source=re.sub(r'\s+','',raw).replace('−','-')
    if source=='false':return base.Fact('false')
    match=re.fullmatch(r'([a-z_]+)\(([A-Za-z0-9_,]+)\)',source)
    if match and match[1] in PREDICATES:
        kind=match[1];args=match[2].split(',');points,_=base.symbols(response)
        if len(args)!=PREDICATES[kind] or any(name not in points for name in args):raise AnswerError('Неизвестные точки конфигурации.')
        if kind in ('similar','congruent'):
            if len(set(args[:3]))!=3 or len(set(args[3:]))!=3:raise AnswerError('В каждом треугольнике нужны разные вершины.')
            p,q=args[:3],args[3:];args=list(min(tuple(p[k] for k in order)+tuple(q[k] for k in order) for order in itertools.permutations(range(3))))
        elif len(set(args))!=len(args):raise AnswerError('В конфигурации нужны разные обозначения.')
        elif kind in ('triangle','equilateral'):args.sort()
        elif kind in ('right_triangle','altitude','eq_altitude'):args=[*sorted(args[:2]),*args[2:]]
        return base.Fact(kind,tuple(args))
    relation=re.search(r'>|=',source)
    if not relation or re.search(r'[=<>!]',source[relation.end():]):raise AnswerError('Нужны равенство или строгое неравенство.')
    p=add(polynomial(source[:relation.start()],response),polynomial(source[relation.end():],response),Q(-1));return equation('eq' if relation[0]=='=' else 'gt',p)

def raw_poly(raw,response):
    source=re.sub(r'\s+','',raw).replace('−','-');match=re.search(r'>|=',source)
    if not match:return None
    return add(polynomial(source[:match.start()],response),polynomial(source[match.end():],response),Q(-1))

def expected(text,response):return parse(text,response)
def length(a,b):return f'len({a},{b})'
def angle(a,o,b):return f'ang({a},{o},{b})'
def pred(kind,args,response):return expected(kind+'('+','.join(args)+')',response)
def pairs(t):return ((t[0],t[1]),(t[0],t[2]),(t[1],t[2]))

def algebra_rule(rule,entries,claim,weights,response):
    facts=[entry.fact for entry in entries]
    if rule in ('copy','rearrange'):return len(facts)==1 and claim==facts[0]
    if rule=='reflexive':return not facts and claim==base.Fact('eq',())
    if rule=='polynomial_combine':
        if not facts or len(weights)!=len(facts) or any(f.kind!='eq' for f in facts) or claim.kind!='eq':return False
        value={}
        for entry,weight in zip(entries,weights):
            factor=polynomial(weight,response)
            if not factor:return False
            value=add(value,mul(entry.linear or {},factor))
        return claim==equation('eq',value)
    if rule=='cancel_positive' and len(entries)==2 and claim.kind=='eq':
        eq=next((e for e in entries if e.fact.kind=='eq'),None);positive=next((e for e in entries if e.fact.kind=='gt'),None)
        return eq is not None and positive is not None and bool(positive.linear) and eq.fact==equation('eq',mul(dict(claim.data),positive.linear))
    if rule=='positive_constant' and not entries and claim.kind=='gt':
        p=dict(claim.data)
        return len(p)==1 and all(t in ('sqrt(2)','sqrt(3)') for t in next(iter(p))) and next(iter(p.values()))>0
    if rule=='positive_product' and len(entries)==2 and all(f.kind=='gt' for f in facts):return claim==equation('gt',mul(entries[0].linear,entries[1].linear))
    if rule=='positive_square_root' and len(entries)==3 and claim.kind=='eq':
        eq=next((f for f in facts if f.kind=='eq'),None);positive=[e for e in entries if e.fact.kind=='gt']
        if eq is None or len(positive)!=2:return False
        u,v=positive[0].linear,positive[1].linear
        return eq==equation('eq',add(mul(u,u),mul(v,v),Q(-1))) and claim in (equation('eq',add(u,v,Q(-1))),equation('eq',add(v,u,Q(-1))))
    return False

def geometry_rule(rule,entries,claim,response):
    facts=[e.fact for e in entries]
    if rule in ('right_double_triangle','right_double_halves','right_double_linear','right_double_split','median_aux_triangle','median_halves','median_vertical','median_rays','median_split','equal_angles_sides','right_triangle_definition'):
        from .right_triangle_properties import rule as right_property_rule
        return right_property_rule(rule,entries,claim,response)
    if rule.startswith('congruence_'):
        from .geometry_similarity_proof import congruence
        return congruence(rule,entries,claim,response)
    if rule=='cpctc' and len(facts)==1 and facts[0].kind=='congruent':
        p,q=facts[0].data[:3],facts[0].data[3:]
        texts=[length(p[i],p[j])+'='+length(q[i],q[j]) for i,j in ((0,1),(0,2),(1,2))]
        texts += [angle(p[(k+1)%3],p[k],p[(k+2)%3])+'='+angle(q[(k+1)%3],q[k],q[(k+2)%3]) for k in range(3)]
        return any(claim==expected(text,response) for text in texts)
    if len(facts)==1:
        fact=facts[0];kind=fact.kind;t=fact.data
        if kind in ('right_triangle','altitude','eq_altitude','equilateral','triangle'):
            a,b,c=t[:3];triangles=[(a,b,c)]
            if kind=='altitude':triangles.extend(((a,c,t[3]),(b,c,t[3])))
            if kind=='eq_altitude':triangles.extend(((a,c,t[3]),(b,c,t[3])))
            if rule=='triangle_extract':return any(claim==pred('triangle',triangle,response) for triangle in triangles)
            if rule=='positive_length':return any(claim==expected(length(x,y)+'>0',response) for triangle in triangles for x,y in pairs(triangle))
        if kind=='triangle' and rule=='triangle_sum':return claim==expected('+'.join(angle(t[(k+1)%3],t[k],t[(k+2)%3]) for k in range(3))+'=180',response)
        if kind=='right_triangle':
            a,b,c=t;hyp=length(a,b)
            if rule=='right_angle':return claim==expected(angle(a,c,b)+'=90',response)
            if rule=='acute_complement':return claim==expected(angle(b,a,c)+'+'+angle(a,b,c)+'=90',response)
            if rule=='pythagoras':return claim==expected(length(a,c)+'^2+'+length(b,c)+'^2='+hyp+'^2',response)
            for x,y in ((a,b),(b,a)):
                acute=angle(y,x,c);opposite=length(y,c);adjacent=length(x,c)
                if rule=='trig_definition' and any(claim==expected(text,response) for text in (acute.replace('ang','sin')+'*'+hyp+'='+opposite,acute.replace('ang','cos')+'*'+hyp+'='+adjacent,acute.replace('ang','tg')+'*'+adjacent+'='+opposite,acute.replace('ang','ctg')+'*'+opposite+'='+adjacent)):return True
                if rule=='trig_positive' and any(claim==expected(acute.replace('ang',f)+'>0',response) for f in ('sin','cos','tg','ctg')):return True
        if kind in ('altitude','eq_altitude'):
            a,b,c,h=t
            if rule=='height_right':return any(claim==pred('right_triangle',q,response) for q in ((a,c,h),(b,c,h)))
            if rule=='height_rays':return claim in (expected(angle(b,a,c)+'='+angle(h,a,c),response),expected(angle(a,b,c)+'='+angle(h,b,c),response))
            if rule=='height_partition':return claim==expected(length(a,b)+'='+length(a,h)+'+'+length(h,b),response)
            if rule=='metric_projection' and kind=='altitude':return any(claim==expected(text,response) for text in (length(a,c)+'^2='+length(a,b)+'*'+length(a,h),length(b,c)+'^2='+length(a,b)+'*'+length(b,h),length(c,h)+'^2='+length(a,h)+'*'+length(b,h)))
            if kind=='eq_altitude':
                if rule=='equilateral_half':return any(claim==expected(text,response) for text in (length(a,c)+'=2*'+length(a,h),length(a,b)+'=2*'+length(a,h),length(b,c)+'=2*'+length(b,h)))
                if rule=='equilateral_angles':return any(claim==expected(angle(h,x,c)+'=60',response) or claim==expected(angle(x,c,h)+'=30',response) for x in (a,b))
        if kind=='equilateral':
            if rule=='equilateral_angles':return any(claim==expected(angle(t[(k+1)%3],t[k],t[(k+2)%3])+'=60',response) for k in range(3))
        if kind=='similar' and rule=='similar_products':
            p,q=t[:3],t[3:];pairlist=((0,1),(0,2),(1,2))
            return any(claim==expected(length(p[i],p[j])+'*'+length(q[k],q[l])+'='+length(p[k],p[l])+'*'+length(q[i],q[j]),response) for i,j in pairlist for k,l in pairlist if (i,j)!=(k,l))
    if rule=='isosceles_angles' and len(facts)==2:
        triangle=next((f for f in facts if f.kind=='triangle'),None);eq=next((f for f in facts if f.kind=='eq'),None)
        if triangle is None or eq is None:return False
        return any(eq==expected(length(v,a)+'='+length(v,b),response) and claim==expected(angle(v,a,b)+'='+angle(a,b,v),response) for v,a,b in itertools.permutations(triangle.data))
    if rule=='similar_AA' and claim.kind=='similar' and len(facts)==4:
        p,q=claim.data[:3],claim.data[3:];triangles=[f for f in facts if f.kind=='triangle'];eqs=[f for f in facts if f.kind=='eq']
        if Counter(triangles)!=Counter([pred('triangle',p,response),pred('triangle',q,response)]) or len(eqs)!=2:return False
        candidates=[expected(angle(p[(k+1)%3],p[k],p[(k+2)%3])+'='+angle(q[(k+1)%3],q[k],q[(k+2)%3]),response) for k in range(3)]
        return any(Counter(eqs)==Counter((candidates[i],candidates[j])) for i,j in ((0,1),(0,2),(1,2)))
    return False

def matches(raw,response,target=None):
    if response.get('proofDomain')=='side_angle_order':
        from .geometry_order_proofs import matches as order_matches
        return order_matches(raw,response,target)
    if response.get('proofDomain')=='similarity_foundations':
        from .geometry_similarity_proof import matches as similarity_matches
        return similarity_matches(raw,response,target)
    value=base.decode(raw)
    if not isinstance(value,dict) or set(value)!={'steps','final'} or not isinstance(value['steps'],list) or not 1<=len(value['steps'])<=32 or not isinstance(value['final'],list) or not 1<=len(value['final'])<=4:raise AnswerError('Нужны1…32 шага и1…4 собственные итоговые ссылки.')
    base.symbols(response);givens=response.get('givens',[]);goals=[parse(t,response) for t in response.get('goals',[])]
    if not isinstance(givens,list) or len(givens)>16 or not 1<=len(goals)<=4:raise AnswerError('Неверная постановка задачи.')
    env={};introduced=set(response['symbols']['points'])-set(response.get('freshPoints',[]));allowed=set(response.get('allowedRules',[]))
    for index,g in enumerate(givens,1):
        if g.get('id')!='g'+str(index):raise AnswerError('Неизвестный номер данных.')
        env[g['id']]=base.Entry(parse(g['fact'],response),linear=raw_poly(g['fact'],response))
    for index,step in enumerate(value['steps'],1):
        if not isinstance(step,dict) or not {'rule','refs','claim'}<=set(step) or set(step)-{'rule','refs','claim','weights'}:raise AnswerError('Шаг должен содержать правило, ссылки и вывод.')
        rule=step['rule'];refs=step['refs'];weights=step.get('weights',[])
        if not isinstance(rule,str) or rule not in allowed or not isinstance(refs,list) or len(refs)>6 or any(not isinstance(r,str) or r not in env for r in refs) or len(set(refs))!=len(refs) or not isinstance(weights,list) or len(weights)>6 or any(not isinstance(w,str) or len(w)>160 for w in weights):raise AnswerError('Неверное правило, коэффициент или ссылка; вперёд ссылаться нельзя.')
        if rule!='polynomial_combine' and weights:raise AnswerError('Множители используются только в polynomial_combine.')
        claim=parse(step['claim'],response);entries=[env[r] for r in refs]
        if rule in ('construct_height','construct_equilateral_height'):
            source='right_triangle' if rule=='construct_height' else 'equilateral';dest='altitude' if rule=='construct_height' else 'eq_altitude'
            if len(entries)!=1 or entries[0].fact.kind!=source or claim.kind!=dest:raise AnswerError('Высота строится из данного треугольника.')
            a,b,c,h=claim.data;p=entries[0].fact.data
            if (set((a,b,c))!=set(p) if source=='equilateral' else (a,b,c)!=p) or h in introduced or h not in response.get('freshPoints',[]):raise AnswerError('Неверное основание высоты или неновая точка.')
            introduced.add(h)
        elif rule in ('construct_right_double','construct_median_double'):
            from .right_triangle_properties import construct
            if not construct(rule,entries,claim,response,introduced):raise AnswerError('Неверная вспомогательная конструкция или неновые точки.')
        elif not algebra_rule(rule,entries,claim,weights,response) and not geometry_rule(rule,entries,claim,response):raise AnswerError(f'Шаг{index}: вывод не следует из указанных посылок по этому правилу.')
        env['s'+str(index)]=base.Entry(claim,linear=raw_poly(step['claim'],response))
    refs=value['final']
    if any(not isinstance(r,str) or r not in env for r in refs) or len(set(refs))!=len(refs):raise AnswerError('Итог ссылается на неизвестные факты.')
    return {env[r].fact for r in refs}==set(goals)

def describe(raw,response):return base.describe(raw,{**response,'mode':'derive'})
