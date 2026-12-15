# Data provenance and interpretation

- `internal_natatl_360/results_360_original.csv`: recovered observed 360-run NatATL baseline/full experiment. This is an **internal ablation**, NOT S4H vs VITAMIN-R.
- `internal_natatl_360/pairs_180_original.csv`: 180 paired internal comparisons, recovered from earlier analysis directory.
- `internal_natatl_360/summary_original.json`: original 360-run aggregated data.
- `VITAMIN_R_CF/validation/`: historical test logs (`all_tests.log`, etc.), 30 smoke output and records, not newly executed results.
- `VITAMIN_R_CF/experiments/natsl/published/scalability/`: preserved historical published scalability data already packaged with backend; not S4H comparator results.
- `benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/`: isolated runner and S4H source + bridge, **no full head-to-head campaign results.csv was included** in uploaded comparator archive.
- `VITAMIN_R_CF/experiments/natatl_extension/` and `benchmarks/natatl_extension_50_100/`: benchmark generation scripts and pilot input cases, **not executed 50--100-state result files**.
- `timeout_1000_user_transcript_NOT_RAW_RESULTS.txt`: user-provided observed outcomes (20 timeout, 2 false among memoryless baseline reruns) without corresponding raw rerun CSV. Do not join to problem ids until raw files are available.
- `paper/current_overleaf/data`: same 360-run dataset, preserved to keep paper reproducible.
- `source_archives/`: all 9 unmodified ZIP inputs, to permit an exact rollback and source recovery.

No S4H vs VITAMIN-R ~3000-run result set was found in the nine submitted ZIP archives. Do not claim or plot head-to-head speedup based on the 360-run ablation.
