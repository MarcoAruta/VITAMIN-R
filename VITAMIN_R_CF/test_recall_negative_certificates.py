"""NatATL Recall: exact negative certificates without changing generator completeness.

Run from VITAMIN repository root:
    python test_recall_negative_certificates.py

This test uses only the public compositional AST evaluator; the official
pytest test_critical_scenarios.py independently exercises the disk/PLY path.
"""
from model_checker.algorithms.explicit.NatATL.Recall.recall_compositional import (
    check_compositional_recall_ast,
)


class LinearChain:
    states = ["s0", "s1", "s2", "s3"]
    initial_state = "s0"
    atomic_propositions = ["processing", "goal"]
    matrix_prop = [[1, 0], [1, 0], [1, 0], [0, 1]]
    graph = [
        ["I", "a", 0, 0],
        [0, "I", "a", 0],
        [0, 0, "I", "a"],
        [0, 0, 0, "I"],
    ]

    def get_number_of_agents(self):
        return 1


class UnreachableGoal:
    states = ["s0", "s1", "s2"]
    initial_state = "s0"
    atomic_propositions = ["processing", "goal"]
    matrix_prop = [[0, 0], [0, 0], [0, 1]]
    graph = [
        [0, "I", 0],
        [0, "I", 0],
        [0, 0, "I"],
    ]

    def get_number_of_agents(self):
        return 1


chain = LinearChain()
minimum = check_compositional_recall_ast(
    chain, ("<{1},1>F", "goal"), generator="extended"
)
assert minimum["Satisfiability"] is False, minimum
assert minimum["Complexity Bound"] == 1, minimum
assert minimum["Negative Certificate"] == "ONLY_MINIMAL_PROFILE_LOSES", minimum
print("PASS: bound 1 loses on the self-looping IDLE profile")

# The chain is a genuine strategy-complexity example, not a path-length cap:
# T*.processing -> a, followed by T* -> IDLE, succeeds at total cost 2.
higher = check_compositional_recall_ast(
    chain, ("<{1},2>F", "goal"), generator="extended"
)
assert higher["Satisfiability"] is True, higher
assert higher["Complexity Bound"] == 2, higher
print("PASS: bound 2 reaches a goal three transitions away")

unreachable = UnreachableGoal()
for cost in (1, 4):
    negative = check_compositional_recall_ast(
        unreachable, (f"<{{1}},{cost}>F", "goal"), generator="extended"
    )
    assert negative["Satisfiability"] is False, negative
    assert negative["Negative Certificate"] == "GOAL_UNREACHABLE_IN_CGS", negative
print("PASS: CGS-level unreachability proves False irrespective of bound")

negation = check_compositional_recall_ast(
    chain, ("!", ("<{1},1>F", "goal")), generator="extended"
)
assert negation["Satisfiability"] is True, negation
print("PASS: genuinely certified False can be safely negated")

# A positive outer modal that depends on independently checked inner ability.
nested = check_compositional_recall_ast(
    chain, ("<{1},1>X", ("<{1},2>F", "goal")), generator="extended"
)
assert nested["Satisfiability"] is True, nested
print("PASS: nested NatATL modalities remain compositional")

print("ALL RECALL NEGATIVE CERTIFICATE TESTS PASSED!")
