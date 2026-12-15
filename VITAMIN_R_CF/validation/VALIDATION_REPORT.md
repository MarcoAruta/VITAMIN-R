# Validation report -- experimental VITAMIN-R extension

Date: 2026-11-14. This report records executed tests, not a proof of the complete
NatATL implementation or an external scalability comparison.

## Executed checks

- Before edits, the uploaded NatATL unit/integration selection: **106 passed**.
- Added counterfactual regression selection: **57 passed**.
- Complete repository suite after integration: **888 passed in 25.85 seconds**,
  including the 57 added tests. See `all_tests.log`; no algorithm mock was used.
- Final smoke: **30/30 definitive results**, five modes x two backends x three
  problems, zero errors, zero definitive verdict/state-set disagreements.
- Resume: 30 saved record mtimes unchanged; changing the timeout while resuming
  was correctly rejected instead of mixing protocols.
- Three deliberately tiny hard-timeout runs: all `UNKNOWN_TIMEOUT`, verdict null.
- Three deliberately tiny RSS-ceiling runs: all `UNKNOWN_MEMORY_LIMIT`, verdict null.
- Actual HTTP API: baseline/full checks of history_alias and adversarial_trap
  agreed; malformed content type and cross-origin requests rejected.
- Interface JavaScript/DOM rendering in Chromium using these actual HTTP outputs:
  no page errors, four failure traces displayed. The container browser's policy
  blocks direct localhost navigation, so HTTP transport was tested with Python
  and rendering separately; a full native browser-fetch end-to-end test was NOT
  performed in this environment. The screenshot states this QA arrangement.
- The Overleaf draft was compiled with pdfLaTeX/BibTeX, all four pages rendered
  and visually inspected. No bibliography placeholders or overfull boxes remain;
  video/artifact/editor metadata are explicit pending-submission items.

## Environment qualification

The available container ran Python 3.13.5, NumPy
2.3.5, pydantic
2.13.5, psutil
7.2.2, pytest 9.0.2.
The inherited distribution pins NumPy 1.26.x and targets Python 3.11/3.12.
A fresh clean Python 3.12 installation could not be executed here. For the tests,
the project was installed editable with dependency resolution disabled and
unmodified PLY 3.11 modules already vendored by the environment were exposed on
PYTHONPATH. This was a dependency-loading accommodation, not a substituted
model-checking algorithm. That local dependency copy is **not** shipped.
The supplied instructions install declared dependencies normally in Python 3.12.
Rerun the suite in that local environment before reporting experiments.

## Source and measurement scope

Final benchmark source fingerprint:
`05162593a42af601c6f3510dabab76d8ba03c1f2d4ab26987d382586fb866562`.
The runner intentionally excludes tests and auto-generated parser tables from
this fingerprint; source checksums/provenance list intended changes separately.
Original parser tables are restored in the archive to avoid shipping incidental
regeneration differences. No full GitHub CI, lint/typecheck or machine-checked
correctness proof is claimed. Small random differential tests and exact finite
oracles cover regressions; agreement with baseline cannot discover all shared
bugs. Every public scientific claim remains restricted to the documented grammar,
cost and model/appropriateness assumptions.

The smoke output contains wall times because the runner always records them.
They are **software QA data**, not the local scaling campaign and not evidence
of a general speedup or a larger feasible k. Do not insert them as the paper's
performance results. Review `by_configuration.csv` for actual campaign analysis;
keep unknown/resource-limited runs in raw results instead of discarding them.
