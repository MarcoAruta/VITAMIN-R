"""Run from the repository root: python test_recall_full_strategy_generation.py"""

from itertools import islice

from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import (
    history_guards_full_exact_cost,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_strategy_generation import (
    collective_full_strategies,
    individual_full_exact_cost,
    profile_cost,
    strategy_cost,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_validated_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import (
    check_initial,
)

# Exact-cost individual strategies include EVERY extended guard at cost 1.
base = list(individual_full_exact_cost(1, ["A", "I"], ["p"]))
assert base == [{"condition_action_pairs": [("T*", "IDLE")]}]
guards_1 = tuple(history_guards_full_exact_cost(1, ["p"]))
assert "false" in guards_1 and "T*" in guards_1 and "T*.p" in guards_1
observed_2 = list(individual_full_exact_cost(2, ["A", "I"], ["p"]))
expected_2 = {
    repr({"condition_action_pairs": [(g, a), ("T*", "IDLE")]})
    for g in guards_1 for a in ("A", "IDLE")
}
assert {repr(s) for s in observed_2} == expected_2
assert len(observed_2) == len(expected_2)
assert all(strategy_cost(s) == 2 for s in observed_2)
print("PASS: exact individual costs, extended guards including false and T*")

# An independent structural composition oracle at cost 3: either one
# cost-2 guard, or two DISTINCT cost-1 guards, plus cost-1 fallback.
guards_2 = tuple(history_guards_full_exact_cost(2, ["p"]))
expected_3 = {
    repr({"condition_action_pairs": [(g, a), ("T*", "IDLE")]})
    for g in guards_2 for a in ("A", "IDLE")
}
expected_3.update(
    repr({"condition_action_pairs": [(g, a), (h, b), ("T*", "IDLE")]})
    for g in guards_1 for h in guards_1 if g != h
    for a in ("A", "IDLE") for b in ("A", "IDLE")
)
observed_3 = list(individual_full_exact_cost(3, ["A", "I"], ["p"]))
assert {repr(s) for s in observed_3} == expected_3
assert len(observed_3) == len(expected_3)
assert all(strategy_cost(s) == 3 for s in observed_3)
print("PASS: independent rule-list oracle, exact individual cost 3")

# Additive coalition cost, nonconsecutive agent IDs and lazy prefix.
profiles = list(collective_full_strategies(
    [1, 3], {1: ["A", "IDLE"], 3: ["B", "IDLE"]}, ["p"], 3
))
assert len(profiles) == 1 + 4 * len(guards_1)
assert [profile_cost(p) for p in profiles] == [2] + [3] * (4 * len(guards_1))
assert all(len(p) == 2 for p in profiles)
assert len({repr(p) for p in profiles}) == len(profiles)
assert len(list(islice(collective_full_strategies(
    [1], {1: ["A", "IDLE"]}, ["p"], 7
), 20))) == 20
print("PASS: collective additive costs, coalitions and lazy enumeration")

# A single appropriately guarded action T*.p has cost 1 and can win
# against all choices of an opponent; the unconditional fallback is explicit.
class TinyCGS:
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

candidate = next(
    s for s in individual_full_exact_cost(2, ["A", "IDLE"], ["p", "good"])
    if s["condition_action_pairs"] == [("T*.p", "A"), ("T*", "IDLE")]
)
product = build_validated_recall_product(TinyCGS(), [1], [candidate])
assert check_initial(product, "F", {
    node for node in product.successors if node.state == "goal"
})
assert {joint[1] for node, edges in product.edges.items()
        if node.state == "sp" for _, joint in edges} == {"B", "C"}
print("PASS: extended candidate validated, opponent choices preserved, AF goal")

for bad in [
    lambda: list(individual_full_exact_cost(2, ["A"], ["p"])),
    lambda: list(collective_full_strategies([1, 1], {1: ["IDLE"]}, ["p"], 3)),
    lambda: list(collective_full_strategies([0], {0: ["IDLE"]}, ["p"], 3)),
    lambda: list(collective_full_strategies([1], {1: ["IDLE"]}, ["p"], -1)),
]:
    try:
        bad()
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed generator request was accepted")
print("PASS: malformed inputs rejected")
print("ALL EXTENDED RECALL STRATEGY GENERATION TESTS PASSED!")
