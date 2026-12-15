"""Run the instrumented memoryless/recall backend from an installed VITAMIN."""
from __future__ import annotations
import argparse
import json
import os
import sys
import traceback
from pathlib import Path


def atomic_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(temp, path)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, required=True)
    fg = p.add_mutually_exclusive_group(required=True)
    fg.add_argument("--formula")
    fg.add_argument("--formula-file", type=Path)
    p.add_argument("--semantics", choices=("memoryless", "recall"), default="recall")
    p.add_argument("--mode", choices=("baseline","cache","cex","combined","full"), default="full")
    p.add_argument("--appropriateness", choices=("first-match","global"), default="first-match")
    p.add_argument("--atl-prefilter", action="store_true")
    p.add_argument("--timeout", type=float)
    p.add_argument("--max-candidates", type=int)
    p.add_argument("--max-replay-steps", type=int, default=100000)
    p.add_argument("--max-certificates", type=int, default=64)
    p.add_argument("--max-cache-entries", type=int, default=10000)
    p.add_argument("--collect-evidence", action="store_true")
    p.add_argument("--initial-only", action="store_true", help="Memoryless root-only decision; not a full state-set benchmark")
    p.add_argument("--json", type=Path)
    p.add_argument("--progress-file", type=Path)
    args = p.parse_args(argv)
    try:
        from model_checker.algorithms.explicit.NatATL.optimized import model_checking
        from model_checker.algorithms.explicit.NatATL.search_control import SearchOptions
        formula = args.formula if args.formula is not None else args.formula_file.read_text(encoding="utf-8-sig").strip()
        options = SearchOptions.mode(args.mode, atl_prefilter=args.atl_prefilter,
                    timeout=args.timeout, max_candidates=args.max_candidates,
                    max_replay_steps=args.max_replay_steps, max_certificates=args.max_certificates,
                    max_cache_entries=args.max_cache_entries, collect_evidence=args.collect_evidence)
        progress = None if args.progress_file is None else lambda stats: atomic_json(args.progress_file,stats)
        result = model_checking(formula,str(args.model.resolve()),semantics=args.semantics,
                    options=options,appropriateness=args.appropriateness,
                    return_all_states=not args.initial_only,progress=progress)
        result["formula"] = formula
        code = 0
    except Exception as exc:
        result = {"Satisfiability": None, "Status": "ERROR", "Error Type": type(exc).__name__,
                  "Error": str(exc), "Traceback": traceback.format_exc()}
        code = 2
    if args.json:
        atomic_json(args.json,result)
    print(json.dumps(result,indent=2,sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
