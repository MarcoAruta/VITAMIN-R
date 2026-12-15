# Measured NatATL ablations

Records: 360. Definitive disagreements: 0.

| Semantics | Mode | Solved / total | Unknown | Errors | Solved median wall (s) | Paired speedup vs baseline |
|---|---|---:|---:|---:|---:|---:|
| memoryless | baseline | 68/90 | 22 | 0 | 0.6087 | -- |
| memoryless | full | 69/90 | 21 | 0 | 0.7300 | 0.975 (68 pairs) |
| recall | baseline | 85/90 | 5 | 0 | 0.9744 | -- |
| recall | full | 90/90 | 0 | 0 | 0.7716 | 1.947 (85 pairs) |

## Interpretation

- Overview aggregates heterogeneous cases; use by_configuration.csv for k/state/AP/coalition bottlenecks.
- Per-mode solved medians have selection bias; compare paired solved cases.
- Generation Seconds includes Prefix Seconds; Regex Compilation Seconds is inclusive in other phases.
- RSS is sampled, not an exact OS high-water mark. Partial timeout statistics are incomplete.
- Large requested k does not imply a large minimum winning strategy cost.
- No direct NatSTV or cross-semantics speedup claim follows from these ablations.
