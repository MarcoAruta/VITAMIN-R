# Preliminary experimental findings (derived from 360 user-supplied runs)

All results are **measured data**, not estimates. The submitted `results.csv` is kept byte-identical to the user upload.

## Workload and protocol

- Source corpus: controlled NatATL CGSs; 6 distinct source CGSs (3 families x 2 seeds), 15 k values = 90 model/formula instances. Every instance runs memoryless/recall and baseline/full, giving 360 runs.
- `states=10`, `agents=3`, `coalition_size=2`, `propositions=8`; `query_scope=all_states`, `action_remapping=B_to_IDLE`, ATL pre-filter executed on each run; timeout setting 60 seconds.
- Only one repetition per configuration; source CPU/RAM not given in supplied attachments; previous user terminal indicates Windows/Python3.12.2.
- Both modes from the same backend solve exactly the same input; cross-backend timings or verdicts are not treated as equivalent specification tasks.

## Outcomes

| Semantics | Baseline definite | Full definite | Baseline timeout | Full timeout | Geometric-mean paired speedup | Paired n |
|---|---:|---:|---:|---:|---:|---:|
| Memoryless | 68/90 | 69/90 | 22 | 21 | 0.975331x | 68 |
| Recall | 85/90 | 90/90 | 5 | 0 | 1.947372x | 85 |

- No definitive verdict disagreements between modes; 0 `ERROR` statuses. All 48 timeout records are marked `partial_statistics=True`; no timeout is counted as False.
- One memoryless case (`alias_control`, k=6) and five recall `alias_control` cases (k=6,8,24,96,128) went from baseline timeout to full definite.

## Recall by family, paired definitive runs only

| Family | Paired n | Baseline median products | Full median products | Paired geometric-mean wall speedup |
|---|---:|---:|---:|---:|
| constant_control | 30 | 17 | 17 | 0.932579x |
| forced_switch | 30 | 1,957 | 18 | 1.482409x |
| alias_control | 25 | 80,953 | 18 | 6.536451x |

Interpretation: on the tested alias cases, huge product-construction reductions align with faster end-to-end recall checks, but full mode may pay overhead on easy cases.

## Important limitations

1. These are **only the k-axis runs**, not the planned independent 10-50-state / 2-8-agent / 8-12-AP campaigns, even if the overall benchmark generator can create those cases.
2. A large allowed k is not a large minimum required strategy cost; many successes stop at cheap witnesses.
3. Four mechanisms are not separately identified here: these runs compare only baseline against full, so we cannot independently attribute the gain to cache, replay or prefix pruning. Run `cache`, `cex`, `combined` for an ablation.
4. The two seeds per family reused at 15 bounds produce correlated tasks. Single repetition and noisy Windows process startup limit precise timing claims.
5. Censored timeout durations cannot be used in paired geometric-mean speedups; timeouts do contribute to completion profiles as unresolved tasks. Counters from timeout runs are partial and not used for paired-work medians.
6. Memory usage in the CSV is sampled RSS, not precise peak usage. The source machine hardware configuration was not supplied with the results.
7. A measured comparison with S4H and NatSTV, and the independent state/agent/AP scaling sweeps, is outside the supplied evidence.

## Addition: one measured 2.80x recall case (internal paired comparison)

The following comes from `data/results.csv`, whose original 360 rows remain unmodified:

| problem_id | semantics | baseline wall (s) | full wall (s) | ratio | baseline products | full products | baseline candidates | full candidates |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `03d5426f48b56d7fd983` | recall | 49.940186 | 17.836813 | 2.7998x | 156409 | 18 | 156409 | 132283 |

The statistic is **one paired observation from VITAMIN-R internal baseline/full**. It is not an external S4H-vs-VITAMIN-R speedup. It cannot isolate the contribution of replay versus cache versus prefix pruning individually. The S4H pre-cost 101124 figure is a **separate, fixed-seed source-code audit** (see `REVISION_NOTES_IT.md` and `scripts/audit_s4h_generator.py`).
