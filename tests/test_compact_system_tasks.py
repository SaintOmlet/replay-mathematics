"""Every system family retains both equations and all-solution semantics."""
import ast
import copy
import re
import unittest
from backend import nonlinear_systems_stage4 as C
from backend.compact_system_tasks import present,SUFFIX
from backend.math_display import expression


def evaluate(source,x,y):
    table=str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻','0123456789+-')
    source=re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+',lambda m:'**('+m[0].translate(table)+')',source.replace('−','-').replace('·','*'))
    source=re.sub(r'(\d)([xy(])',r'\1*\2',source);source=source.replace(')(',')*(')
    def walk(n):
        if isinstance(n,ast.Constant):return n.value
        if isinstance(n,ast.Name):return {'x':x,'y':y}[n.id]
        if isinstance(n,ast.UnaryOp):return -walk(n.operand) if isinstance(n.op,ast.USub) else walk(n.operand)
        a,b=walk(n.left),walk(n.right)
        if isinstance(n.op,ast.Add):return a+b
        if isinstance(n.op,ast.Sub):return a-b
        if isinstance(n.op,ast.Mult):return a*b
        if isinstance(n.op,ast.Div):return a/b
        if isinstance(n.op,ast.Pow):return a**b
        raise AssertionError(ast.dump(n))
    return walk(ast.parse(source.replace('^','**'),mode='eval').body)


class CompactSystems(unittest.TestCase):
    def test_user_example(self):
        raw=C.two_quadratics(2,6);q={'family':'two_quadratics','prompt':raw['ru'],'response':raw['response']}
        shown=present(q)
        self.assertEqual(shown['prompt'],'Найди все действительные решения системы.')
        self.assertEqual(shown['system'],['(x+3)²+(y−2)²=3','(x+3)(y−2)=2'])
        self.assertNotIn('Формат',shown['prompt']);self.assertEqual(shown['fullPrompt'],q['prompt'])

    def test_all_500_variants_preserve_every_equation(self):
        for family in C.FAMILIES[C.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    raw=family(i,j);q={'family':family.__name__,'prompt':raw['ru'],'response':raw['response'],'answer':object()};before=copy.copy(q)
                    shown=present(q);self.assertIsNotNone(shown);self.assertEqual(q,before)
                    original=q['prompt'][:-len(SUFFIX)].split('систему ',1)[1].split('. Не забудь',1)[0].rstrip('.')
                    for old,new in zip(original.split('; '),shown['system']):
                        for left,right in zip(old.split('='),new.split('=')):
                            for x,y in ((.17,.43),(-.71,1.31),(2.19,-3.27)):
                                self.assertAlmostEqual(evaluate(left,x,y),evaluate(right,x,y),delta=1e-9)
                    if family is C.rational_domain:self.assertTrue(shown['givens'])

    def test_unknown_extra_conditions_and_other_families_stay_untouched(self):
        raw=C.two_quadratics(2,6);q={'family':'two_quadratics','prompt':raw['ru'],'response':raw['response']}
        for changed in ({**q,'family':'future_story'},{**q,'prompt':q['prompt']+' При x>0.'},{**q,'prompt':q['prompt'].replace('. Найди','; x>0. Найди')},{**q,'response':{'kind':'pair'}}):self.assertIsNone(present(changed))

    def test_notation_keeps_power_precedence_and_domain(self):
        for source in ('x-(-3)','x-(-3)^2','x+(-3)^2','x-(-3)^(-2)','x-(-3)**2','x**2','(x-(-3))^2','(x-(2))*(y-(-4))','(x-(-2))/(x-(1))'):
            pretty=expression(source)
            for x,y in ((.25,.7),(-.75,1.25)):
                self.assertAlmostEqual(evaluate(source,x,y),evaluate(pretty,x,y))


if __name__=='__main__':unittest.main()
