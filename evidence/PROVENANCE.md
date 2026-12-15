# Data provenance and reproducibility

This artifact preserves recorded measurements. The documentation update changes no recorded time, status, model, or algorithm. The figures and conclusions must distinguish the two campaigns below.

## 1. Internal NatATL ablation

- [`internal_natatl_360/results_360_original.csv`](internal_natatl_360/results_360_original.csv): 360 recorded executions (90 problem IDs, two semantics, two modes).
- [`internal_natatl_360/pairs_180_original.csv`](internal_natatl_360/pairs_180_original.csv): 180 paired baseline/full comparisons.
- [`internal_natatl_360/summary_original.json`](internal_natatl_360/summary_original.json): original aggregate data.
- [`internal_natatl_360/check_counts.json`](internal_natatl_360/check_counts.json): archived counter analysis.

Both modes use the same search conventions within each semantics; the documented historical campaign used ATL prefiltering in both modes. A speedup is baseline wall time divided by full wall time. Geometric means use jointly solved pairs. Memoryless: 68/90 baseline and 69/90 full, 0.975x. Recall: 85/90 baseline and 90/90 full, 1.947x. There were no definitive status disagreements in matched pairs. The 25 jointly solved recall alias-control pairs yield 6.54x; median products 80,953 to 18. Counters measure different operations; product reductions are not necessarily reductions in emitted syntactic candidates.

The original CSV includes source paths, model hashes, formulas and experiment metadata. The exact original 90-case model set and full run manifest could not be located in the supplied consolidated project as standalone files; consequently, recomputing the aggregates is supported, while an exact rerun of that historical campaign is not established by this archive. The included synthetic generator and pilot cases support new experiments. Do not equate them with the historical inputs. Historical paths may refer to a different local filesystem.

`timeout_1000_user_transcript_NOT_RAW_RESULTS.txt` records a later user-reported rerun without its raw CSV; it is not joined to the 60-second campaign and is excluded from all headline results.

## 2. External legacy S4H comparison

Directory: [`../benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/`](../benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/).

The six axes are `smoke`, `pilot`, `states`, `agents`, `props`, `k`. For each:

- `runs/<axis>/results.csv`: original records including VITAMIN-R baseline/full and the failed S4H startup attempt.
- `runs_fixed_s4h/<axis>/results.csv`: corrected S4H-only rerun.
- `cases.json`, `manifest.json` and model inputs within the campaign directories preserve the corresponding specifications and execution metadata.

Use the 972 original VITAMIN-R rows plus the 486 corrected S4H rows, matching the campaign directory together with `axis`, `case_id`, and `repetition` (some case IDs recur across campaigns). Do not include the 486 original S4H rows, all of which failed because `pkg_resources` was missing. The old aggregate in `external_s4h_vitamin_original/` is deliberately retained as historical evidence, not the source of the final S4H timing claims. The corrected dependency setup pins `setuptools==80.9.0` and uses NumPy 1.26.x; the recorded corrected runs were made on Windows with Python 3.12.2. The normal campaign timeout was 90 s, except the 10 s smoke tests; the RSS ceiling was 4096 MB. The normal repetitions were three, except smoke (one).

Corrected results (486 records per engine): S4H 107 reported positive, 82 legacy prefilter rejection, 247 uncertified no-witness, 50 timeout. VITAMIN-R baseline and full each return 325 positive, 146 negative, 15 timeout. The 107 jointly positive S4H/full pairs yield 1.66594x geometric-mean speedup. Full resolves 35 of the 50 S4H timeout records (34 positive, one negative). The timeout count reduction is 70%.

All recorded bridge rows carry `case_semantic_bound_equivalent=False`. Different cost and idle conventions preclude treating the entire comparison as a semantically equivalent benchmark. A legacy no-witness result is not a certified negative. The diagnostic timing statistic is conditional on jointly positive cases; it must not be interpreted as a speedup over the entire input distribution.

## 3. Recompute the numbers

From repository root:

```bash
python3 scripts/check_reported_results.py
```

The script reads the paired internal and original/fixed external CSVs, verifies key coverage, counts statuses and calculates the reported timing ratios. It does not execute the solvers or alter any CSV. See the [comparator guide](../benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/README.md) for new executions.

## 4. Other materials

Historical validation logs are archived test evidence, not newly executed tests. The larger-model pilot inputs and generator are not evidence of completed measurements merely because the files are present. Archived manuscripts and original ZIPs are not required to run the public demo. Raw task logs and archive duplicates may be retained privately rather than published; the CSV aggregates remain available. Historical checksum manifests describe their original snapshots and must not be presented as checksums of the updated public repository.
