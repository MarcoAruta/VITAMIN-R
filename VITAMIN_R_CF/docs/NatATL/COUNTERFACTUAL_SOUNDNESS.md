# Failure reuse: scope, arguments and implementation map

This document states the **new optimization arguments**, relative to the
uploaded bounded generators, grammar, costs, admissibility checks, CGS semantics
and temporal evaluators. It is not a mechanized proof of the whole inherited
checker. See `SEMANTIC_CONTRACT.md`, `RECALL_COMPLETENESS.md` and
`REVIEW_RESOLUTION.md` for the inherited contracts.

## Fixed context and outcomes

Fix a validated finite deterministic, total, rectangular CGS M, a coalition A,
an initial state q and a single temporal objective X L, F L, G L, L U R, or L W R.
L and R are exact sets of original CGS states, evaluated compositionally before
this modal search. W is an evaluator-level operator; the public text parser
retains the uploaded X,F,G,U fragment. An admissible collective policy sigma
fixes coalition actions but retains **every** opponent response. Temporal
checking is universal over those outcomes. Candidate syntax, collective cost
and first-match behavior are unchanged by this patch.

Memoryless default appropriateness is effective first-match; global checking is
an explicit option inherited from the source. Recall always checks every rule
globally, on legal histories, and has the mandatory (T*, IDLE) fallback. The
memoryless fallback permits any enabled action. Do not identify these search
spaces merely because their numerical bounds agree.

## 1. Reusing a finite bad execution

A failed, admissible fixed policy yields a finite state word for X/G, finite U
failure, or finite W failure. The extractor verifies that the word actually
refutes the objective and each edge belongs to the losing reduced graph or
product. A later policy tau is rejected only after replay shows that the same
word is an outcome prefix of tau. The word's state labels still violate the
fixed objective, so a universal temporal objective cannot hold under tau.
An invalid policy or construction error is not a temporal certificate.

## 2. Reusing an infinite bad execution with recall

F and infinite U failures yield a lasso in the finite **CGS x all guard monitors**
product. Projecting the lasso onto original states defines one ultimately
periodic word w; this projection does not equate the old and new memories.
Replay initializes tau's monitor vector using the initial state's valuation,
then advances all monitors along w and checks action compatibility at every
edge. Only a repetition of `(word_position, complete_new_monitor_vector)`
certifies infinite replay. From that repeated configuration, determinism of
monitor updates and first-match action selection repeats every later check.
Thus w is an infinite outcome under tau and still violates the objective.
A cycle in the CGS alone is insufficient: tau may exit after several turns.
`test_recall_lasso_replay_detects_late_memory_exit` covers this failure mode. Replay resource exhaustion returns None
and falls back to ordinary verification; it never becomes a rejection.

## 3. Sound pruning of uncompleted coalition profiles

The prefix hook fixes **complete** strategies only for B, a proper subset of A.
It does not act on an incomplete individual rule list or regex. For a stored
bad word and each required edge s -> t, the implementation establishes

    for every enabled action tuple u of A \ B,
    there exists an enabled opponent tuple v,
    delta(s, action_B(history), u, v) = t.

Rectangular total joint-action tables are essential here. Coverage is checked
by projecting edge-compatible joint actions onto all unassigned coalition
components, not by letting the opponents choose those components. Consequently,
whatever admissible complete policies the remaining agents will receive, the
opponents can preserve the bad word. In recall replay, the assigned agents'
monitor vector plus word phase must repeat; unassigned agents may have arbitrary
history-sensitive behavior because coverage is universal over their actions at
every visit. All admissible completions therefore lose at q.

A memoryless all-state search prunes only when a certificate refutes **every
still-required initial state**, not merely one state. Recall's prefix hooks are
scoped to the current single-state modal search. No strategy subfamily that
could establish an unresolved required state is removed by a one-state failure.
The generator still explores every non-rejected completion in its original
cost order. Prefix rejection reduces the number of *complete candidates
emitted*, unlike only filtering already-emitted profiles.

## 4. Cache keys

For memoryless, within one fixed modal context, the cache key is the exact
successor relation in the fixed original-state order; values are full temporal
truth sets. Labels and objective are fixed by the cache's scope.

For recall, the reachable product is partition-refined to strong bisimulation,
with original CGS state identity as the initial color. The canonical tuple key
preserves the pointed quotient's original-state labels and successor classes.
Strong bisimulation preserves X,F,G,U,W over the fixed original-state operands.
Only exact tuple equality reuses a verdict; no lossy graph hash, same-size
heuristic or CGS-only projection is used. The quotient is computed **after**
product construction. Cache hits save temporal checking, not product building.
Certificate stores and result caches are local to a fixed modal query and
starting-state scope, so they cannot contaminate other nested objectives.
Bounded storage/eviction only discards optimization opportunities.

## 5. Consequences and qualifications

If the inherited generator/checker decides the supported bounded grammar
correctly, these filters preserve its successful exhaustive True/False verdicts:
accepted witnesses are checked as before; rejected profiles or entire prefix
subfamilies have a preserved bad outcome; cache results are equivalent for the
fixed objective. Resource exhaustion is UNKNOWN, not exhaustive negative
information. The optional perfect-information ATL prefilter is only an upper
bound: ATL-negative implies bounded-NatATL-negative; ATL-positive is not a
NatATL witness. Nested operands are evaluated exactly before this filter.

This does not prove completeness for alternative guard syntax, alternate cost
metrics, imperfect-information semantics, nonrectangular CGSs, or unrestricted
recall. It does not prove that the filters are faster: replay, appropriateness
and quotient construction have measurable overhead. It does not eliminate
syntax-generation blow-up. In particular, one-agent cases cannot benefit from
coalition-prefix pruning, and guard generation may still exhaust resources
before enough failing profiles have been learned.

## Module map and validation

- `search_control.py`: options, counters, resource limits, ATL upper bound.
- `counterfactual.py`: certificates, replays, coverage, quotient, scoped stores.
- `Memoryless/modal_backend.py`: complete-policy and partial-profile hooks.
- `Recall/recall_solver.py`: validated replay, product cache and prefix hooks.
- `optimized.py` and `model_checker/natatl_cli.py`: opt-in API and CLI.
- `tests/unit/algorithms/natatl/test_counterfactual.py`: exact small-graph
  certificate oracles; delayed recall escape; universal completion coverage;
  seeded differential cases; nested/U scope; cache hits; prefix generation
  reduction; budget and malformed-model behavior.

Experimental validation and unit tests corroborate these arguments but do not
constitute a machine-checked, unbounded proof of the entire implementation.
