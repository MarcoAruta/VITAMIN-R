# NatATL S4H vs VITAMIN-R results

Records: 270; paired instances: 90

| Engine | Runs | Finished processes | Positive | Timeout | Errors |
|---|---:|---:|---:|---:|---:|
| s4h | 90 | 0 | 0 | 0 | 90 |
| vitamin_baseline | 90 | 90 | 57 | 0 | 0 |
| vitamin_full | 90 | 90 | 57 | 0 | 0 |

S4H/Full paired positive matches: **0**.
Geometric S4H/Full runtime ratio on those matches: **None**.
Nontrivial matching positives: **0**; nontrivial ratio: **None**.
Legacy exhausted without witness vs VITAMIN positive: **0** (a reported discrepancy, not a speedup).
S4H-vs-full reported disagreements: **0**.
VITAMIN baseline-vs-full definitive disagreements: **0**.

**Interpretation:** A finished S4H process is not necessarily a correct NatATL decision. S4H is a legacy snapshot with different strategy cost and idle semantics; S4H-negative reports are not treated as certified NatATL counterexamples. No speedup may be claimed on false-positive/negative discordant rows. All subprocess initialization costs are included and all limits are censored.

Figures: `figures/completion.pdf` and `figures/paired_positive.pdf`.
