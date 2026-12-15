"""Regression for opt-in, scope-specific negative verdicts in NatATL Recall.

Usage: python test_recall_restricted_certification.py

This DOES NOT certify the full, unrestricted NatATL Recall grammar.
"""

from unittest.mock import patch
from model_checker.algorithms.explicit.NatATL.Recall import recall_solver
from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import InappropriateRecallRule

class CGS:
    states = ["s0", "goal"]
    initial_state = "s0"
    atomic_propositions = ["good"]
    matrix_prop = [[0], [1]]
    graph = [["IDLE|B,IDLE|C", "A|B,A|C"], [0, "IDLE|B,IDLE|C,A|B,A|C"]]
    def get_number_of_agents(self):
        return 2

model=CGS()
# Default behavior stays fully backward-compatible.
old = recall_solver.solve_bounded_recall(model, [1], 1, "F", {"goal"}, generator="extended")
assert old["Satisfiability"] is None and old["Full Language Complete"] is False, old
assert "Restricted Fragment Complete" not in old
print("PASS: legacy extended exhaustion stays Inconclusive by default")

# In restricted-grammar mode, exhausting the finite search proves FALSE for it.
negative = recall_solver.solve_bounded_recall(
    model, [1], 1, "F", {"goal"}, generator="extended",
    certify_restricted_exhaustion=True,
)
assert negative["Satisfiability"] is False, negative
assert negative["Restricted Fragment Complete"] is True
assert negative["Full Language Complete"] is False
assert negative["Candidates Examined"] == 1
print("PASS: opt-in exhaustive negative is scoped to the implemented grammar")

# Existing witness verification remains unchanged.
positive = recall_solver.solve_bounded_recall(
    model, [1], 2, "F", {"goal"}, generator="extended",
    certify_restricted_exhaustion=True,
)
assert positive["Satisfiability"] is True, positive
assert positive["Restricted Fragment Complete"] is True
assert positive["Full Language Complete"] is False
print("PASS: winning strategy still returns positive certificate")

# Invalid fragments cannot claim certification.
for generator in ("canonical",):
    try:
        recall_solver.solve_bounded_recall(
            model, [1], 1, "F", {"goal"}, generator=generator,
            certify_restricted_exhaustion=True,
        )
    except ValueError as exc:
        assert "requires generator='extended'" in str(exc), exc
    else:
        raise AssertionError("Certified an incomplete generator")
for flag in (1, "true", None):
    try:
        recall_solver.solve_bounded_recall(
            model, [1], 1, "F", {"goal"}, generator="extended",
            certify_restricted_exhaustion=flag,
        )
    except ValueError as exc:
        assert "must be a Boolean" in str(exc), exc
    else:
        raise AssertionError("Accepted a nonboolean certification flag")
print("PASS: certification cannot be enabled for canonical or malformed flags")

# No claim is made if any product-stage error occurs before exhaustion.
with patch.object(recall_solver, 'build_validated_recall_product',
                  side_effect=ValueError("deliberate product inconsistency")):
    try:
        recall_solver.solve_bounded_recall(
            model, [1], 1, "F", {"goal"}, generator="extended",
            certify_restricted_exhaustion=True,
        )
    except ValueError as exc:
        assert "deliberate product inconsistency" in str(exc)
    else:
        raise AssertionError("Masked a failing model-checking backend as False")

with patch.object(recall_solver, 'build_validated_recall_product',
                  side_effect=InappropriateRecallRule("inappropriate")):
    allowed_skip = recall_solver.solve_bounded_recall(
        model, [1], 1, "F", {"goal"}, generator="extended",
        certify_restricted_exhaustion=True,
    )
assert allowed_skip["Satisfiability"] is False
assert allowed_skip["Admissible Candidates"] == 0
print("PASS: malformed products propagate; inappropriate profiles are excluded")
print("ALL RESTRICTED RECALL CERTIFICATION TESTS PASSED!")
