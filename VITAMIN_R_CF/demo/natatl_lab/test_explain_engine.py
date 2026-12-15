"""Evidence-level tests; no VITAMIN package import or LLM needed."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from explain_engine import build_explanation, RunStore, local_url, LocalLLMError, local_llm_narrate

GRAPH={'nodes':[{'id':'s0','labels':[]},{'id':'s1','labels':[]},
                {'id':'s2','labels':[]},{'id':'s3','labels':['goal']}],
       'initial':'s0','edges':[],'agents':3}
FORMULA='<{1,2},3>F goal'


def run(status='VERIFIED_FALSE', sat=False, semantics='memoryless', stats=True, **more):
    data={'Status':status,'Satisfiability':sat,'Semantics':semantics,
          'State Set Complete':True,
          'Failure Evidence':[{'states':['s0','s1','s2'],'loop_start':2,'operator':'F'}]}
    if stats:
        data['Search Statistics']={'Candidates Examined':36, 'Products Built':12,
                                   'Temporal Checks':12, 'Counterexample Rejections':0,
                                   'Prefixes Pruned':0}
    data.update(more)
    return {'mode':'full', 'result':data}


class ExplainEngineTests(unittest.TestCase):
    def test_memoryless_global_false_is_distinct_from_candidate_trace(self):
        x=build_explanation(run(),GRAPH,FORMULA)
        self.assertEqual(x['verdict']['status'],'VERIFIED_FALSE')
        self.assertEqual(x['negative_provenance']['kind'],'MEMORYLESS_BOUNDED_EXHAUSTION_REPORTED')
        self.assertFalse(x['negative_provenance']['independently_checkable_proof_object'])
        self.assertEqual(x['candidate_traces'][0]['scope'],'SINGLE_FAILED_CANDIDATE')
        self.assertIs(x['candidate_traces'][0]['proves_global_false'],False)
        self.assertIn('do not, individually',str(x['facts']))

    def test_recall_global_false_scoped_to_supported_grammar(self):
        x=build_explanation(run(semantics='recall',**{'Negative Certificate':'EXHAUSTIVE_BOUNDED_RECALL_ENUMERATION',
            'Supported Grammar Complete':True}),GRAPH,FORMULA)
        self.assertEqual(x['negative_provenance']['kind'],'RECALL_BOUNDED_EXHAUSTION_REPORTED')
        self.assertTrue(any('supported' in f['text'].lower() for f in x['facts']))

    def test_recall_no_certificate_does_not_invent_one(self):
        x=build_explanation(run(semantics='recall'),GRAPH,FORMULA)
        self.assertEqual(x['negative_provenance']['kind'],'GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE')

    def test_recall_incomplete_grammar_does_not_claim_exhaustion(self):
        x=build_explanation(run(semantics='recall',**{'Negative Certificate':'EXHAUSTIVE_BOUNDED_RECALL_ENUMERATION',
            'Supported Grammar Complete':False}),GRAPH,FORMULA)
        self.assertNotEqual(x['negative_provenance']['kind'],'RECALL_BOUNDED_EXHAUSTION_REPORTED')

    def test_incomplete_memoryless_decision_does_not_claim_full_set_exhaustion(self):
        x=build_explanation(run(**{'State Set Complete':False,'Partial Statistics':True}),GRAPH,FORMULA)
        self.assertEqual(x['negative_provenance']['kind'],'GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE')

    def test_unknown_timeout_is_never_a_negative_proof(self):
        x=build_explanation(run(status='UNKNOWN_TIMEOUT',sat=None),GRAPH,FORMULA,'it')
        self.assertEqual(x['verdict']['status'],'UNRESOLVED')
        self.assertEqual(x['negative_provenance']['kind'],'NOT_APPLICABLE')
        self.assertTrue(any('Timeout' in f['text'] for f in x['facts']))

    def test_status_sat_mismatch_is_unresolved(self):
        x=build_explanation(run(status='VERIFIED_FALSE',sat=True),GRAPH,FORMULA)
        self.assertEqual(x['verdict']['status'],'UNRESOLVED')

    def test_true_has_witness_with_cost(self):
        x=build_explanation(run(status='VERIFIED_TRUE',sat=True,
            **{'Winning Strategy per agent':[{'agent':1}], 'Witness Complexity':3}),GRAPH,FORMULA)
        self.assertTrue(any(f['type']=='global-positive' for f in x['facts']))
        self.assertEqual(x['negative_provenance']['kind'],'NOT_APPLICABLE')

    def test_bad_trace_is_not_emitted(self):
        x=build_explanation(run(**{'Failure Evidence':[{'states':['s0','missing'],'loop_start':1}]}),GRAPH,FORMULA)
        self.assertEqual(x['candidate_traces'],[])

    def test_compositional_formula_does_not_claim_root_modality_exhaustion(self):
        x=build_explanation(run(),GRAPH,'p && q')
        self.assertEqual(x['negative_provenance']['kind'],'GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE')

    def test_store_rejects_forged_id_and_keeps_runs_ephemeral(self):
        store=RunStore(max_items=1)
        key=store.add(GRAPH,FORMULA,[run()]);self.assertEqual(store.get(key).formula,FORMULA)
        with self.assertRaises(ValueError):store.get('user-posted-false')
        key2=store.add(GRAPH,FORMULA,[run()]);self.assertNotEqual(key,key2)
        with self.assertRaises(ValueError):store.get(key)

    def test_llm_unconfigured_and_local_only(self):
        self.assertTrue(local_url('http://127.0.0.1:11434/api/chat'))
        self.assertFalse(local_url('https://remote.example/api/chat'))
        self.assertFalse(local_url('http://192.0.2.3:11434/api/chat'))
        with patch('explain_engine.LLM_MODEL', ''):
            with self.assertRaises(LocalLLMError):
                local_llm_narrate(build_explanation(run(),GRAPH,FORMULA))


if __name__=='__main__':unittest.main()
