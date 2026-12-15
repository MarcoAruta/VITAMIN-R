# NatATL Recall: conditional completeness of the bounded enumerator

**Status:** mathematical argument for the *explicitly defined implemented grammar*, not a mechanized proof and not a claim about every syntax permitted by the 2019 paper or VITAMIN's public parser.

**Source semantics:** Jamroga, Malvone, Murano, *Natural Strategic Ability*, Artificial Intelligence 277 (2019), Section 6.1–6.2, DOI 10.1016/j.artint.2019.103170.

## Statement

Let `Prop` be the finite set of atomic propositions of a fully observable, finite, deterministic, total CGS with rectangular (complete) joint-action tables. Fix a nonempty coalition `A`, bound `k`, and a temporal goal `X S`, `F S`, `G S`, `S U T`, or `S W T`, where the operands are **already correctly computed sets of original CGS states**.

The *supported* recall alphabet has Boolean syntax

```
b ::= T | false | p | !b | (b && b) | (b || b)
```

and regular syntax

```
r ::= b | (r.r) | (r|r) | (r)*
```

with parentheses/brackets serving only as grouping; no primitive epsilon or empty-language constants, complement-of-regex constructor, other primitive Boolean connectives, or non-rectangular CGS action semantics are assumed. A strategy for each coalition agent is a finite, ordered, globally appropriate rule list ending in `(T*, IDLE)`. The cost is the sum of rule guard costs: `||T*|| = 1`, `||T*.r|| = ||r||` recursively, and otherwise the raw number of Boolean/regular operators and atoms, ignoring grouping.

**Claim (conditional):** Assuming correct NFA monitoring, product construction, appropriateness validation, and universal temporal fixpoint checking, `collective_full_strategies(..., k)` followed by the validated-product model checker yields a witness iff the supported fragment admits a globally appropriate winning profile of cost at most `k`. Consequently, *successful full exhaustion* justifies `False` **for this specified fragment only**.

## Argument

1. **Raw grammar enumeration.** Induction on raw syntax-tree size `n` shows that `boolean_exact_size(n)` emits every Boolean AST of raw size `n`; the induction cases are atomic formulas, unary `!`, binary `&&` and `||`. Induction on regex raw size likewise covers each atomic test, unary Kleene star, binary concat and binary union. All positive integer partitions of `n-1` are visited. The renderer may choose fixed parentheses, which do not affect language or cost.

2. **Significant-cost normalization.** At regex top-level, flatten concatenations using associativity. If the result starts with `m >= 1` consecutive `T*` factors, replace these by a single `T*` (`(T*)^m` has the same language as `T*`). With a remaining suffix `s`, the representation `T*.s` has cost `|s|` (assuming `s` has no leading `T*` factor); if there is no suffix, use `T*` of cost 1. These are emitted at the normalized cost because the raw suffix is enumerated at its exact size and `history_guards_full_exact_cost` explicitly prefixes it with `T*`. An unprefixed top-level regex not starting with `T*` has significant cost equal to raw size and is emitted by the raw-size case. Suppression of unnormalized leading-prefix variants cannot remove all equivalent representatives. This is a structural argument, not merely a bounded numerical test.

3. **Individual strategies.** Normalize each guard in an appropriate rule list. Equality of guard languages preserves match sets over all histories, hence action choice, global appropriateness, and all paths. If two resulting guards are textually identical, the later rule is unreachable under first-match semantics and can be omitted without raising total cost. Each surviving rule costs at least 1, so every candidate has a finite list of at most `k-1` nonfallback rules. `individual_full_exact_cost` visits all ordered lists of pairwise distinct generated guards, all relevant actions, all positive partitions of each exact strategy cost and the mandatory cost-1 fallback.

4. **Collective profiles.** Additivity of coalition cost and enumeration of all positive partitions between agents ensure that every normalized individual profile of total cost at most `k` appears.

5. **Checking a fixed profile.** Each regular guard is recognized by a finite NFA; the product of all monitor states with finite CGS states is finite. Global rule appropriateness is checked before constructing the reachable product. The total, deterministic CGS preflight means every individually legal coalition joint action has an outcome for all opponent actions. The product keeps all of them. Standard universal fixpoints on this total product decide X/F/G/U/W objectives without a history-depth cutoff. If product checking fails unexpectedly, propagate the error instead of discarding a candidate.

The implication from a reported witness to existence of a winning strategy depends on the soundness of these components. Conversely, the structural enumeration plus exact product checking establishes absence of a witness after exhaustively processing the **declared fragment**, subject to these implementation assumptions.

## Crucial exclusions

- No result here extends to an unrestricted choice of Boolean connectives with their own token-cost conventions, primitive epsilon/empty-regex atoms, complement-of-regex constructs, action wildcards, non-deterministic/missing joint actions, or unmodeled syntax from `Reg(B(Prop))`.
- No claim for arbitrary, unresolved, or unknown nested state-formula operands; `solve_bounded_recall` receives already-evaluated state sets. The public compositional evaluator is not switched to two-valued negatives.
- The positive/negative restricted verdict is not a mechanized proof in Lean. Existing bounded exact-language equivalence tests cover concrete normal forms but do not independently establish the above induction for all sizes.
- The default solver continues to report `Inconclusive` on exhausted search. Opt-in `certify_restricted_exhaustion=True` is valid only with `generator='extended'` and explicitly marks `Full Language Complete=False`.
