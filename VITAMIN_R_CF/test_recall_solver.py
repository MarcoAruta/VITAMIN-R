"""Run: python test_recall_solver.py from the VITAMIN repository root."""

from model_checker.algorithms.explicit.NatATL.Recall.recall_appropriateness import (
    validate_recall_profile,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_solver import (
    solve_bounded_recall,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_validated_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import (
    check_initial,
)


class GoalCGS:
    states = ["s0", "sp", "goal"]
    initial_state = "s0"
    atomic_propositions = ["p", "good"]
    matrix_prop = [[0, 0], [1, 0], [0, 1]]
    graph = [
        [0, "IDLE|B,IDLE|C", 0],
        [0, "IDLE|B,IDLE|C", "A|B,A|C"],
        [0, 0, "IDLE|B,IDLE|C"],
    ]

    def get_number_of_agents(self):
        return 2


cgs = GoalCGS()
old_graph = [row[:] for row in cgs.graph]

# k=1 has only the fallback (T*, IDLE). It cannot force 'goal' from sp.
small = solve_bounded_recall(cgs, [1], 1, "F", {"goal"})
assert small["Satisfiability"] is None, small
assert small["Status"] == "NO_WITNESS_IN_CANONICAL_FRAGMENT"
assert small["Candidates Examined"] == 1
print("PASS: k=1 exhausted; no false claim about full NatATL")

# k=2 admits (T*.p,A) followed by (T*,IDLE).
result = solve_bounded_recall(cgs, [1], 2, "F", {"goal"})
assert result["Satisfiability"] is True, result
assert result["Complexity Bound"] == 2
witness = result["Winning Strategy per agent"]
assert len(witness) == 1
validate_recall_profile(cgs, [1], witness)
product = build_validated_recall_product(cgs, [1], witness)
assert check_initial(
    product, "F", {node for node in product.successors if node.state == "goal"}
)
assert {joint[0] for node, edges in product.edges.items()
        if node.state == "sp" for _, joint in edges} == {"A"}
assert {joint[1] for node, edges in product.edges.items()
        if node.state == "sp" for _, joint in edges} == {"B", "C"}
assert cgs.graph == old_graph
print("PASS: winning k=2 strategy globally appropriate; opponent free")

# Operators run with identical fixed-point machinery.
assert solve_bounded_recall(cgs, [1], 1, "X", {"sp"})["Satisfiability"] is True
assert solve_bounded_recall(cgs, [1], 1, "G", set(cgs.states))["Satisfiability"] is True
assert solve_bounded_recall(cgs, [1], 2, "U", set(cgs.states), {"goal"})["Satisfiability"] is True
assert solve_bounded_recall(cgs, [1], 1, "W", set(cgs.states), set())["Satisfiability"] is True
assert solve_bounded_recall(cgs, [1], 1, "U", set(cgs.states), set())["Satisfiability"] is None
print("PASS: X/F/G/U/W handled by the same backend")

# If an opponent can block progress, no winning strategy should be claimed.
class BlockedCGS(GoalCGS):
    graph = [
        [0, "IDLE|B,IDLE|C", 0],
        [0, "IDLE|B,IDLE|C,A|C", "A|B"],
        [0, 0, "IDLE|B,IDLE|C"],
    ]

# Agent 1 choosing A still leaves the opponent's C response looping at sp.
blocked = solve_bounded_recall(BlockedCGS(), [1], 2, "F", {"goal"})
assert blocked["Satisfiability"] is None, blocked
print("PASS: incomplete adversarial progress is never accepted as success")

# Input errors must not be silently converted to a negative verdict.
for call in [
    lambda: solve_bounded_recall(cgs, [3], 2, "F", {"goal"}),
    lambda: solve_bounded_recall(cgs, [1], 2, "U", {"sp"}),
    lambda: solve_bounded_recall(cgs, [1], 2, "Z", {"goal"}),
    lambda: solve_bounded_recall(cgs, [1], 2, "F", {"unknown"}),
]:
    try:
        call()
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed input was silently accepted")
print("PASS: malformed model-checking requests rejected")
print("ALL RECALL SOLVER TESTS PASSED!")
