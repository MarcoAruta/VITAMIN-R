"""Regression: NatATL Recall must never silently discard product failures.

Run from the VITAMIN repository root:
    python test_recall_no_silent_pruning.py

Requires recall_cgs_semantics preflight to be installed in recall_solver.py.
"""

from unittest.mock import patch

from model_checker.algorithms.explicit.NatATL.Recall import recall_solver
from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    InappropriateRecallRule,
)


class ValidCGS:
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


model = ValidCGS()

# A valid rectangular CGS and a real witness still work.
result = recall_solver.solve_bounded_recall(
    model, [1], 2, "F", {"goal"}, generator="extended"
)
assert result["Satisfiability"] is True, result
print("PASS: normal valid-CGS witness remains accepted")

# No candidate at the chosen bound is a genuine inconclusive search result.
result = recall_solver.solve_bounded_recall(
    model, [1], 1, "F", {"goal"}, generator="extended"
)
assert result["Satisfiability"] is None, result
print("PASS: actual search exhaustion remains Inconclusive")

# Only explicit strategy-appropriateness failures may be discarded.
with patch.object(
    recall_solver,
    "build_validated_recall_product",
    side_effect=InappropriateRecallRule("globally inappropriate rule"),
):
    result = recall_solver.solve_bounded_recall(
        model, [1], 1, "F", {"goal"}, generator="extended"
    )
assert result["Satisfiability"] is None, result
assert result["Candidates Examined"] == 1, result
assert result["Admissible Candidates"] == 0, result
print("PASS: explicit InappropriateRecallRule is still skipped")

# An unexpected error at the product stage must propagate: after preflight,
# a legal coalition profile is never missing from a rectangular CGS.
message = "Selected coalition action ('IDLE',) not enabled at reachable product state 's0'"
with patch.object(
    recall_solver,
    "build_validated_recall_product",
    side_effect=ValueError(message),
):
    try:
        recall_solver.solve_bounded_recall(
            model, [1], 1, "F", {"goal"}, generator="extended"
        )
    except ValueError as exc:
        assert str(exc) == message, exc
    else:
        raise AssertionError(
            "Recall silently discarded a product inconsistency instead of raising"
        )
print("PASS: unexpected product failures cannot silently eliminate candidates")

print("ALL RECALL NO-SILENT-PRUNING TESTS PASSED!")
