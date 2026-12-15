# Execution and semantics validation

- Source artifacts: `SOURCES.txt`. The S4H `src/` and `util/` Python files in this package are byte-identical to the user-supplied S4H snapshot.
- 3 bridge regression tests passed locally.
- NatATL smoke: 6 unique model/formula pairs x 3 backends = 18 isolated runs, using Python 3.13, NumPy 2.3, and temporary third-party dependencies extracted from the user-provided source archive. No subprocess failures; VITAMIN baseline/full agreed on all 6 model-checking verdicts. S4H reported two positive witnesses (trivial goal and unavoidable goal), three exhaustive no-witness outcomes, and one ATL rejection. This is functionality testing, NOT paper-grade speedup evidence.
- In that smoke, VITAMIN found positive witnesses where S4H exhausted without one on three scenarios. This cannot be interpreted as S4H being slower: they use non-equivalent policy semantics and complexity accounting.
- Dedicated parser bridge test: original S4H ATL and CTL PLY parser table collision detected; the worker binds a separate generated parser and lexer for each original grammar. Also corrects hardcoded output path and inconsistent CTL result language. S4H source is copied into a per-task working directory so PLY-generated tables cannot mutate the original code. Without this compatibility work, baseline reports can be corrupted.
- Self-contained model generator's test presets `states`, `agents`, `props`, `k` all generate and validate finite deterministic total CGS input cases; the resulting case counts after de-duplicating byte-identical models are 30, 28, 28, and 50 (three engines each, 1 repetition). The large cases were **generated**, not model checked in the local validation.
- `python -m compare.import_vitamin_runs` successfully imported a previously constructed VITAMIN-compatible test plan and both tools executed it; no earlier timing is reused.
- No Windows run was performed here. Install dependencies and run smoke in PyCharm/Python 3.12 before large campaigns.

## Why this is not yet a certified S4H-vs-VITAMIN speedup

1. S4H's syntactic bound is an *exact per-agent guard-expression budget* in the old enumeration; VITAMIN-R implements a *collective upper bound* with mandatory fallback. Equal k is NOT a mathematically equivalent hypothesis.
2. S4H keeps all `I`-labelled transitions even when a non-IDLE action is chosen, while the VITAMIN backend applies its own first-match action semantics. No generator conversion can automatically repair that model-checking semantics mismatch.
3. Original S4H candidate generation is not complete for the current NatATL fragment (e.g. duplicate-action policy rules and exact per-agent k restrictions). A reported S4H `False` is therefore not a proof of bounded NatATL unsatisfiability.
4. Limit outcomes (`UNKNOWN_TIMEOUT`, `UNKNOWN_MEMORY_LIMIT`) remain Unknown and appear only as right-censored events in performance profiles.
5. Matched *positive* witnesses are separated from the complete sample; controls with all states already satisfying the goal are labeled `trivial_agreement_control`, not presented as difficult examples.
6. Both packages are run as fresh child processes, including Python initialization. For the paper, inspect raw per-case verdicts and compare only semantically appropriate strata; publish disagreements separately.
