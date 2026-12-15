# Measured NatATL ablations

Records: 30. Definitive disagreements: 0.

| Semantics | Mode | Solved / total | Unknown | Errors | Solved median wall (s) | Paired speedup vs baseline |
|---|---|---:|---:|---:|---:|---:|
| memoryless | baseline | 3/3 | 0 | 0 | 0.7271 | -- |
| memoryless | cache | 3/3 | 0 | 0 | 0.7632 | 0.985 (3 pairs) |
| memoryless | cex | 3/3 | 0 | 0 | 0.7462 | 0.970 (3 pairs) |
| memoryless | combined | 3/3 | 0 | 0 | 0.6825 | 1.054 (3 pairs) |
| memoryless | full | 3/3 | 0 | 0 | 0.7253 | 1.012 (3 pairs) |
| recall | baseline | 3/3 | 0 | 0 | 0.7284 | -- |
| recall | cache | 3/3 | 0 | 0 | 0.8261 | 0.857 (3 pairs) |
| recall | cex | 3/3 | 0 | 0 | 0.7646 | 0.950 (3 pairs) |
| recall | combined | 3/3 | 0 | 0 | 0.7226 | 1.005 (3 pairs) |
| recall | full | 3/3 | 0 | 0 | 0.7059 | 0.907 (3 pairs) |

## Interpretation

- Overview aggregates heterogeneous cases; use by_configuration.csv for k/state/AP/coalition bottlenecks.
- Per-mode solved medians have selection bias; compare paired solved cases.
- Generation Seconds includes Prefix Seconds; Regex Compilation Seconds is inclusive in other phases.
- RSS is sampled, not an exact OS high-water mark. Partial timeout statistics are incomplete.
- Large requested k does not imply a large minimum winning strategy cost.
- No direct NatSTV or cross-semantics speedup claim follows from these ablations.
