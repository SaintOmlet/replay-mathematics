"""Independent whole-figure checks from authored instructions and public vertices."""
import json
import re
import unittest
from fractions import Fraction as Q
from backend import figure_stage4 as bank
from backend.function_answers import matches

PAIR=r'\(([-\d/]+);([-\d/]+)\)'

class Figures(unittest.TestCase):
    def test_every_vertex_and_composition_from_given_data(self):
        prompts=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);prompt=task['ru'];key=json.loads(task['answer'])
                    self.assertNotIn(prompt,prompts);prompts.add(prompt)
                    self.assertTrue(matches(task['answer'],task['response'],task['answer']))
                    if family==bank.transformation_properties:
                        if 'гомотетия' in prompt:
                            t=Q(re.search(r'коэффициентом ([-\d/]+)',prompt)[1]);ratio=t*t
                        else:ratio=Q(1)
                        self.assertEqual(Q(key['areaRatio']),ratio)
                        self.assertEqual(Q(key['lengthRatioSquared']),ratio)
                        self.assertEqual(key['movement'],'yes' if ratio==1 else 'no')
                        self.assertEqual(key['orientation'],'no' if 'отражение' in prompt else 'yes')
                        continue
                    source=[tuple(map(Q,re.search(name+PAIR,prompt).groups())) for name in 'ABCD']
                    source_json=[tuple(Q(str(x)) for x in s['from']) for s in task['response']['given']['segments']]
                    self.assertEqual(source,source_json)
                    tail=prompt.split('D(',1)[1].split('). ',1)[1]
                    pairs=[tuple(map(Q,parts)) for parts in re.findall(PAIR,tail)]
                    if family==bank.translation:
                        dx,dy=pairs[0]; transform=lambda x,y:(x+dx,y+dy)
                    elif family==bank.reflection_vertical:
                        c=Q(re.search(r'x=([-\d/]+)',tail)[1]);transform=lambda x,y:(2*c-x,y)
                    elif family==bank.reflection_diagonal:
                        c=Q(re.search(r'x\+\(([-\d/]+)\)',tail)[1]);transform=lambda x,y:(y-c,x+c)
                    elif family==bank.rotation:
                        h,k=pairs[0];angle=int(re.search(r'на (\d+)°',tail)[1])
                        matrix={90:(0,-1,1,0),180:(-1,0,0,-1),270:(0,1,-1,0)}[angle]
                        a,b,c,d=matrix
                        transform=lambda x,y:(h+a*(x-h)+b*(y-k),k+c*(x-h)+d*(y-k))
                    elif family==bank.glide_composition:
                        c=Q(re.search(r'x=([-\d/]+)',tail)[1]);dx,dy=pairs[0]
                        transform=lambda x,y:(2*c-x+dx,y+dy)
                    elif family==bank.rotate_then_translate:
                        dx,dy=pairs[0];transform=lambda x,y:(-y+dx,x+dy)
                    else:
                        h,k=pairs[0];t=Q(re.search(r't=([-\d/]+)',tail)[1]);transform=lambda x,y:(h+t*(x-h),k+t*(y-k))
                    for name,(x,y) in zip('ABCD',source):
                        self.assertEqual((Q(key['x'+name]),Q(key['y'+name])),transform(x,y),(family.__name__,i,j,name))
                    wrong={**key,'xD':str(Q(key['xD'])+1)}
                    self.assertFalse(matches(json.dumps(wrong),task['response'],task['answer']),'An unverified fourth vertex cannot pass')
        self.assertEqual(len(prompts),800)

if __name__=='__main__':unittest.main()
