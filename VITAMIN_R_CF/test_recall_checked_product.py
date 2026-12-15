"""Smoke regression for globally validated recall products."""
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_recall_product,
    build_validated_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    InappropriateRecallRule,
)

class TinyCGS:
    states = ["s0", "s1"]
    initial_state = "s0"
    atomic_propositions = ["p"]
    matrix_prop = [[0], [1]]
    graph = [["IDLE|B", "IDLE|B"], [0, "IDLE|B,A|B"]]
    def get_number_of_agents(self):
        return 2

cgs = TinyCGS()
original = [r[:] for r in cgs.graph]
valid = {"condition_action_pairs": [("T*.p", "A"), ("T*", "IDLE")]}
product = build_validated_recall_product(cgs, [1], [valid])
assert {node.state for node in product.successors} == {"s0", "s1"}
for node, edges in product.edges.items():
    choice = {joint[0] for _, joint in edges}
    assert choice == ({"A"} if node.state == "s1" else {"IDLE"}), (node, choice)
assert cgs.graph == original
print("PASS: appropriate recall strategy checked and product built")

bad = {"condition_action_pairs": [("T*", "A"), ("T*", "IDLE")]}
# The legacy low-level product can execute this by skipping unavailable A.
unchecked = build_recall_product(cgs, [1], [bad])
assert unchecked.initial in unchecked.edges
try:
    build_validated_recall_product(cgs, [1], [bad])
except InappropriateRecallRule:
    pass
else:
    raise AssertionError("Globally inappropriate rule accepted")
print("PASS: inappropriate candidate rejected before product exploration")

class DisconnectedCGS(TinyCGS):
    graph = [["IDLE|B", 0], [0, "A|B"]]

isolated = DisconnectedCGS()
assert len(build_recall_product(isolated, [1], [{"condition_action_pairs": [("T*", "IDLE")]}]).successors) == 1
try:
    build_validated_recall_product(
        isolated, [1], [{"condition_action_pairs": [("T*", "IDLE")]}],
    )
except InappropriateRecallRule as exc:
    assert "s1" in str(exc)
else:
    raise AssertionError("Unreachable state's incompatible fallback accepted")
print("PASS: global validation also checks disconnected states")
print("ALL VALIDATED RECALL PRODUCT TESTS PASSED!")
