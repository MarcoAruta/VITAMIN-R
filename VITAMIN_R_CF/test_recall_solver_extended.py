"""Test extended Recall solver integration; run from VITAMIN repository root.

    python test_recall_solver_extended.py

No changes to the public model-checker entrypoint are made by this test.
"""

from model_checker.algorithms.explicit.NatATL.Recall.recall_solver import (
    solve_bounded_recall,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    validate_recall_profile,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_validated_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import (
    check_initial,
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
original_graph = [list(row) for row in cgs.graph]

# Preserve the default behavior for previous callers and old test files.
old = solve_bounded_recall(cgs, [1], 1, "F", {"goal"})
explicit = solve_bounded_recall(cgs, [1], 1, "F", {"goal"}, generator="canonical")
assert old == explicit, (old, explicit)
assert old["Status"] == "NO_WITNESS_IN_CANONICAL_FRAGMENT"
assert old["Satisfiability"] is None
print("PASS: backwards-compatible canonical default")

# The extended enumeration includes early (T*, A), unlike the canonical
# generator. The CGS offers A and IDLE at BOTH states, making it appropriate.
full = solve_bounded_recall(cgs, [1], 2, "F", {"goal"}, generator="extended")
assert full["Status"] == "WITNESS_FOUND", full
assert full["Satisfiability"] is True, full
assert full["Search Scope"] == "extended_recall_fragment", full
assert full["Full Language Complete"] is False
assert full["Complexity Bound"] == 2, full
witness = full["Winning Strategy per agent"]
assert witness == [{"condition_action_pairs": [
    ("T*", "A"), ("T*", "IDLE")
]}], witness
validate_recall_profile(cgs, [1], witness)
product = build_validated_recall_product(cgs, [1], witness)
assert check_initial(product, "F", {
    node for node in product.successors if node.state == "goal"
})
assert {joint[1] for node, edges in product.edges.items()
        for _, joint in edges} == {"B", "C"}
assert cgs.graph == original_graph
print("PASS: extended guard T* produces validated winning witness; opponent free")

# Canonical generation still works independently and yields a witness.
canonical = solve_bounded_recall(cgs, [1], 2, "F", {"goal"}, generator="canonical")
assert canonical["Satisfiability"] is True, canonical
assert canonical["Search Scope"] == "canonical_recall_fragment"
assert canonical["Winning Strategy per agent"] != witness
print("PASS: both generation modes independently find winning strategies")

# Exhaustion in the larger fragment must never become a proof of FALSE.
exhausted = solve_bounded_recall(
    cgs, [1], 1, "F", {"goal"}, generator="extended"
)
assert exhausted["Satisfiability"] is None, exhausted
assert exhausted["Status"] == "NO_WITNESS_IN_EXTENDED_FRAGMENT", exhausted
assert exhausted["Full Language Complete"] is False
assert exhausted["Candidates Examined"] == 1
print("PASS: extended exhaustion remains Inconclusive")

# All temporal operators still use the same fixed-point checker.
for operator, left, right in [
    ("X", {"goal"}, None),
    ("F", {"goal"}, None),
    ("G", set(cgs.states), None),
    ("U", set(cgs.states), {"goal"}),
    ("W", set(cgs.states), {"goal"}),
]:
    result = solve_bounded_recall(
        cgs, [1], 2, operator, left, right, generator="extended"
    )
    assert result["Satisfiability"] is True, (operator, result)
print("PASS: X/F/G/U/W with extended candidate enumeration")

for bad in ("invalid", "FULL", "", None):
    try:
        solve_bounded_recall(cgs, [1], 2, "F", {"goal"}, generator=bad)
    except ValueError as exc:
        assert "generator" in str(exc)
    else:
        raise AssertionError(f"Invalid generation mode accepted: {bad!r}")
print("PASS: invalid generation modes rejected")
print("ALL EXTENDED RECALL SOLVER INTEGRATION TESTS PASSED!")
