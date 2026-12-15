"""Evidence-grounded explanations for VITAMIN-R Strategy Lab.

IMPORTANT: a candidate-strategy counterexample NEVER establishes the global
negation of an existential NatATL modality. Global outcome provenance is based
on the checker's explicit final decision and available negative-certificate
metadata; we do not invent proof artifacts that the backend does not export.

No model checking or LLM inference happens in this module.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from threading import RLock
from time import monotonic
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from secrets import token_urlsafe


MODALITY = re.compile(r'^\s*<\{([0-9, ]+)\},\s*(\d+)>\s*(X|F|G|U|W)\b', re.I)
ALLOWED_LANG = {'en', 'it'}
ALLOWED_MODES = {'baseline','cache','cex','combined','full'}
LLM_MODEL = os.environ.get('VITAMIN_EXPLAIN_LLM_MODEL', '').strip()
LLM_URL = os.environ.get('VITAMIN_EXPLAIN_LLM_URL', 'http://127.0.0.1:11434/api/chat').strip()


def local_url(url: str) -> bool:
    try:
        p = urlsplit(url)
        return p.scheme == 'http' and p.hostname in {'127.0.0.1', 'localhost', '::1'} and not p.username and not p.password and bool(p.port)
    except ValueError:
        return False


def llm_available() -> bool:
    return bool(LLM_MODEL) and local_url(LLM_URL)


@dataclass
class Stored:
    created: float
    graph: dict
    formula: str
    runs: list


class RunStore:
    """Ephemeral, per-process, bounded and nonpersistent verifier output.

    Clients can request explanations only for results previously produced by
    this server; they cannot POST forged statuses or synthetic certificates.
    """
    def __init__(self, max_items=32, ttl=900):
        self._max_items = max_items
        self._ttl = ttl
        self._items: dict[str, Stored] = {}
        self._lock = RLock()

    def add(self, graph: dict, formula: str, runs: list) -> str:
        token = token_urlsafe(24)
        with self._lock:
            now = monotonic()
            self._items = {k: v for k, v in self._items.items() if now - v.created < self._ttl}
            if len(self._items) >= self._max_items:
                del self._items[min(self._items, key=lambda key: self._items[key].created)]
            self._items[token] = Stored(now, graph, formula, runs)
        return token

    def get(self, token: str) -> Stored:
        if not isinstance(token, str) or len(token) > 128:
            raise ValueError('Invalid run ID')
        with self._lock:
            item = self._items.get(token)
            if item is None or monotonic() - item.created >= self._ttl:
                self._items.pop(token, None)
                raise ValueError('Run expired. Verify the model again.')
            return item


TEXT = {
'en': {
  'true': 'The verifier reports a winning bounded natural strategy from the initial state.',
  'false': 'The verifier reports that the initial state does not satisfy the bounded NatATL specification.',
  'unknown': 'The verifier has not established a definitive verdict. A timeout, error or resource limit is not a negative proof.',
  'witness': 'An explicit winning strategy and its cost are included in the verifier output.',
  'missing_witness': 'No explicit winning strategy was included in the output; a strategy cannot be reconstructed from the verdict alone.',
  'memoryless_false': 'The memoryless backend reports exhaustive bounded search under its selected guard and appropriateness semantics. It does not export a standalone proof object.',
  'recall_false': 'The recall backend records a negative search certificate for the supported finite-state regular-guard grammar.',
  'recall_no_certificate': 'The recall backend did not provide an explicit negative certificate; this explanation does not infer one.',
  'atl_false': 'The backend explicitly records ATL impossibility; this excludes bounded NatATL winning strategies under the stated semantic assumptions.',
  'false_no_provenance': 'The output does not contain enough provenance to describe a global negative justification. Inspect the original backend result.',
  'trace': 'These traces come from failed candidate strategies. They do not, individually or collectively, prove the global NatATL formula false.',
  'trace_absent': 'No candidate failure traces were exported. Their absence does not change the backend verdict.',
  'stats': 'The reported counters describe work performed by this run; they are not an independently checkable proof of strategy-space exhaustion.',
  'alias': 'Some CGS states share identical atomic-proposition labels. Propositional memoryless guards cannot distinguish them on the basis of those labels alone; this observation by itself is not a proof of the verdict.',
  'scope': 'The verdict applies to the initial state and the formula as checked, not to each recorded failing candidate in isolation.',
  'grammar': 'Recall completeness is scoped to the supported regular-guard grammar; it is not a completeness claim for arbitrary natural-strategy syntax.',
  'limits': 'The requested bound is a maximum strategy cost. It is not the cost of a found witness.',
},
'it': {
  'true': 'Il verificatore restituisce una strategia naturale vincente entro il bound dallo stato iniziale.',
  'false': 'Il verificatore restituisce che lo stato iniziale non soddisfa la specifica NatATL bounded.',
  'unknown': 'Il verificatore non ha stabilito un verdetto definitivo. Timeout, errore o limite di risorse non dimostrano falsita.',
  'witness': 'Nell\'output sono presenti una strategia vincente esplicita e il suo costo.',
  'missing_witness': 'L\'output non contiene una strategia vincente esplicita; non e possibile ricostruirla dal solo verdetto.',
  'memoryless_false': 'Il backend memoryless dichiara di aver esaurito la ricerca bounded nel frammento di guardie e nella semantica di appropriatezza selezionati. Non esporta un oggetto di prova autonomamente verificabile.',
  'recall_false': 'Il backend recall registra un certificato negativo di ricerca nel frammento supportato di guardie regolari a memoria finita.',
  'recall_no_certificate': 'Il backend recall non ha fornito un certificato negativo esplicito; questa spiegazione non ne deduce uno.',
  'atl_false': 'Il backend registra esplicitamente l\'impossibilita ATL; sotto le ipotesi semantiche dichiarate cio esclude strategie NatATL bounded vincenti.',
  'false_no_provenance': 'L\'output non contiene informazioni sufficienti per spiegare il fondamento del risultato negativo globale. Consulta l\'output originale.',
  'trace': 'Queste tracce provengono da singole strategie candidate fallite. Non dimostrano, da sole o collettivamente, la falsita della formula NatATL globale.',
  'trace_absent': 'Non sono state esportate tracce di fallimento per le candidate. La loro assenza non modifica il verdetto.',
  'stats': 'I contatori descrivono il lavoro eseguito; non costituiscono una prova autonomamente verificabile di esaurimento dello spazio delle strategie.',
  'alias': 'Alcuni stati del CGS hanno identiche etichette proposizionali. Le guardie proposizionali memoryless non possono distinguerli usando soltanto tali etichette; questa osservazione non prova da sola il verdetto.',
  'scope': 'Il verdetto riguarda lo stato iniziale e la formula verificata, non ciascuna candidata fallita presa isolatamente.',
  'grammar': 'La completezza Recall e limitata alla grammatica supportata delle guardie regolari, non a ogni possibile sintassi di strategie naturali.',
  'limits': 'Il bound richiesto e un costo massimo, non il costo effettivo di un witness trovato.',
}}


def _nat_int(value):
    return value if type(value) is int and value >= 0 else None


def build_explanation(run: dict, graph: dict, formula: str, language: str = 'en') -> dict:
    if language not in ALLOWED_LANG:
        raise ValueError('Supported languages: en, it')
    if not isinstance(run, dict) or not isinstance(run.get('result'), dict):
        raise ValueError('Verifier response missing')
    r = run['result']
    phrases = TEXT[language]
    status = r.get('Status', 'UNKNOWN')
    if status not in ('VERIFIED_TRUE','VERIFIED_FALSE') or type(r.get('Satisfiability')) is not bool or status != ('VERIFIED_TRUE' if r['Satisfiability'] else 'VERIFIED_FALSE'):
        status = 'UNRESOLVED'
    stats = r.get('Search Statistics') if isinstance(r.get('Search Statistics'), dict) else {}
    start = graph.get('initial', '?')
    semantics = r.get('Semantics') if r.get('Semantics') in ('memoryless','recall') else 'unknown'
    boundary = MODALITY.match(formula)
    bound = int(boundary.group(2)) if boundary else _nat_int(r.get('Complexity Bound'))
    scope = 'root-bounded-strategic-modality' if boundary else 'compositional-formula'
    facts: list[dict] = []

    def fact(kind: str, sentence: str, **details):
        fact_id=f'E{len(facts)+1}'
        facts.append({'id':fact_id,'type':kind,'text':sentence,**details})
        return fact_id

    fact('verdict',phrases['true' if status=='VERIFIED_TRUE' else 'false' if status=='VERIFIED_FALSE' else 'unknown'],
         source='solver.Status + solver.Satisfiability')
    fact('scope', f"{start} · {formula} · {semantics} · {run.get('mode','unknown')}", source='submitted formula and model')
    fact('interpretation',phrases['scope'],source='NatATL semantics')
    if bound is not None:
        fact('bound', f"k = {bound}. {phrases['limits']}", source='parsed specification')

    neg_kind = 'NOT_APPLICABLE'
    neg_source = None
    if status == 'VERIFIED_TRUE':
        witness = r.get('Winning Strategy per agent')
        cost = _nat_int(r.get('Witness Complexity'))
        if witness is not None and cost is not None:
            fact('global-positive',f"{phrases['witness']} Cost = {cost}.",source='Winning Strategy per agent + Witness Complexity')
            if isinstance(witness,list):
                for i,policy in enumerate(witness[:12]):
                    if isinstance(policy,dict):
                        pairs=policy.get('condition_action_pairs',[])
                        agent=policy.get('agent',i+1)
                        if isinstance(pairs,(list,tuple)) and len(pairs)<=25:
                            detail=json.dumps(pairs,ensure_ascii=False,default=str)
                            if len(detail)>250: detail=detail[:247]+'...'
                            fact('witness-policy',f'Agent {agent}: {detail}',source='Winning Strategy per agent')
        else:
            fact('witness-not-exported',phrases['missing_witness'],source='verifier response')
    elif status == 'VERIFIED_FALSE':
        rawcert = r.get('Negative Certificate')
        if isinstance(rawcert,str) and rawcert.startswith('ATL_'):
            neg_kind='ATL_IMPOSSIBILITY_REPORTED';neg_source=rawcert
            fact('global-negative',phrases['atl_false']+f' Certificate: {rawcert}.',source='Negative Certificate')
        elif semantics == 'recall' and rawcert == 'ONLY_MINIMAL_PROFILE_LOSES' and r.get('Supported Grammar Complete') is True:
            neg_kind='RECALL_MINIMAL_PROFILE_REFUTATION_REPORTED';neg_source=rawcert
            fact('global-negative',f'Minimal-profile refutation reported by the recall solver: {rawcert}.',source='Negative Certificate + Supported Grammar Complete')
        elif semantics == 'recall' and rawcert == 'EXHAUSTIVE_BOUNDED_RECALL_ENUMERATION' and r.get('Supported Grammar Complete') is True:
            neg_kind='RECALL_BOUNDED_EXHAUSTION_REPORTED';neg_source=rawcert
            fact('global-negative',phrases['recall_false']+f' Certificate: {rawcert}.',source='Negative Certificate + Supported Grammar Complete')
        elif semantics == 'memoryless' and r.get('State Set Complete') is True and r.get('Partial Statistics') is not True and scope=='root-bounded-strategic-modality':
            neg_kind='MEMORYLESS_BOUNDED_EXHAUSTION_REPORTED';neg_source='terminal solver verdict and backend search contract'
            fact('global-negative',phrases['memoryless_false'],source='solver.Status + State Set Complete + backend search contract')
        elif semantics == 'recall':
            neg_kind='GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE'
            fact('negative-provenance-limited',phrases['recall_no_certificate'],source='verifier response')
        else:
            neg_kind='GLOBAL_NEGATIVE_WITHOUT_EXPORTED_CERTIFICATE'
            fact('negative-provenance-limited',phrases['false_no_provenance'],source='verifier response')
        if semantics == 'recall':
            fact('scope-limit',phrases['grammar'],source='Supported Grammar Complete / Search Scope')
    if stats:
        summary={k:_nat_int(stats.get(k)) for k in ('Candidates Examined','Products Built','Temporal Checks','Counterexample Rejections','Prefixes Pruned')}
        compact=', '.join(f'{k}: {v}' for k,v in summary.items() if v is not None)
        fact('search-statistics',f'{compact}. {phrases["stats"]}',source='Search Statistics')

    labels = {}
    for node in graph.get('nodes',[]):
        if isinstance(node,dict):
            labels.setdefault(tuple(sorted(node.get('labels',[]))), []).append(str(node.get('id','')))
    aliases = [states for states in labels.values() if len(states)>1]
    if aliases and semantics=='memoryless':
        group = sorted(aliases,key=lambda x:-len(x))[0][:6]
        fact('shared-valuation',f"{', '.join(group)}. {phrases['alias']}",source='CGS atomic-proposition labelling')

    raw_traces = r.get('Failure Evidence')
    valid=[]
    allowed_nodes={node.get('id') for node in graph.get('nodes',[]) if isinstance(node,dict)}
    if isinstance(raw_traces,list):
        for i,tr in enumerate(raw_traces[:64]):
            if not isinstance(tr,dict) or not isinstance(tr.get('states'),list):
                continue
            states=tr['states']
            if not states or len(states)>1000 or any(not isinstance(s,str) or s not in allowed_nodes for s in states):
                continue
            idx=tr.get('loop_start')
            if idx is not None and (type(idx) is not int or not 0<=idx<len(states)):
                continue
            valid.append({'id':f'T{i+1}','states':states,'loop_start':idx,'operator':tr.get('operator'),
                          'scope':'SINGLE_FAILED_CANDIDATE','proves_global_false':False})
    if valid:
        fact('candidate-evidence',f'{len(valid)} candidate failure trace(s) exported. {phrases["trace"]}',source='Failure Evidence')
    else:
        fact('candidate-evidence-absent',phrases['trace_absent'],source='Failure Evidence')

    headline = {'en':{'VERIFIED_TRUE':'Winning strategy certified', 'VERIFIED_FALSE':'Global bounded negative reported','UNRESOLVED':'No definitive verdict'},
                'it':{'VERIFIED_TRUE':'Strategia vincente certificata','VERIFIED_FALSE':'Esito globale negativo riportato','UNRESOLVED':'Nessun verdetto definitivo'}}[language][status]
    disclaimer = ('Backend-attested result; not a separately checkable proof object. Candidate counterwitnesses are local.' if language=='en'
                  else 'Risultato attestato dal backend; non e un oggetto di prova autonomamente verificabile. I counterwitness sono locali alle candidate.')
    return {
        'schema':'vitamin.explain.v1', 'mode':run.get('mode'), 'language':language,
        'verdict':{'status':status,'initial_state':start,'formula':formula,'semantics':semantics,'scope':scope},
        'negative_provenance':{'kind':neg_kind,'backend_source':neg_source,'independently_checkable_proof_object':False},
        'headline':headline,'facts':facts,'candidate_traces':valid,
        'trust_note':disclaimer,
        'llm_enabled':llm_available(),
    }


class LocalLLMError(RuntimeError):
    pass


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def local_llm_narrate(explanation: dict) -> dict:
    """Optional Ollama paraphrase. Never used to change a formal verdict.

    Grounding checks validate references and JSON shape only, NOT semantic
    entailment; AI wording is always labelled non-authoritative in the UI.
    """
    if not llm_available():
        raise LocalLLMError('Optional LLM is disabled. Set VITAMIN_EXPLAIN_LLM_MODEL and run local Ollama.')
    max_facts=explanation['facts'][:18]
    facts={f['id'] for f in max_facts}
    permitted=[{'id':f['id'],'text':f['text']} for f in max_facts]
    lang=explanation['language']
    prompt=(
      'You write a short, careful natural-language explanation of a formal checker result. '
      'Use ONLY these numbered facts. Never claim a candidate counterexample establishes a global NatATL negative verdict. '
      'Avoid asserting any unlisted model structure, correctness theorem, or runtime claim. '
      'Respond in JSON ONLY: {"sentences":[{"text":"one natural sentence","evidence":["E1"]}]}. '
      'Produce 2 to 4 sentences. Every sentence must cite one or more fact IDs. '
      f'Language: {"Italian" if lang=="it" else "English"}.\n'
      f'Verdict: {explanation["verdict"]["status"]}.\n'
      f'Negative provenance: {explanation["negative_provenance"]["kind"]}.\n'
      f'Authorized facts: {json.dumps(permitted,ensure_ascii=False)}'
    )
    req = Request(LLM_URL,
                  json.dumps({'model':LLM_MODEL,'stream':False,'format':'json',
                              'options':{'temperature':0},
                              'messages':[{'role':'user','content':prompt}]}).encode(),
                  headers={'Content-Type':'application/json'},method='POST')
    try:
        with build_opener(_NoRedirects()).open(req,timeout=18) as response:
            if response.status != 200:
                raise LocalLLMError(f'Ollama returned HTTP {response.status}')
            outer=json.loads(response.read(100000).decode('utf-8'))
        content=outer.get('message',{}).get('content','')
        answer=json.loads(content)
    except (HTTPError,URLError,TimeoutError,OSError,ValueError,json.JSONDecodeError) as exc:
        raise LocalLLMError(f'Local LLM unavailable or invalid response: {type(exc).__name__}') from exc
    sentences=answer.get('sentences') if isinstance(answer,dict) else None
    if not isinstance(sentences,list) or not 1<=len(sentences)<=5:
        raise LocalLLMError('LLM response failed structured grounding checks')
    clean=[]
    for x in sentences:
        if not isinstance(x,dict) or not isinstance(x.get('text'),str) or not 5<=len(x['text'])<=400:
            raise LocalLLMError('LLM produced an invalid sentence')
        refs=x.get('evidence')
        if not isinstance(refs,list) or not 1<=len(refs)<=5 or any(not isinstance(y,str) or y not in facts for y in refs):
            raise LocalLLMError('LLM referenced nonexistent verifier evidence')
        clean.append({'text':x['text'].strip(),'evidence':refs})
    return {'kind':'OPTIONAL_LLM_PARAPHRASE_NOT_A_PROOF','model':LLM_MODEL,
            'sentences':clean,'warning':('AI wording is not a proof and has not been independently verified for entailment.' if lang=='en' else
                                        'Il testo dell\'LLM non e una prova e non e stato verificato semanticamente.')}
