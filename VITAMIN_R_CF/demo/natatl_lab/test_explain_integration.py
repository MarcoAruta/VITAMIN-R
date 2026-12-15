"""HTTP integration of Explain Verdict, using a labelled MOCK worker output.
The test does NOT claim to have re-executed the NatATL solver.
"""
import json
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DEMO = Path(__file__).resolve().parents[1]
ROOT = DEMO.parent
sys.path.insert(0, str(DEMO))
import natatl_counterfactual_demo as lab


class TestHttpExplain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(('127.0.0.1', 0),lab.Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,daemon=True)
        cls.thread.start()
        cls.base = 'http://127.0.0.1:'+str(cls.httpd.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown(); cls.httpd.server_close();cls.thread.join(timeout=2)

    def post(self, endpoint, body):
        req=Request(self.base+endpoint,json.dumps(body).encode(),{'Content-Type':'application/json'},method='POST')
        with urlopen(req,timeout=5) as resp:
            return json.loads(resp.read())

    def test_global_false_is_not_inferred_from_candidate_trace(self):
        case=json.loads((ROOT/'examples/natatl_cf/cases.json').read_text())[0]
        model=(ROOT/'examples/natatl_cf'/case['model']).read_text()
        fake={'runs':[{'mode':'full','result':{
            'Status':'VERIFIED_FALSE','Satisfiability':False,'Semantics':'memoryless',
            'State Set Complete':True,'Search Statistics':{'Candidates Examined':36},
            'Failure Evidence':[{'states':['s0'],'loop_start':0,'operator':'F'}]}}]}
        with patch.object(lab,'execute',return_value=fake):
            data=self.post('/api/check',{'model':model,'formula':'<{1,2},3>F goal'})
        x=self.post('/api/explain',{'run_id':data['explain_id'],'mode':'full','language':'en'})
        self.assertEqual(x['verdict']['status'],'VERIFIED_FALSE')
        self.assertEqual(x['negative_provenance']['kind'],'MEMORYLESS_BOUNDED_EXHAUSTION_REPORTED')
        self.assertTrue(all(not t['proves_global_false'] for t in x['candidate_traces']))
        with self.assertRaises(HTTPError) as result:
            self.post('/api/explain',{'run_id':'forged','mode':'full'})
        self.assertEqual(result.exception.code,400)
        with self.assertRaises(HTTPError) as result:
            self.post('/api/explain',{'run_id':data['explain_id'],'mode':'baseline'})
        self.assertEqual(result.exception.code,400)


if __name__=='__main__':unittest.main()
