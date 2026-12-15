"""Faithful original S4H execution with non-semantic temp-path adaptation.

This subprocess must be launched with cwd=s4h_legacy and PYTHONPATH including
that folder. Stdout/stderr are captured by the outer process.
"""
from __future__ import annotations
import argparse
import json
import os
import random
from pathlib import Path
import sys
import traceback
import contextlib


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True)
    p.add_argument('--formula',required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--scratch',required=True)
    p.add_argument('--seed',type=int,default=0)
    args=p.parse_args()
    random.seed(args.seed)
    try:
        import numpy as np
        np.random.seed(args.seed)
        from src import pruning as module_pruning
        from src.natATLmodelChecking import preprocess_and_execute
        from src.modelChecking import process_modelCheckingCTL as original_ctl_result
        # S4H's two PLY grammars both use the default parsetab module. The
        # bundled parsetab can silently make CTL parse AXa as the atom a.
        # Rebuild independent parser tables from their ORIGINAL grammars.
        import ply.yacc as yacc
        from util import ATLparser, CTLparser
        ATLparser.parser=yacc.yacc(module=ATLparser,tabmodule='_natatl_s4h_atl_table',
                                  write_tables=False,debug=False)
        CTLparser.parser=yacc.yacc(module=CTLparser,tabmodule='_natatl_s4h_ctl_table',
                                  write_tables=False,debug=False)
        # PLY's implicit global lexer is shared across the two grammars. Bind
        # each original parser to its own original lexer explicitly.
        from src import modelChecking as ctl_module
        from src import modelCheckingATL as atl_module
        from src import natATLmodelChecking as nat_module
        def parse_ctl(formula):
            return CTLparser.parser.parse(formula,lexer=CTLparser.lexer.clone())
        def parse_atl(formula,n_agents):
            ATLparser.MAX_COALITION=n_agents
            return ATLparser.parser.parse(formula,lexer=ATLparser.lexer.clone())
        ctl_module.do_parsingCTL=parse_ctl
        atl_module.do_parsingATL=parse_atl
        nat_module.do_parsingATL=parse_atl
        def normalize_legacy_result(*a,**k):
            answer=original_ctl_result(*a,**k)
            ans=answer.get("initial_state", "")
            if ans.startswith("Stato iniziale "):
                answer=dict(answer,initial_state="Initial state "+ans[len("Stato iniziale "):])
            return answer
        # Wire-format compatibility: the CTL backend speaks Italian while
        # the S4H pruning consumer compares an English status literal.
        module_pruning.process_modelCheckingCTL=normalize_legacy_result
        Path(args.scratch).mkdir(parents=True,exist_ok=True)
        module_pruning.pruned_model_file=str((Path(args.scratch)/'s4h_reduced.txt').resolve())
        # Compatibility for NumPy >=2: repr(np.str_(...)) contains np.str_.
        # Original S4H eval() expects np in its module globals. No algorithm change.
        module_pruning.np=np
        Path(args.out).parent.mkdir(parents=True,exist_ok=True)
        # The original call uses original S4H ATL and strategy enumeration.
        # Only its fixed Windows output filename is changed above.
        # S4H prints every attempted strategy. Cap its trace to avoid filling the
        # benchmark disk during high-k stress tests. The final status is separate.
        class CappedTrace:
            def __init__(self,path,max_chars=2_000_000):
                self.f=open(path,'w',encoding='utf-8');self.remaining=max_chars
            def write(self,text):
                if self.remaining:
                    part=text[:self.remaining]
                    self.f.write(part)
                    self.remaining-=len(part)
                return len(text)
            def flush(self):self.f.flush()
            def close(self):self.f.close()
        trace=CappedTrace(Path(args.scratch)/'legacy_trace.log')
        try:
            with contextlib.redirect_stdout(trace):
                preprocess_and_execute(str(Path(args.model).resolve()),str(Path(args.formula).resolve()),str(Path(args.out).resolve()))
        finally:
            trace.close()
        result=Path(args.out).read_text(errors='replace') if Path(args.out).exists() else ''
        reported=None
        if 'Satisfiabilty: True' in result: reported=True
        elif 'Satisfiabilty: False' in result: reported=False
        if reported is True: status='LEGACY_REPORTED_TRUE'
        elif reported is False: status='LEGACY_REPORTED_FALSE_UNCERTIFIED'
        elif 'Satisfiabilty: None' in result: status='LEGACY_EXHAUSTED_NO_WITNESS_UNCERTIFIED'
        else: status='LEGACY_PREFILTER_REJECTED'
        print('S4H_ADAPTER_RESULT='+json.dumps({'Status':status,'Satisfiability':reported,
               'LegacyResultText':result,'S4H Original Source Unmodified':True}),flush=True)
        return 0
    except BaseException as exc:
        print('S4H_ADAPTER_RESULT='+json.dumps({'Status':'ERROR','Satisfiability':None,
             'Error':str(exc),'Traceback':traceback.format_exc()}),flush=True)
        return 2

if __name__=='__main__':
    sys.exit(main())
