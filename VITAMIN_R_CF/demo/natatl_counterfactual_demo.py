#!/usr/bin/env python3
"""VITAMIN-R Strategy Lab: offline interactive frontend for the real NatATL backend.

Uses the existing isolated-process runner. Only serves 127.0.0.1; no external assets.
Run from repo root: python demo/natatl_counterfactual_demo.py
"""
from __future__ import annotations
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from natatl_counterfactual_demo_legacy import execute, EXAMPLES
from natatl_lab.explain_engine import (RunStore, build_explanation, local_llm_narrate,
                                       llm_available, LocalLLMError, LLM_MODEL)

RUNS = RunStore(max_items=32, ttl=900)

ASSETS = Path(__file__).with_name('natatl_lab')
MIMES = {'/':'text/html; charset=utf-8','/style.css':'text/css; charset=utf-8',
         '/app.js':'text/javascript; charset=utf-8'}
FILES = {'/':'index.html','/style.css':'style.css','/app.js':'app.js'}
HEADERS = {'Transition','Name_State','Initial_State','Atomic_propositions',
           'Labelling','Number_of_agents','Agent_labels'}


def graph_from_txt(model: str) -> dict:
    """Visualization-only parser. Solver validation/semantics are authoritative."""
    if not isinstance(model, str) or len(model.encode('utf-8')) > 1_000_000:
        raise ValueError('Model must be TXT <= 1 MB')
    sec = None
    sections: dict[str, list[str]] = {}
    for line in model.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#') or stripped.startswith('//'):
            continue
        if stripped in HEADERS:
            sec = stripped
            sections.setdefault(sec, [])
        elif sec:
            sections[sec].append(stripped)
    states = ' '.join(sections.get('Name_State', [])).split()
    if not states or len(states)>150:
        raise ValueError('CGS graph visualization supports 1..150 named states')
    prop = ' '.join(sections.get('Atomic_propositions',[])).split()
    matrix = [x.split() for x in sections.get('Labelling', [])]
    transitions = [x.split() for x in sections.get('Transition', [])]
    if len(transitions)!=len(states) or any(len(row)!=len(states) for row in transitions):
        raise ValueError('Transition must be a square matrix matching Name_State')
    if len(matrix)!=len(states):
        raise ValueError('Labelling must have one row for each state')
    if any(len(row)!=len(prop) for row in matrix):
        raise ValueError('Labelling row width must match Atomic_propositions')
    nodes = []
    for i,name in enumerate(states):
        labels=[p for p, truth in zip(prop,matrix[i]) if truth=='1']
        nodes.append({'id':name,'labels':labels,'initial':name == (sections.get('Initial_State') or [''])[0]})
    edges=[]
    for i,row in enumerate(transitions):
        for j,cell in enumerate(row):
            if cell != '0':
                actions = [x for x in cell.split(',') if x]
                edges.append({'source':states[i],'target':states[j],
                              'actionCount':len(actions),'actions':actions[:12]})
    raw_agents=' '.join(sections.get('Number_of_agents', ['0'])).strip()
    agents=int(raw_agents) if raw_agents.isdecimal() else 0
    return {'nodes':nodes,'edges':edges,'agents':agents,'properties':prop,
            'initial':(sections.get('Initial_State') or [''])[0],
            'note':'Graph illustrates the CGS; only the VITAMIN-R solver certifies the verdict.'}


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body, mime: str='application/json; charset=utf-8') -> None:
        raw=body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        route=urlsplit(self.path).path
        if route in FILES:
            self.send(200,(ASSETS/FILES[route]).read_bytes(),MIMES[route]); return
        if route == '/api/examples':
            cases=json.loads((EXAMPLES/'cases.json').read_text(encoding='utf-8'))
            response=[dict(name=c['id'],formula=c['formula'],
                           text=(EXAMPLES/c['model']).read_text(encoding='utf-8'),
                           metadata=c.get('metadata',{})) for c in cases]
            self.send(200,response);return
        if route == '/api/explain/status':
            self.send(200,{'configured':llm_available(),'provider':'local Ollama only',
                           'model':LLM_MODEL if llm_available() else None,
                           'message':'Deterministic explanations work offline; Ollama is optional.'});return
        if route == '/api/health':
            self.send(200,{'status':'ready','backend':'VITAMIN-R NatATL (local subprocess)',
                           'isolation':'per run','live':True});return
        self.send(404,{'error':'Not found'})

    def do_POST(self):
        route=urlsplit(self.path).path
        if route not in ('/api/check','/api/graph','/api/explain'):
            self.send(404,{'error':'Not found'});return
        try:
            if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
                raise ValueError('Content-Type must be application/json')
            origin=self.headers.get('Origin')
            if origin and urlsplit(origin).netloc != self.headers.get('Host'):
                raise ValueError('Cross-origin requests not accepted')
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=1_100_000:
                raise ValueError('Request body too large or empty')
            payload=json.loads(self.rfile.read(size))
            if not isinstance(payload,dict):
                raise ValueError('Expected object')
            if route == '/api/graph':
                answer=graph_from_txt(payload.get('model',''))
            elif route == '/api/check':
                answer=execute(payload)
                try:
                    graph=graph_from_txt(payload.get('model',''))
                except ValueError:
                    graph={'nodes':[], 'edges':[], 'initial':'?', 'agents':0}
                answer['explain_id']=RUNS.add(graph,str(payload.get('formula','')),answer.get('runs',[]))
            else:
                item=RUNS.get(payload.get('run_id'))
                mode=payload.get('mode')
                language=payload.get('language','en')
                if not isinstance(mode,str) or mode not in ('baseline','cache','cex','combined','full'):
                    raise ValueError('Choose a valid executed mode')
                selected=next((r for r in item.runs if r.get('mode')==mode),None)
                if selected is None:
                    raise ValueError('Mode was not executed for this run')
                answer=build_explanation(selected,item.graph,item.formula,language)
                if payload.get('llm') is True:
                    answer['llm']=local_llm_narrate(answer)
            self.send(200,answer)
        except LocalLLMError as exc:
            self.send(503,{'error':str(exc)})
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            self.send(400,{'error':str(exc)})
        except Exception as exc:
            self.send(500,{'error':f'{type(exc).__name__}: {exc}'})


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args(argv)
    if not 1024<=args.port<=65535:
        parser.error('Port must be 1024..65535')
    address=f'http://127.0.0.1:{args.port}'
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'VITAMIN-R Strategy Lab: {address}',flush=True)
        print('This server is local-only. Ctrl+C to stop.',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass


if __name__=='__main__':
    main()
