"""Decimal oracle, independent rounding, and public arithmetic-tool endpoint."""
import ast
import http.client
import json
import tempfile
import threading
import unittest
from decimal import Decimal,localcontext,ROUND_HALF_UP
from backend import calculator_stage4 as bank,exact_radicals as exact
from backend.scientific_calculator import calculate,rounded,matches
from backend.grading import AnswerError
from backend.server import AppServer
from backend.storage import StudyStore


def decimal_value(raw):
    def visit(node):
        if isinstance(node,ast.Constant):return Decimal(node.value)
        if isinstance(node,ast.UnaryOp):return (-1 if isinstance(node.op,ast.USub) else 1)*visit(node.operand)
        if isinstance(node,ast.Call):return visit(node.args[0]).sqrt()
        a,b=visit(node.left),visit(node.right)
        if isinstance(node.op,ast.Add):return a+b
        if isinstance(node.op,ast.Sub):return a-b
        if isinstance(node.op,ast.Mult):return a*b
        if isinstance(node.op,ast.Div):return a/b
        if isinstance(node.op,ast.Pow):return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


def oracle(value,digits):
    if not value:return Decimal(0),0
    quantum=Decimal(1).scaleb(value.copy_abs().adjusted()-digits+1)
    value=value.quantize(quantum,rounding=ROUND_HALF_UP)
    exponent=value.copy_abs().adjusted()
    return value.scaleb(-exponent),exponent


class CalculatorTests(unittest.TestCase):
    def test_all_200_calculations_and_display_against_decimal(self):
        with localcontext() as context:
            context.prec=70
            for family in bank.FAMILIES[bank.TOPIC_ID]:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);a=json.loads(task['answer']);r=task['response'];value=decimal_value(r['source'])
                        with self.subTest(family=family.__name__,i=i,j=j):
                            self.assertTrue(matches(task['answer'],r));self.assertLessEqual(len(task['answer']),512)
                            for digits,mkey,ekey in ((10,'mantissa','exponent'),(r['digits'],'rounded','roundedExponent')):
                                m,e=oracle(value,digits);self.assertEqual(Decimal(a[mkey]),m);self.assertEqual(int(a[ekey]),e)
                            tool=calculate(r['source']);self.assertEqual(tool['mantissa'],a['mantissa']);self.assertEqual(tool['exponent'],int(a['exponent']))
                            for key in a:
                                changed=dict(a);changed[key]='error' if key=='meaning' else '('+a[key]+')+1' if key=='expression' else str(Decimal(a[key])+1)
                                self.assertFalse(matches(json.dumps(changed),r),key)

    def test_halfway_rollover_zero_negative_and_hidden_code(self):
        for source,digits,wanted in (('1.245',3,('1.25',0)),('-1.245',3,('-1.25',0)),('9.999',3,('1',1)),('0',4,('0',0)),('0.000000099999',4,('1',-7))):
            m,e=rounded(exact.parse(source),digits);self.assertEqual(m,Decimal(wanted[0]));self.assertEqual(e,wanted[1])
        self.assertEqual(calculate('1/3')['display'],'3.333333333E-1')
        for raw in ('1/0','sqrt(-1)','sqrt(sqrt(2))','__import__(1)','x+1','9'*161,None):
            with self.assertRaises(AnswerError):calculate(raw)

    def test_tool_http_success_errors_and_no_session_side_effect(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory);server=AppServer(('127.0.0.1',0),store);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            def call(data):
                connection=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    connection.request('POST','/api/tools/calculate',json.dumps(data),{'Content-Type':'application/json'})
                    response=connection.getresponse();return response.status,json.loads(response.read())
                finally:connection.close()
            try:
                before=store.progress()
                code,result=call({'expression':'sqrt(2)*10^3'});self.assertEqual(code,200);self.assertEqual(result['display'],'1.414213562E3')
                for data in ({'expression':'1/0'},{'expression':None},{'expression':'1','extra':'2'},{}):
                    code,result=call(data);self.assertEqual(code,400);self.assertIn('error',result)
                self.assertEqual(before,store.progress())
            finally:server.shutdown();worker.join(timeout=5);server.server_close()


if __name__=='__main__':unittest.main()
