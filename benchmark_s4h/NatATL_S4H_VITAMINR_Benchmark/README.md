# NatATL diagnostic benchmark: legacy S4H vs VITAMIN-R

This isolated comparator uses an instrumented VITAMIN-R snapshot in `vitamin_r/`, a TXT dialect bridge, and a subprocess runner with wall-time and RSS limits. The legacy S4H algorithm is not modified; the adapter handles parser/lexer isolation, output normalization, temporary paths and NumPy scalar representation compatibility. Source snapshot identifiers are in [SOURCES.txt](SOURCES.txt).

## Recorded results

The original `runs/` contains the 972 VITAMIN-R records and the 486 unsuccessful S4H startup attempts. `runs_fixed_s4h/` contains the 486 successful-start S4H reruns. Use the latter to replace the original S4H records, retaining the VITAMIN-R measurements unchanged. See [provenance](../../evidence/PROVENANCE.md) for outcomes, timing limitations and the repository-level aggregate analysis command.

## Fresh execution

Obtain the authorized original S4H source separately and place it in `s4h_legacy/` under this directory, with its expected `src/` and `util/` layout. Redistribution rights for this dependency have not been established. VITAMIN-R-only runs do not need to execute S4H. Use a separate environment from the main interface to preserve the comparator snapshot.

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ./vitamin_r
python -m pip install -r requirements-comparison.txt
python -c "import pkg_resources, binarytree, ply; print('Legacy dependencies OK')"
python -m compare.runner --preset smoke --engines s4h --timeout 10 --repeat 1 --memory-mb 4096 --out local_runs/smoke_s4h
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .\vitamin_r
.\.venv\Scripts\python.exe -m pip install -r requirements-comparison.txt
.\.venv\Scripts\python.exe -c "import pkg_resources, binarytree, ply; print('Legacy dependencies OK')"
.\.venv\Scripts\python.exe -m compare.runner --preset smoke --engines s4h --timeout 10 --repeat 1 --memory-mb 4096 --out local_runs/smoke_s4h
```

The requirements file pins setuptools to 80.9.0 for `pkg_resources` compatibility. Use Python 3.12 and NumPy 1.26.x (the comparator package constrains NumPy accordingly). If a smoke run reports `ERROR`, diagnose it before launching larger campaigns. On Windows use a short local project path to avoid path-length failures.

After a successful smoke test, a fresh matched pilot is:

```bash
python -m compare.runner --preset pilot --engines s4h,vitamin_baseline,vitamin_full --timeout 90 --repeat 3 --memory-mb 4096 --out local_runs/pilot
```

Use `python -m compare.runner --help` for other presets and options. Never overwrite archived `runs/` or `runs_fixed_s4h/` with fresh measurements. To recombine a new S4H run with an old matching campaign, the included `compare.combine_fixed_s4h` utility accepts `--old`, `--s4h`, and `--out`; verify input identities and settings first.

S4H's bounded-strategy semantics differ from those of VITAMIN-R. Legacy no-witness outcomes are uncertified. Do not treat startup failures as timeouts or compare unmatched positives as a speedup. Installation commands are derived from the supplied source and historical Windows protocol; this documentation update did not perform a fresh cross-platform S4H run.
