# VITAMIN-R

**Finite-state recall and counterexample-guided verification of natural strategies**

VITAMIN-R is a research extension of the [VITAMIN model checker](https://github.com/VITAMIN-organisation/vitamin-model-checker) for Natural Alternating-time Temporal Logic (NatATL). It searches for bounded-complexity collective strategies in multi-agent systems and verifies temporal objectives against all opponent choices.

The artifact accompanies the submission *VITAMIN-R: A Finite-State Recall and Counterexample-Guided Verification Tool for Natural Strategies* to the AAMAS 2027 Demonstration Track. It is an experimental research artifact, not an official upstream VITAMIN release.

## Features

- Exact bounded search for supported memoryless and regular-history natural strategies, with cost-ordered candidate generation.
- Finite automata for regular-history guards and temporal fixpoint verification over unbounded executions.
- Counterwitness replay, collective-prefix pruning and semantic caching to reduce redundant verification.
- Optional ATL-negative prefiltering.
- Local interactive interface for CGS editing, strategy synthesis, baseline/optimized comparisons and counterwitness exploration.
- Deterministic verdict explanations and optional local LLM-assisted paraphrases grounded in formal evidence. The LLM never decides a verification verdict.

## Quick start

Use Python **3.11 or 3.12**. The demonstration runs on a local browser without a GPU, account or paid API. Installation requires access to the Python dependencies; afterward the core demo operates offline.

### macOS / Linux

```bash
git clone https://github.com/MarcoAruta/VITAMIN-R.git
cd VITAMIN-R/VITAMIN_R_CF
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python demo/natatl_counterfactual_demo.py
```

If Python 3.11 is installed instead, substitute `python3.11` for `python3.12`.

### Windows (PowerShell)

```powershell
git clone https://github.com/MarcoAruta/VITAMIN-R.git
cd VITAMIN-R/VITAMIN_R_CF
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

Open <http://127.0.0.1:8765> in a modern browser. If the port is occupied, append `--port 8766` to the launch command and open the corresponding URL. Stop the server with Ctrl+C. PyCharm users can open `VITAMIN_R_CF` and select the new virtual environment as the project interpreter.

## Demonstration workflow

1. Load **Memory matters** and keep the supplied CGS, coalition and complexity bound.
2. Verify the objective using memoryless semantics, then repeat using recall.
3. Inspect the returned strategy, its cost and the global verdict.
4. Enable baseline comparison within the same semantics and inspect the search and verification counters.
5. Explore a returned counterwitness using the replay controls.
6. Open **Explain Verdict** to inspect the evidence ledger and the deterministic explanation.

A counterwitness for one rejected candidate does not prove that the existential NatATL formula is false. A timeout or resource limit is an unknown result. Memoryless and recall have different fallback/appropriateness conventions in this implementation; their runtimes are not a controlled comparison of optimizations.

See the [installation and usage guide](docs/USAGE.md) for CLI commands, local LLM setup and tests.

## Experimental results

### Internal ablation (360 recorded runs)

The internal campaign compares baseline and full optimization under each semantics on 90 ten-state problems, with three agents, coalitions of size two, eight atomic propositions, bounds from 2 to 128, and a 60-second timeout.

| Semantics | Baseline solved | Full solved | Geometric-mean speedup on jointly solved pairs |
|---|---:|---:|---:|
| Memoryless | 68/90 | 69/90 | 0.975x |
| Recall | 85/90 | 90/90 | 1.947x |

No definitive verdict disagreement was observed. On 25 jointly solved recall alias-control pairs, the geometric-mean speedup is 6.54x; median product constructions decrease from 80,953 to 18. The memoryless results show that optimization overhead can offset savings.

### Diagnostic comparison with legacy S4H (1,458 valid campaign records)

The comparison uses 486 corrected S4H executions and 486 executions of each VITAMIN-R configuration. The original 486 S4H startup errors are retained separately for provenance and are not counted as performance outcomes.

| Outcome | Legacy S4H | VITAMIN-R baseline | VITAMIN-R full |
|---|---:|---:|---:|
| Positive | 107 | 325 | 325 |
| Legacy prefilter rejection | 82 | — | — |
| Legacy no witness (uncertified) | 247 | — | — |
| Verified negative | — | 146 | 146 |
| Timeout | 50 | 15 | 15 |

On 107 matched positive controls, full VITAMIN-R is faster in all 107 recorded pairs, with a geometric-mean wall-time speedup of **1.67x**. Full VITAMIN-R returns definitive results for 35 of the 50 S4H timeout records (34 positive and one negative), corresponding to a **70% reduction in timeout counts**.

**Interpretation:** S4H and VITAMIN-R differ in bounded-strategy and fallback conventions. This is a diagnostic comparison, not a proof of semantic equivalence, a general speedup guarantee or a complete comparison of all NatATL implementations. S4H no-witness outcomes are not certified negatives. Timing ratios use jointly positive controls, not imputed timeout durations.

## Reproducibility

From the repository root, recompute the reported aggregates from the archived CSV files with Python's standard library:

```bash
python3 scripts/check_reported_results.py
```

On Windows, use `py -3.12 scripts/check_reported_results.py`.

See [reproducibility and data provenance](evidence/PROVENANCE.md) and the [S4H comparison guide](benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/README.md). These distinguish analysis of archived measurements, fresh executions, and missing historical inputs. The script does not rerun the model checkers.

## Repository layout

| Path | Contents |
|---|---|
| [`VITAMIN_R_CF/`](VITAMIN_R_CF/) | Main checker, interactive demo, examples and tests |
| [`VITAMIN_R_CF/docs/NatATL/`](VITAMIN_R_CF/docs/NatATL/) | Semantic contracts and optimization arguments |
| [`VITAMIN_R_CF/experiments/natatl_cf/`](VITAMIN_R_CF/experiments/natatl_cf/) | Internal ablation runner and synthetic benchmark generator |
| [`benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/`](benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/) | Isolated comparator, bridge, inputs and recorded external runs |
| [`evidence/internal_natatl_360/`](evidence/internal_natatl_360/) | Original internal measurements and paired records |
| [`evidence/`](evidence/) | Evidence and provenance |

## Scope and limitations

Exactness and completeness refer to the implemented grammar, admissibility rules, cost convention and supported CGS semantics, not arbitrary perfect-recall strategies. See the [recall completeness scope](VITAMIN_R_CF/RECALL_COMPLETENESS_SCOPE.md) and [failure-reuse soundness arguments](VITAMIN_R_CF/docs/NatATL/COUNTERFACTUAL_SOUNDNESS.md). The first winning cost-ordered profile is minimum-cost within the supported search space when search and verification complete correctly. LLM paraphrases are explanatory, not formal proofs. The server is a local research demo; do not expose it directly on a public network.

## Attribution and license

VITAMIN-R builds on the work of the VITAMIN team. The VITAMIN-derived code retains its original **Source-Available Non-Commercial License**, copyright and attribution. See [LICENSE](VITAMIN_R_CF/LICENSE) and the [licensing notes](docs/LICENSING.md). Commercial use requires prior written permission from the copyright holder. This is not an OSI open-source license. Third-party components remain subject to their own terms.

The legacy S4H source is a separately obtained dependency for reproducing the comparator, not part of the VITAMIN license grant. Obtain it from an authorized source before rerunning S4H.

For academic references, see the accompanying submission and the upstream [VITAMIN repository](https://github.com/VITAMIN-organisation/vitamin-model-checker). No acceptance or official upstream endorsement is implied by this repository.
