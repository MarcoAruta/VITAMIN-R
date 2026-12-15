# NatATL counterfactual ablation protocol

Run from the project root. Install with Python 3.11/3.12:
`python -m pip install -e ".[dev,benchmarks]"`.
All algorithms run locally; no LLM calls, remote solver or external benchmark
service is used. The source snapshot, inputs and environment are fingerprinted.

## Scientific questions

1. How much work is spent generating guarded-action syntax, validating policies,
   building products, replaying certificates, constructing cache keys and checking
   universal temporal fixpoints?
2. Do scoped failure certificates save full products/checks, and does universal
   completion coverage prevent entire collective subtrees from being generated?
3. When do the added filters cost more than they save?
4. Does raising k expose harder necessary witnesses, or merely loosen a bound
   already satisfied by a cheap witness? No preset asserts a general minimum-k
   theorem. Metadata's recall witness costs are upper bounds, not minima.

## Five modes, per semantics

| Mode | New graph cache | Failure replay | Coalition-prefix pruning |
|---|---|---|---|
| baseline | no | no | no |
| cache | yes | no | no |
| cex | no | yes | no |
| combined | yes | yes | no |
| full | yes | yes | yes |

Baseline is the **uploaded corrected checker**, including its existing policy
and monitor caches, NOT the faulty old S4H program. All modes share generation,
budget, parsing, semantic conventions, query scope and admissibility.
The optional ATL-negative prefilter is independent of these modes. First run
without it to expose failing-candidate reuse; then repeat with
`--atl-prefilter` into a different output directory.

Memoryless defaults to first-match appropriateness; `--appropriateness global`
is available. Recall is globally appropriate with mandatory IDLE fallback.
The default task is the **complete truth set of original states**, not only s0.
Unreachable padding may therefore increase work. Direct CLI `--initial-only` is
available only for memoryless and is deliberately not mixed into these presets.
Do not pool memoryless and recall speedups or assume equal k means equal semantics.

## Presets

Default: all five modes, both backends, 3 repetitions (smoke has 1).

| Preset | Configurations | Default isolated runs | Main variation |
|---|---:|---:|---|
| smoke | 3 | 30 | transport, verdict and output validation |
| pilot | 12 | 360 | k=2,3,4 on four small families |
| k | 40 | 1200 | k=1,2,3,4,5,6,8,10,16,32 |
| states | 20 | 600 | states=4,6,10,20,40; AP fixed at 3 |
| props | 10 | 300 | AP=2,3,4,6,8; states fixed at 6 |
| coalition | 6 | 180 | coalition=1,2,3 of 4 agents; k=|A|+2 |
| suite | 76 | 2280 | union of k/states/props/coalition axes |

The coalition sweep holds the budget **above mandatory fallback cost** fixed,
not the absolute k. Changing coalition membership also changes ability. To
study fixed absolute k explicitly override `--k`, using a separate output.
Total agents never change within the coalition preset. Generation of a dense
rectangular CGS itself scales with joint-action arity; this phase is outside
worker timing, while parsing is inside end-to-end wall time.

### Families

- `easy_positive`: constant GO suffices; control for cheap witnesses at high k.
- `adversarial_trap`: the final agent can veto a move to goal; low-dimensional
  failures recur across choices of redundant coalition agents. With the final
  agent outside A, ATL-negative filtering would hide the candidate bottleneck.
- `joint_coordination`: the first up to three agents must coordinate GO.
- `label_patterns`: required choices vary along a chain; genuine labeling-class
  count is recorded and no minimal guard-cost claim is made.
- `equivalent_props`: p_i duplicate one valuation bit. For AP>=2, additional
  names enlarge syntactic generation without adding a new separating feature.
- `history_alias` and `history_sequence`: non-goal labels coincide while the
  required finite action word varies. Exact-length regular guards provide a
  constructive upper bound; they need not be the cheapest representation.
- `unreachable_padding`: s0's component stays small; the all-state query still
  includes the extra states. Not evidence of reachable-state scalability.

The benchmark game generator uses {IDLE,GO} for every agent; it does not increase
or vary the action alphabet. Add real inputs and other action alphabets via
`--cases`. Synthetic families are diagnostic and are not a representative
benchmark of arbitrary industrial systems or a NatSTV comparison.

## Commands

```bash
python experiments/natatl_cf/run.py --preset smoke --out runs/smoke --timeout 30 --memory-mb 4096
python experiments/natatl_cf/run.py --preset pilot --out runs/pilot --timeout 60 --memory-mb 4096
python experiments/natatl_cf/run.py --preset k --out runs/k --timeout 120 --memory-mb 4096
python experiments/natatl_cf/run.py --preset states --out runs/states --timeout 120 --memory-mb 4096
python experiments/natatl_cf/run.py --preset props --out runs/props --timeout 120 --memory-mb 4096
python experiments/natatl_cf/run.py --preset coalition --out runs/coalition --timeout 120 --memory-mb 4096
```

Commands are intentionally one line for Windows PowerShell compatibility. In
PyCharm use `experiments/natatl_cf/run.py`, repository root working directory,
the installed environment, and arguments such as
`--preset pilot --out runs/pilot --timeout 60 --memory-mb 4096`.

