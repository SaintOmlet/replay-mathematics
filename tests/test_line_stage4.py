"""Independent coefficient oracles for every authored line and system."""
import json
import re
import unittest
from fractions import Fraction as Q
from backend import line_stage4 as bank
from backend.function_answers import matches

LINE=re.compile(r'y=\(([-\d/]+)\)\*x\+\(([-\d/]+)\)')
GENERAL=re.compile(r'\(([-\d/]+)\)\*x\+\(([-\d/]+)\)\*y=([-\d/]+)')
POINT=re.compile(r'P\(([-\d/]+);([-\d/]+)\)')

class LineStage4(unittest.TestCase):
    def test_all_keys_independently_from_public_conditions(self):
        prompts=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j)
                    key=json.loads(task['answer'])
                    prompt=task['ru']
                    self.assertNotIn(prompt,prompts)
                    prompts.add(prompt)
                    self.assertTrue(matches(task['answer'],task['response'],task['answer']))
                    if family==bank.graph_signs:
                        segment=task['response']['given']['segments'][0]
                        ax,ay=map(lambda x:Q(str(x)),segment['from'])
                        bx,by=map(lambda x:Q(str(x)),segment['to'])
                        m=(by-ay)/(bx-ax);b=ay-m*ax
                        signs=lambda x:'positive' if x>0 else 'negative' if x<0 else 'zero'
                        self.assertEqual(key,{'slopeSign':signs(m),'interceptSign':signs(b)})
                    elif family in (bank.crossing_line,bank.parallel_line):
                        m1,b1=map(Q,LINE.search(prompt).groups())
                        px,py=map(Q,POINT.search(prompt).groups())
                        m,b=Q(key['m']),Q(key['b'])
                        self.assertEqual(m*px+b,py)
                        if family==bank.crossing_line:
                            self.assertNotEqual(m,m1)
                            self.assertEqual(m,Q(re.search(r'наклон k=([-\d/]+)',prompt)[1]))
                            self.assertEqual(m1*px+b1,py)
                        else:
                            self.assertEqual(m,m1);self.assertNotEqual(b,b1)
                        self.assertTrue(matches(json.dumps({'formula':key['formula']}),{'fields':[{'key':'formula','kind':'expression','label':'f'}]},json.dumps({'formula':f'({m})*x+({b})'})))
                    elif family==bank.system_with_verticals:
                        equations=[tuple(map(Q,parts)) for parts in GENERAL.findall(prompt)]
                        self.assertEqual(len(equations),2)
                        normalized=[]
                        for a,b,c in equations:
                            divisor=b if b else a
                            normalized.append((a/divisor,b/divisor,c/divisor))
                        (a1,b1,c1),(a2,b2,c2)=normalized
                        self.assertEqual(tuple(Q(key[k]) for k in ('a1','b1','c1','a2','b2','c2')),(a1,b1,c1,a2,b2,c2))
                        determinant=a1*b2-a2*b1
                        status='one' if determinant else 'many' if a1*c2==a2*c1 and b1*c2==b2*c1 else 'none'
                        self.assertEqual(key['position'],status)
                        self.assertEqual(task['response']['linePreview']['lines'],[{'a':'a1','b':'b1','c':'c1'},{'a':'a2','b':'b2','c':'c2'}])
                        self.assertEqual(len(task['response']['fields']),9)
                        if determinant:
                            x,y=Q(key['x0']),Q(key['y0'])
                            for a,b,c in equations:self.assertEqual(a*x+b*y,c)
                        else:self.assertEqual((key['x0'],key['y0']),('∅','∅'))
                    else:
                        if family==bank.system_general_form:
                            equations=[tuple(map(Q,parts)) for parts in GENERAL.findall(prompt)]
                            lines=[(-a/b,c/b) for a,b,c in equations]
                        else:lines=[tuple(map(Q,parts)) for parts in LINE.findall(prompt)]
                        self.assertEqual(len(lines),2)
                        (m1,b1),(m2,b2)=lines
                        dm,db=m1-m2,b1-b2
                        status='one' if dm else 'none' if db else 'many'
                        self.assertEqual(key['position'],status)
                        if family==bank.coefficient_reason:
                            self.assertEqual(Q(key['deltaM']),dm);self.assertEqual(Q(key['deltaB']),db)
                        else:
                            self.assertEqual(tuple(Q(key[k]) for k in ('m1','b1','m2','b2')),(m1,b1,m2,b2))
                            self.assertEqual(len(task['response']['linePreview']['lines']),2)
                            if dm:
                                x,y=Q(key['x0']),Q(key['y0'])
                                self.assertEqual(y,m1*x+b1);self.assertEqual(y,m2*x+b2)
                            else:self.assertEqual((key['x0'],key['y0']),('∅','∅'))
                    self.assertGreaterEqual(len(task['solution']),3)
        self.assertEqual(len(prompts),700)

    def test_wrong_second_line_or_point_is_rejected(self):
        for family in (bank.system_slope_form,bank.system_general_form):
            task=family(0,0)
            target=json.loads(task['answer'])
            for key in ('m1','b1','m2','b2','x0','y0'):
                wrong={**target,key:str(Q(target[key])+1)}
                self.assertFalse(matches(json.dumps(wrong),task['response'],task['answer']),key)

    def test_verticals_cover_all_positions_and_reject_unnormalized_or_wrong_construction(self):
        positions=set()
        for i in range(10):
            for j in range(10):
                task=bank.system_with_verticals(i,j);target=json.loads(task['answer']);positions.add(target['position'])
                for key in ('a1','b1','c1','a2','b2','c2'):
                    wrong={**target,key:str(Q(target[key])+1)}
                    self.assertFalse(matches(json.dumps(wrong),task['response'],task['answer']),key)
                scaled={**target,**{key:str(2*Q(target[key])) for key in ('a1','b1','c1')}}
                self.assertFalse(matches(json.dumps(scaled),task['response'],task['answer']),'The condition explicitly requires normalized coefficients')
                if target['position']=='one':
                    for key in ('x0','y0'):
                        wrong={**target,key:str(Q(target[key])+1)}
                        self.assertFalse(matches(json.dumps(wrong),task['response'],task['answer']))
        self.assertEqual(positions,{'one','none','many'})

if __name__=='__main__':unittest.main()
