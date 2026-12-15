"""Integration-free tests of the visualization bridge and demo assets.
Run: python -m unittest discover -s demo/natatl_lab -p 'test_*.py' -v
"""
import json
import sys
import unittest
from pathlib import Path

DEMO=Path(__file__).resolve().parents[1]
ROOT=DEMO.parent
sys.path.insert(0,str(DEMO))
from natatl_counterfactual_demo import graph_from_txt


class StrategyLabTests(unittest.TestCase):
    def test_example_models_graph_parsed(self):
        cases=json.loads((ROOT/'examples/natatl_cf/cases.json').read_text())
        self.assertGreaterEqual(len(cases),4)
        for c in cases:
            with self.subTest(case=c['id']):
                g=graph_from_txt((ROOT/'examples/natatl_cf'/c['model']).read_text())
                self.assertEqual(len(g['nodes']),c['metadata']['states'])
                self.assertEqual(g['agents'],c['metadata']['agents'])
                self.assertEqual(len([n for n in g['nodes'] if n['initial']]),1)
                self.assertGreater(len(g['edges']),0)
                names={n['id'] for n in g['nodes']}
                for e in g['edges']:
                    self.assertIn(e['source'],names)
                    self.assertIn(e['target'],names)
                    self.assertGreater(e['actionCount'],0)

    def test_invalid_transition_dimensions(self):
        with self.assertRaisesRegex(ValueError,'square'):
            graph_from_txt('Name_State\ns0 s1\nTransition\n0 0\nInitial_State\ns0\nLabelling\n0\n0\nNumber_of_agents\n2')

    def test_large_model_rejected(self):
        with self.assertRaisesRegex(ValueError,'1 MB'):
            graph_from_txt('x' * 1_000_001)

    def test_assets_reference_only_local_endpoints(self):
        html=(DEMO/'natatl_lab/index.html').read_text()
        js=(DEMO/'natatl_lab/app.js').read_text()
        css=(DEMO/'natatl_lab/style.css').read_text()
        self.assertIn('/api/check',js)
        self.assertIn('/api/graph',js)
        self.assertIn('Conceptual lasso',html)
        self.assertNotIn('https://',html+js+css)
        self.assertNotIn('http://',html+css)
        self.assertNotIn('fetch("http',js)
        self.assertNotIn("fetch('http",js)


if __name__=='__main__':
    unittest.main()