Use `--plan-only` before a long campaign; follow with the **same options** plus
`--resume` to execute. The hard per-process timeout includes startup and parsing;
cooperative search timeout starts later. Process RSS is sampled every 20 ms and
includes descendants where supported by psutil. It is a sampled peak, not exact
kernel maximum. A memory ceiling requires psutil and kills the worker, returning
UNKNOWN_MEMORY_LIMIT. Missing psutil leaves RSS unavailable, not zero. Run-order is
seeded and shuffled; runs are sequential to avoid parallel-load confounding.
Close unrelated heavy applications, keep power/CPU settings fixed and preserve
the manifest. Repetitions vary process starts, not model seeds.

Useful restrictions/overrides:

```bash
python experiments/natatl_cf/run.py --preset k --semantics recall --modes baseline,full --k 2:6 --repeat 1 --out runs/recall_pilot --timeout 60
python experiments/natatl_cf/run.py --preset coalition --k 5 --out runs/coalition_fixed_k --timeout 60
python experiments/natatl_cf/run.py --preset pilot --atl-prefilter --out runs/pilot_atl --timeout 60 --memory-mb 4096
```

`--families` filters families present in the preset. `--states`, `--props`,
`--agents` and `--coalition` replace the corresponding fixed metadata. `--seed`
controls run order and PYTHONHASHSEED; each model's explicit seed is also logged.
`--max-candidates` is an optional total formula-search budget, not a false cutoff.
`--max-replay-steps` bounds only each replay; on exhaustion normal verification
continues. Cache and certificate caps affect only speed, not correctness.

## Existing input.txt and formula.txt

Create `my_cases.json` next to the model/formula files:

```json
[
  {
    "id": "actual_case",
    "model": "input.txt",
    "formula_file": "formula.txt",
    "semantics": ["memoryless", "recall"],
    "metadata": {"family": "my_benchmark", "k": 5, "coalition_size": 2}
  }
]
```

A literal `"formula": "<{1,2},5>F goal"` can replace `formula_file`. Paths are
relative to the JSON file; an explicit semantics array restricts that case.
Add one JSON entry per formula/model variant. Metadata should describe actual
inputs and is not interpreted as a transformation of the formula. The generic
`--k`/size overrides apply to generated presets, **not** custom cases.

```bash
python experiments/natatl_cf/run.py --cases my_cases.json --out runs/real_models --timeout 120 --memory-mb 4096
```

## Resumption and error handling

After interruption, repeat the exact command with `--resume`. It refuses code,
input, environment or option changes; use a new output for those. `--retry-unknown`
with resume reruns saved unknown/error cases with the same protocol. A completed
record is written atomically before checkpointing the CSV. Summary can also be
regenerated from individual record files if execution was interrupted.

TIMEOUT, MEMORY, cooperative candidate/time LIMIT, exception ERROR and a completed
False result are **distinct**. No result is inferred from an absent result file.
On hard interruption only the latest ~1s progress checkpoint may survive; those
counters are partial and can be missing if startup was interrupted. The runner
never converts partial counters to exhaustive proof. A source edit during an
active campaign is unsupported: stop, keep old output, start a fresh campaign.

## Outputs and metrics

`manifest.json`: code/input/plan/environment fingerprints, dependency versions,
CPU/platform/RAM and sampling settings. `plan.json`: full randomized run list.
`models/`: immutable per-problem TXT copies. `cases/<id>/`: command, formula,
stdout/stderr, result JSON, progress, measurement and atomic `record.json`.
`results.csv`: one row per process. `summary.json/md`: completion categories,
same-problem verdict/state-set disagreement detection and paired solved speedups.

The summary compares modes **within one backend**, including exact truth sets,
not merely s0. Any definitive disagreement must be investigated before timing
claims; summary exits with code 2 on disagreement. Ratios include only pairs
solved by both baseline and variant and are therefore selection-biased; also
report solved/timeout/error counts, never only ratios. No timeout is assigned
an invented successful runtime. Do not pool different workloads or semantics.

Counters: candidates actually emitted, admissible/inadmissible policies,
preexisting duplicate policies, learned failures, replay rejections/inconclusive
replays, partial-profile nodes pruned, graph hits, products/nodes/edges and
fixpoint checks. `Prefixes Pruned` counts **search nodes**, not an estimated
number of eliminated descendants. Timing counters separate generation,
validation, products, cache keys, temporal checks and failure processing.
`Generation Seconds` **includes** prefix callbacks; `Prefix Seconds` is a nested
timer. Regex-compilation time is also included in its calling phases. Do not
sum overlapping timer columns into total wall time. Use the manifest and raw
JSON to distinguish unmeasured/partial counters from true zeros.

## What is still pending

The included smoke and regression evidence validate the implementation workflow;
they do not establish a scaling frontier, a maximum feasible k, or superiority
over NatSTV/POS2NAT. After local campaigns, add paired tables/plots and a resource
frontier (per family, backend and machine), quantify overhead and avoided work,
and distinguish cheap-witness upper bounds from proved hard thresholds.
Retain the complete `runs/<campaign>` folder for review; do not send only its CSV.

`by_configuration.csv` groups only repetitions of an identical problem/backend/mode. Use it for per-family, per-k and per-size bottleneck analysis. Its phase medians exclude unknown runs; use raw per-run records for partial timeout diagnostics. The overview table pools heterogeneous configurations and is not a scaling frontier.
