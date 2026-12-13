"""Text-derived geometry oracle independent of the production model builder.

The oracle parses the actual Russian measurement story and uses a separate
squarefree-integer/Fraction field. It never calls relations(), expected(),
production trig(), or production polynomial() to establish the right result.
"""
import ast
import copy
import json
from fractions import Fraction as Q
from functools import reduce
from math import gcd
import re
import unittest

from backend import triangle_model_stage4 as M,radical_polynomials as P
from backend.grading import AnswerError


class Surd:
    """Independent sparse sum of rational coefficients times sqrt(d)."""
    def __init__(self,value=0,terms=None):
        self.terms={d:Q(c) for d,c in (terms if terms is not None else {1:Q(value)}).items() if c}
    @staticmethod
    def coerce(value):return value if isinstance(value,Surd) else Surd(value)
    def __bool__(self):return bool(self.terms)
    def __eq__(self,other):return self.terms==self.coerce(other).terms
    def __neg__(self):return Surd(terms={d:-c for d,c in self.terms.items()})
    def __add__(self,other):
        out=dict(self.terms)
        for d,c in self.coerce(other).terms.items():out[d]=out.get(d,Q(0))+c
        return Surd(terms=out)
    __radd__=__add__
    def __sub__(self,other):return self+-self.coerce(other)
    def __rsub__(self,other):return self.coerce(other)+-self
    def __mul__(self,other):
        out={}
        for d,c in self.terms.items():
            for e,f in self.coerce(other).terms.items():
                common=gcd(d,e);rad=d*e//(common*common)
                out[rad]=out.get(rad,Q(0))+c*f*common
        return Surd(terms=out)
    __rmul__=__mul__
    def inverse(self):
        if not self:raise ZeroDivisionError
        if len(self.terms)==1:
            d,c=next(iter(self.terms.items()));return Surd(terms={d:1/(c*d)})
        if len(self.terms)==2 and 1 in self.terms:
            d=next(d for d in self.terms if d!=1);a,b=self.terms[1],self.terms[d];den=a*a-d*b*b
            return Surd(terms={1:a/den,d:-b/den})
        raise AssertionError('Test oracle only needs rational, monomial or quadratic inverses')
    def __truediv__(self,other):return self*self.coerce(other).inverse()
    def __rtruediv__(self,other):return self.coerce(other)*self.inverse()
    def __pow__(self,n):
        if n<0:return self.inverse()**(-n)
        out=Surd(1)
        for _ in range(n):out=out*self
        return out


