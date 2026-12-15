# NatATL benchmark: S4H (legacy memoryless) vs VITAMIN-R

Open `START_HERE_IT.md` for all PyCharm/PowerShell commands. Includes the original
S4H snapshot (without algorithm changes) and the instrumented VITAMIN-R Python
package in isolated directories, a state-preserving TXT dialect converter,
a resumable wall-time/RSS-limited subprocess benchmark, and two publication-style
vector figures generated from measured results.

**Critical:** S4H and VITAMIN-R use different bounded-strategy semantics.
`S4H False` is reported as **uncertified**; no benchmark framework can fix this
without modifying the S4H algorithm. Compare matching positive cases and
report disagreements; do not manufacture a "state-of-the-art" speedup.

Original S4H parser/CTL status IO incompatibilities are handled *only* by the
subprocess adapter: per-parser PLY table and lexer separation, Italian/English
result literal normalization, NumPy scalar eval namespace, temporary path.
All src/ and util/ legacy files are unchanged relative to the supplied ZIP.

Use `python -m compare.import_vitamin_runs` to reuse NatATL models and formulas
from an existing VITAMIN-R campaign; timing comparisons always rerun all engines.
