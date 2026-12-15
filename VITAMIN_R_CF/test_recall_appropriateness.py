"""Run: python test_recall_appropriateness.py from VITAMIN repository root."""

from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    InappropriateRecallRule,
    validate_recall_profile,
)


class TinyCGS:
    states = ["s0", "s1"]
    initial_state = "s0"
    atomic_propositions = ["p"]
    matrix_prop = [[0], [1]]
    graph = [
        ["IDLE|B", "IDLE|B"],
        [0, "IDLE|B,A|B"],
    ]

    def get_number_of_agents(self):
        return 2


# An action can be enabled somewhere, yet inappropriate for a guard.
bad = {"condition_action_pairs": [("T*.p", "FLY"), ("T*", "IDLE")]}
try:
    validate_recall_profile(TinyCGS(), [1], [bad])
except InappropriateRecallRule as error:
    assert "s1" in str(error), str(error)
else:
    raise AssertionError("A matching guard with disabled action was accepted")
print("PASS: disabled action rejected on a matching history")

# Availability is checked even for states not reachable from cgs.initial.
class UnreachableCGS(TinyCGS):
    graph = [["IDLE|B", 0], [0, "A|B"]]

try:
    validate_recall_profile(
        UnreachableCGS(), [1],
        [{"condition_action_pairs": [("T*", "IDLE")]}],
    )
except InappropriateRecallRule as error:
    assert "s1" in str(error), str(error)
else:
    raise AssertionError("Unavailable fallback in disconnected state accepted")
print("PASS: global validity checks all starting states")

# The guard p is safe for action A when A is available at every p-state.
valid = {"condition_action_pairs": [("T*.p", "A"), ("T*", "IDLE")]}
validate_recall_profile(TinyCGS(), [1], [valid])
print("PASS: appropriate history guard accepted")

# Two histories can reach the same state with distinct guard memories.
# A is enabled in the shared state, and IDLE is enabled everywhere.
class HistoryCGS:
    states = ["s0", "sp", "sn", "sj"]
    initial_state = "s0"
    atomic_propositions = ["p", "q"]
    matrix_prop = [[0, 0], [1, 0], [0, 0], [0, 1]]
    graph = [
        [0, "IDLE|B", "IDLE|C", 0],
        [0, 0, 0, "IDLE|B"],
        [0, 0, 0, "IDLE|C"],
        [0, 0, 0, "A|B,IDLE|B"],
    ]

    def get_number_of_agents(self):
        return 2

validate_recall_profile(
    HistoryCGS(), [1],
    [{"condition_action_pairs": [("T*.p.q", "A"), ("T*", "IDLE")]}],
)
print("PASS: recall guard appropriate on branching histories")

# The rule and fallback must be appropriate for each coalition member.
try:
    validate_recall_profile(
        TinyCGS(), [2],
        [{"condition_action_pairs": [("T*", "IDLE")]}],
    )
except InappropriateRecallRule:
    pass
else:
    raise AssertionError("Incorrectly accepted unavailable agent-2 IDLE")
print("PASS: full joint-action indices used for second agent")

# No action may be 'rescued' by a later rule if the earlier guarded pair
# is globally inappropriate, even if some executions avoid its guard.
try:
    validate_recall_profile(
        TinyCGS(), [1],
        [{"condition_action_pairs": [("T*", "A"), ("T*", "IDLE")]}],
    )
except InappropriateRecallRule:
    pass
else:
    raise AssertionError("Globally inappropriate rule accepted")
print("PASS: profile-wide appropriateness, not just selected action")
print("ALL RECALL APPROPRIATENESS TESTS PASSED!")