def square_root(value):
    value=Q(value);assert value>=0
    if not value:return Surd()
    integer=value.numerator*value.denominator;outside=1;squarefree=1;p=2
    while p*p<=integer:
        count=0
        while integer%p==0:integer//=p;count+=1
        outside*=p**(count//2)
        if count%2:squarefree*=p
        p+=1
    squarefree*=integer
    return Surd(terms={squarefree:Q(outside,value.denominator)})


ZERO=(0,0)
def add(first,second):
    out=dict(first)
    for p,c in second.items():out[p]=out.get(p,Surd())+c
    return {p:c for p,c in out.items() if c}


def multiply(first,second):
    out={}
    for p,a in first.items():
        for q,b in second.items():
            powers=tuple(x+y for x,y in zip(p,q));out[powers]=out.get(powers,Surd())+a*b
    return {p:c for p,c in out.items() if c}


def independent_polynomial(raw):
    """Read only the generated answer, with a separately implemented AST."""
    text=raw.replace('−','-').replace('^','**');tree=ast.parse(text,mode='eval')
    def constant(value):return {ZERO:value} if value else {}
    def read(node):
        if isinstance(node,ast.Constant):return constant(Surd(Q(ast.get_source_segment(text,node))))
        if isinstance(node,ast.Name):return {(1,0) if node.id=='x' else (0,1):Surd(1)}
        if isinstance(node,ast.UnaryOp):
            value=read(node.operand);return value if isinstance(node.op,ast.UAdd) else {p:-c for p,c in value.items()}
        if isinstance(node,ast.Call):
            assert isinstance(node.func,ast.Name) and node.func.id=='sqrt'
            terms=read(node.args[0]).get(ZERO,Surd()).terms
            assert set(terms)<=set((1,));return constant(square_root(terms.get(1,Q(0))))
        if isinstance(node,ast.BinOp):
            left,right=read(node.left),read(node.right)
            if isinstance(node.op,ast.Add):return add(left,right)
            if isinstance(node.op,ast.Sub):return add(left,{p:-c for p,c in right.items()})
            if isinstance(node.op,ast.Mult):return multiply(left,right)
            if isinstance(node.op,ast.Div):
                assert set(right)<=set((ZERO,));return {p:c/right[ZERO] for p,c in left.items()}
            if isinstance(node.op,ast.Pow):
                exponent=right.get(ZERO,Surd()).terms.get(1,Q(0));assert exponent.denominator==1
                if not set(left)-{ZERO}:return constant(left.get(ZERO,Surd())**int(exponent))
                out=constant(Surd(1))
                for _ in range(int(exponent)):out=multiply(out,left)
                return out
        raise AssertionError(ast.dump(node))
    return read(tree.body)


def number(raw):
    terms=independent_polynomial(raw);assert set(terms)<=set((ZERO,));return terms.get(ZERO,Surd())


def proportional(first,second):
    if not first or set(first)!=set(second):return False
    pivot=next(iter(second));ratio=first[pivot]/second[pivot]
    return bool(ratio) and all(first[p]==ratio*c for p,c in second.items())


def trig(degrees):
    # Independent geometric values, represented without production parsing.
    return {30:(Surd(Q(1,2)),square_root(3)/2),45:(square_root(2)/2,square_root(2)/2),
            60:(square_root(3)/2,Surd(Q(1,2))),90:(Surd(1),Surd(0)),120:(square_root(3)/2,Surd(Q(-1,2)))}[degrees]


def story_oracle(task):
    text=task['ru'];mode=task['response']['given']['mode']
    if mode=='roads':
        theta=int(re.search(r'под углом (\d+)°',text)[1]);a=int(re.search(r'OA=(\d+) м',text)[1]);b=int(re.search(r'OB=(\d+) м',text)[1]);s,c=trig(theta)
        square=Surd(a*a+b*b)-2*a*b*c;assert set(square.terms)<=set((1,))
        relations=[{(2,0):Surd(1),ZERO:-square},{(0,1):Surd(2),ZERO:-a*b*s}]
        return relations,square_root(square.terms[1]),a*b*s/2,('positive','positive','m','m2','cosine')
    L=int(re.search(r'AB=(\d+) м',text)[1]);alpha=int(re.search(r'TAB=(\d+)°',text)[1]);beta=int(re.search(r'TBA=(\d+)°',text)[1]);sa,ca=trig(alpha);sb,cb=trig(beta)
    if mode=='river':
        self_contained=('СТРОГО между A и B' in text and 'x — расстояние AH' in text and 'y — ширина реки TH' in text);assert self_contained
        # Model directly with sin/cos, not the generator's tangent form.
        relations=[{(0,1):ca,(1,0):-sa},{(0,1):cb,(1,0):sb,ZERO:-L*sb}]
        ta,tb=sa/ca,sb/cb;x=L*tb/(ta+tb);y=ta*x
        return relations,x,y,('baseline','positive','m','m','tangent')
    sg,_=trig(180-alpha-beta)
    assert 'x — расстояние AT' in text and 'y — расстояние BT' in text
    relations=[{(1,0):sa,(0,1):-sb},{(1,0):sg,ZERO:-L*sb}]
    return relations,L*sb/sg,L*sa/sg,('positive','positive','m','m','sine')


class TriangleModelTests(unittest.TestCase):
    def test_all_300_against_story_geometry_and_independent_surd_oracle(self):
        prompts=set();max_length=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];data=json.loads(task['answer']);relations,x,y,labels=story_oracle(task)
                    self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertEqual(task,family(i,j));max_length=max(max_length,len(task['answer']))
                    self.assertTrue(M.matches(task['answer'],response));self.assertNotIn('answer',json.dumps(response));self.assertEqual(len(response['fields']),9)
                    actual=[independent_polynomial(data['model1']),independent_polynomial(data['model2'])]
                    self.assertTrue(all(proportional(p,q) for p,q in zip(actual,relations)) or all(proportional(p,q) for p,q in zip(actual,reversed(relations))))
                    self.assertEqual(number(data['x']),x);self.assertEqual(number(data['y']),y)
                    self.assertEqual(tuple(data[k] for k in ('domainX','domainY','unitX','unitY','method')),labels)
                    # Substitute both story-derived exact values into every
                    # model, independently of production grading arithmetic.
                    for model in actual:self.assertEqual(sum((c*x**p[0]*y**p[1] for p,c in model.items()),Surd()),Surd())
        self.assertEqual(len(prompts),300);self.assertLess(max_length,512)

    def test_nonzero_radical_scales_and_model_order_are_accepted(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i,j in ((0,1),(3,7),(9,9)):
                task=family(i,j);data=json.loads(task['answer'])
                for scale in ('-7','2/5','sqrt(2)','1+sqrt(3)'):
                    changed=dict(data,model1=f'({scale})*({data["model2"]})',model2=f'(-3/2)*({data["model1"]})')
                    self.assertTrue(M.matches(json.dumps(changed),task['response']),(family.__name__,scale))

    def test_solution_only_or_row_mixed_equations_do_not_replace_story(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(2,4);data=json.loads(task['answer']);r=task['response']
            fake=dict(data,model1=f'x-({data["x"]})',model2=f'y-({data["y"]})')
            self.assertFalse(M.matches(json.dumps(fake),r))
            mixed=dict(data,model1=f'({data["model1"]})+({data["model2"]})',model2=data['model2'])
            self.assertFalse(M.matches(json.dumps(mixed),r))
            for value in ('0',f'({data["model1"]})*x',f'({data["model1"]})^2'):
                changed=dict(data,model1=value);self.assertFalse(M.matches(json.dumps(changed),r))

    def test_all_physical_choices_answers_and_relations_are_required(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(3,7);r=task['response'];data=json.loads(task['answer'])
            for field in r['fields']:
                key=field['key'];wrong=dict(data)
                wrong[key]=next(o['value'] for o in field['options'] if o['value']!=data[key]) if field['kind']=='choice' else f'({data[key]})+1'
                self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,key))
                missing=dict(data);missing.pop(key)
                with self.assertRaises(AnswerError):M.matches(json.dumps(missing),r)
            if family is M.roads:
                self.assertFalse(M.matches(json.dumps(dict(data,x=f'-({data["x"]})')),r),'Squared distance model still requires positive physical root')

    def test_ast_domains_calls_and_work_limits(self):
        forbidden=['x/x','(x-x)/(x-x)','0*(1/x)','(x-x)^0','x^0','x^-1','x^(y-y+1)',
                   '(x-x+1)^-1','sqrt(x-x+4)','sqrt(x^2)','sqrt(-1)','sqrt(sqrt(2))','1/0',
                   'x**5','(x+y)^4*(x+y)','(x^4+y^4+1)^4','2^13','1e1000000',
                   'True','None','__import__("os")','sqrt(4,a=1)','sqrt(*[4])','sqrt.__call__(4)',
                   '(lambda:1)()','[x for x in [1]]','x.__class__','x[0]','(x:=1)','abs(x)',
                   '1 if x else 2','x<1','x%2','x//2','[1]','{1:2}','(1,2)','z','a',
                   '-('*23+'x'+')'*23,'x+'*81+'1','9'*161,'x+']
        for raw in forbidden:
            with self.subTest(raw=raw),self.assertRaises(AnswerError):P.polynomial(raw)
        accepted={'0.1*x+0.2*y':{(1,0):Surd(Q(1,10)),(0,1):Surd(Q(1,5))},
                  'sqrt(12)*x/(2*sqrt(3))+y':{(1,0):Surd(1),(0,1):Surd(1)},
                  '(sqrt(3)*x-y)^2':{(2,0):Surd(3),(1,1):-2*square_root(3),(0,2):Surd(1)}}
        for raw,wanted in accepted.items():
            actual=P.polynomial(raw)
            converted={p:Surd(terms={reduce(lambda a,b:a*b,primes,1):coefficient for primes,coefficient in c.terms}) for p,c in actual.items()}
            self.assertEqual(converted,wanted)

    def test_bad_json_bounds_duplicate_fields_and_complete_parse(self):
        task=M.river(2,4);r=task['response'];data=json.loads(task['answer'])
        for raw in ('null','[]','{}',' '*4097,'{"model1":"0","model1":"1"}',json.dumps(dict(data,extra='0'))):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        for value in (None,True,{},[],'x'*161,''):
            with self.assertRaises(AnswerError):M.matches(json.dumps(dict(data,model1=value)),r)
        malformed=dict(data,model1='0',method='unknown')
        with self.assertRaises(AnswerError):M.matches(json.dumps(malformed),r)
        broken=copy.deepcopy(r);broken['given']['p']=True
        with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('Первая связь',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
