# VITAMIN NatATL — source review of the supplied Codespace snapshot

**Basis:** user-uploaded `natatl-pr-review.tar.gz` (source, Git status, tracked diff, selected tests). This is a review of that snapshot, **not** a proof of full NatATL semantic equivalence or a complete repository-wide CI run.

## Summary and release recommendation

**DO NOT OPEN A PR CLAIMING COMPLETE MEMORYLESS + RECALL MODEL CHECKING YET.** The implementation is materially better than the old fixed-depth Recall tree checker and the reported NatATL integration suite passed 11/11, but two reproducible compatibility defects must be fixed and the Recall decision procedure has a declared completeness gap.

No Debate/LLM/Judge/abstention subsystem was identified in the NatATL source. `INCONCLUSIVE` is a model-checking search status, not a Debate component.

## Verified defects — fix supplied in the companion patch

### P1 — Single-agent nominal CGS actions rejected by Recall

`model_checker/algorithms/explicit/NatATL/Recall/recall_cgs_semantics.py`, original lines 70–76. The shared parser accepts `parse_joint_action_cell('MOVE_FORWARD',1) == [['MOVE_FORWARD']]`, but Recall's own preflight erroneously checks `len(raw_joint) == 1` unless the token is `IDLE`. Thus a legitimate one-agent nominal action fails **before strategy search**. Reproduced on a deterministic total 2-state CGS. Fixed by applying the compact-character length check only when there are more than one agents, and using `strict_arity=True` on the shared parser for all joints.

### P1 — Positional legacy action extraction broken for partial coalitions

`model_checker/parsers/game_structures/cgs/cgs_actions.py`, original lines 136–163. `extract_actions_for_agents([['AB,CD']],[1])` currently yields agent-1 actions `AB` and `CD` rather than `A` and `C` because it assumes `num_agents=max(requested_agents)`. This became observable after single-agent nominal names stopped being split into characters. An extractor cannot infer the full joint-action arity reliably from a partial coalition alone. Fix: accept optional `num_agents=` parameter, pass the actual `get_number_of_agents()` from the two legacy NatATL initializer call sites, and add regression cases. The optional parameter preserves existing callers' signatures; **other callers should also provide the full arity** if their coalition may omit agents.

## Remaining concerns — NOT resolved by this patch

### P0 for any claim of a fully complete Recall checker

`Recall/recall_solver.py`, lines 165–194: the default extended generator still returns `Satisfiability=None` after bounded candidate exhaustion. The compositional backend (`recall_compositional.py`, lines 184–250) proves some negatives via reachability and sole minimal profile, but does not decide arbitrary exhausted bounded Recall formulas. The optional `certify_restricted_exhaustion=True` in the lower-level solver is **experimental** and deliberately not enabled by the public API. Do **not** present the whole public Recall engine as two-valued and complete. If the PR promises full model checking, this must be solved or the PR scope reduced to a partial, explicitly conservative implementation.

### P1 — Asymmetric CGS model validity between Memoryless and Recall

Recall's public entrypoint requires a deterministic, total, rectangular CGS (`Recall/natatl_recall.py`, `recall_cgs_semantics.py`). `Memoryless/modal_backend.py`, original lines 85–108, checks only transition matrix dimensions, forbidden wildcards and nonempty successor rows, not deterministic rectangular joint-action semantics. The existing shared `natatl_1agent_4states_standard.txt` is nondeterministic. Decide and document whether VITAMIN is targeting classic deterministic CGS or an explicit nondeterministic generalization. Do not silently claim that both backends validate the same model class.

### P2 — Public parser exposes less syntax than the temporal backend

`model_checker/parsers/formulas/NatATL/parser.py` admits strategic `U/G/X/F`, but no weak-until `W`; the new Recall temporal/product evaluator has `W` support at the AST/backend level. Either expose it in a separate, carefully tested parser change or document it as unsupported by the public textual interface. Do not modify PLY tables casually.

### P2 — Experimental flag and stale comments

`Recall/recall_solver.py` contains `certify_restricted_exhaustion`, which is not used by the public entrypoint; leave off the public API for now, and consider removing it prior to PR if the maintainer wants a minimal supported interface. `recall_compositional.py` still states that the public entrypoint is not changed; `recall_solver.py` states it is not wired to the public entrypoint. These statements are stale: it *is* wired via `natatl_recall.py` -> `recall_compositional.py` -> `recall_solver.py`. Clean this documentation.

### P2 — Performance and missing exhaustive proof

The extended syntax enumeration is combinatorial in bound and has no search budget; long executions at larger bounds should not be misreported as failures. The supplied exact-automata oracle and grammar tests cover finite, bounded cases, not a mechanized general proof of syntax-normal-form completeness and cost preservation.

## What is validated

- User reported 11/11 VITAMIN NatATL integration tests green after updating obsolete expectations.
- User reported 22/22 targeted nominal/Recall tests and 5/5 negative-certificate tests green on their Codespace.
- Locally reproduced both action defects in the original snapshot.
- Tested corrected action extraction, canonicalization, strict incorrect-arity rejection, and Recall nominal one-agent preflight **in isolation**.
- Companion patch `natatl_pr_compatibility_fix.patch` checked with `git apply --check` against the exact uploaded snapshot, applied to a copy, and Python source syntax checked. The archived package omits other VITAMIN dependencies, so a full pytest run is **not possible from this archive**; re-run the tests in Codespaces.

## Cleaning the PR

Do NOT `git add .`. The snapshot contains untracked root scripts (four `natatl_*test.py` and many `test_recall_*.py`), two downloaded `.patch` files, `natatl-pr-tracked.patch`, `natatl-pr-review.tar.gz`, `natatl-pr-status.txt`, and the experimental `RECALL_COMPLETENESS_SCOPE.md`. Do not stage these by default. Preserve them locally as workbench evidence. Keep authoritative regressions inside `model_checker/tests/`.

Keep original `CGS/NATATL/natatl_1agent_4states_standard.txt` unchanged, since NatSL uses it. Include the new deterministic fixture under `model_checker/tests/fixtures/CGS/NATATL/`. Keep `NatATLParser_parsetab.py` out of staging; it is regenerated by PLY.

Suggested targeted checks in Codespaces after applying the patch:

```
git apply --check natatl_pr_compatibility_fix.patch
git apply natatl_pr_compatibility_fix.patch
python -m pytest -q model_checker/tests/unit/parsers/models/test_joint_action_normalization.py model_checker/tests/integration/algorithms/natatl -x
python -m pytest -q model_checker/tests/integration/interface/test_model_checker_api.py -x
git restore -- model_checker/parsers/formulas/NatATL/generated/NatATLParser_parsetab.py
git --no-pager diff --check
```

Before pushing: inspect `git status --short`, `git diff --stat`, and branch ancestry (`git log --oneline origin/main..HEAD` if `origin/main` is the actual target). This is especially relevant because the branch is called `feat/natsl-restricted-1g` and may contain commits from another feature line. Confirm the actual target branch and ensure no NatSL changes enter this PR accidentally.

**Suggested PR framing (if accepting partial Recall):** `Repair NatATL natural-strategy pruning and add conservative automata-based Recall verification` — mention explicitly that general negative Recall decisions are not yet complete. If full two-valued NatATL Recall is a hard requirement, resolve completeness before submitting.
