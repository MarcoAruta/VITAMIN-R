"""End-to-end optional extended generation within the Recall compositional checker.

Run from VITAMIN repository root:
    python test_recall_compositional_extended.py
"""

from model_checker.algorithms.explicit.NatATL.Recall.recall_compositional import (
    check_compositional_recall,
    check_compositional_recall_ast,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    validate_recall_profile,
)


class ChoiceCGS:
    states = ["s0", "goal"]
    initial_state = "s0"
    atomic_propositions = ["good"]
    matrix_prop = [[0], [1]]
    graph = [
        ["IDLE|B,IDLE|C", "A|B,A|C"],
        [0, "IDLE|B,IDLE|C,A|B,A|C"],
    ]

    def get_number_of_agents(self):
        return 2


cgs = ChoiceCGS()
original = [list(row) for row in cgs.graph]
modal = ("<{1},2>F", "good")

# The original interface must stay unchanged for all existing callers.
legacy = check_compositional_recall_ast(cgs, modal)
canonical = check_compositional_recall_ast(cgs, modal, generator="canonical")
assert legacy == canonical, (legacy, canonical)
assert canonical["Satisfiability"] is True
assert canonical["Search Scope"] == "canonical_recall_fragment"
print("PASS: canonical default remains backward-compatible")

extended = check_compositional_recall_ast(cgs, modal, generator="extended")
assert extended["Satisfiability"] is True, extended
assert extended["Search Scope"] == "extended_recall_fragment", extended
assert extended["Full Language Complete"] is False
assert extended["Complexity Bound"] == 2
witness = extended["Winning Strategy per agent"]
assert witness == [{"condition_action_pairs": [("T*", "A"), ("T*", "IDLE")]}], witness
validate_recall_profile(cgs, [1], witness)
assert witness != canonical["Winning Strategy per agent"]
print("PASS: extended generator supplies a globally appropriate modal witness")

# Each nested strategic subformula runs its own search. An outer modality of
# complexity 1 can certify X(inner) because the inner objective is already true.
nested = ("<{1},1>X", modal)
result = check_compositional_recall_ast(cgs, nested, generator="extended")
assert result["Satisfiability"] is True, result
assert result["Search Scope"] == "extended_recall_fragment"
print("PASS: extended generator propagated through nested modalities")

# No winning strategy at bound 1 from s0: exhaustion cannot establish False.
unknown = ("<{1},1>F", "good")
assert check_compositional_recall_ast(cgs, unknown, generator="extended")["Satisfiability"] is None
assert check_compositional_recall_ast(cgs, ("!", unknown), generator="extended")["Satisfiability"] is None
assert check_compositional_recall_ast(cgs, ("&&", unknown, "false"), generator="extended")["Satisfiability"] is False
print("PASS: three-valued negation and conjunction remain sound")

# The native textual parser must forward the generation mode as well.
parsed = check_compositional_recall(cgs, "<{1},2> F good", generator="extended")
assert parsed["Satisfiability"] is True, parsed
assert parsed["Search Scope"] == "extended_recall_fragment"
parsed_nested = check_compositional_recall(cgs, "<{1},1> X (<{1},2> F good)", generator="extended")
assert parsed_nested["Satisfiability"] is True, parsed_nested
print("PASS: textual parser propagates extended mode, also when nested")

for bad in ("", "full", None, 0):
    for run in (
        lambda: check_compositional_recall_ast(cgs, "good", generator=bad),
        lambda: check_compositional_recall(cgs, "<{1},2> F good", generator=bad),
    ):
        try:
            run()
        except ValueError as exc:
            assert "generator" in str(exc).lower(), (bad, exc)
        else:
            raise AssertionError(f"Invalid generator accepted: {bad!r}")
assert cgs.graph == original
print("PASS: invalid modes rejected; original CGS unchanged")
print("ALL EXTENDED RECALL COMPOSITIONAL TESTS PASSED!")
