"""Checks for recall strategy enumeration; run from the VITAMIN repository root."""
from itertools import islice

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import (
    collective_strategies,
    history_guards_exact_cost,
    individual_exact_cost,
    profile_cost,
    regex_complexity,
    regex_exact_cost,
)

# Significant-pattern complexity differs from literal string length.
assert regex_complexity("T*") == 1
assert regex_complexity("T*.p") == 1
assert regex_complexity("T*.p.q") == 3
assert regex_complexity("T*.[p && !q]") == 4
assert regex_complexity("T*.p*") == 2
assert regex_complexity("T*.(p|q)") == 3
print("PASS: significant recall metric and free T*. prefix")

# Check each canonical enumerated regex against the actual history matcher.
for k in range(1, 5):
    guards = list(history_guards_exact_cost(k, ["p", "q"]))
    assert len(guards) == len(set(guards))
    for guard in guards:
        assert regex_complexity(guard) == k, (k, guard)
        HistoryRegex(guard, {"p", "q"})
    print(f"PASS: valid canonical history guards of cost {k}: {len(guards)}")

assert "(p.q)" in set(regex_exact_cost(3, ["p", "q"]))
assert "T*.(p.q)" in set(history_guards_exact_cost(3, ["p", "q"]))
monitor = HistoryRegex("T*.(p.q)", {"p", "q"})
assert monitor.matches([{"p"}, {"q"}])
assert not monitor.matches([{"q"}, {"q"}])
print("PASS: generated history-sensitive guard distinguishes pasts")

# With a single agent, cost 1 permits ONLY the mandatory IDLE fallback.
base = list(individual_exact_cost(1, ["A", "I"], ["p"]))
assert base == [{"condition_action_pairs": [("T*", "IDLE")]}]

# Exactly cost 2: one cost-1 guard and the cost-1 fallback.
second = list(individual_exact_cost(2, ["A", "I"], ["p"]))
assert len(second) == 8, second  # 4 guards, 2 actions each
assert any(s["condition_action_pairs"] == [
    ("T*.p", "A"), ("T*", "IDLE")
] for s in second)
print("PASS: individual recall strategies, explicit fallback")

# 2 agents: k=2 -> one IDLE/IDLE profile, k=3 adds 16 variants.
actions = {1: ["A", "I"], 2: ["A", "I"]}
profiles = list(collective_strategies([1, 2], actions, ["p"], 3))
assert len(profiles) == 17, len(profiles)
assert [profile_cost(p) for p in profiles] == [2] + [3] * 16
assert len({repr(p) for p in profiles}) == 17
print("PASS: two agents, additive bound, ordered lazy enumeration")

# Nonconsecutive coalition and large bound: only consume the first few.
large = islice(
    collective_strategies([1, 3], {1: ["I", "A"], 3: ["I", "B"]},
                          ["p", "q"], 8),
    30,
)
seen = list(large)
assert len(seen) == 30
assert all(2 <= profile_cost(profile) <= 8 for profile in seen)
assert [profile_cost(p) for p in seen] == sorted(profile_cost(p) for p in seen)

assert list(collective_strategies([1, 2, 3],
    {1: ["I"], 2: ["I"], 3: ["I"]}, ["p"], 2)) == []
print("PASS: nonconsecutive coalition, lazy prefix, k < |A|")

try:
    list(collective_strategies([1], {1: ["A"]}, ["p"], 2))
except ValueError as e:
    assert "IDLE" in str(e)
else:
    raise AssertionError("Missing idle fallback accepted")
print("PASS: missing required IDLE rejected")

# Integration smoke test: a generated recall strategy is accepted by the
# existing CGS x automata product and changes action based on the history.
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_recall_product,
)

class TinyCGS:
    states = ["s0", "s1"]
    initial_state = "s0"
    atomic_propositions = ["p"]
    matrix_prop = [[0], [1]]
    graph = [[0, "IDLE|IDLE"], [0, "A|IDLE,IDLE|IDLE"]]

    def get_number_of_agents(self):
        return 2

profile = next(
    s for s in individual_exact_cost(2, ["A", "I"], ["p"])
    if s["condition_action_pairs"] == [("T*.p", "A"), ("T*", "IDLE")]
)
product = build_recall_product(TinyCGS(), [1], [profile])
choices = {
    state.state: {joint[0] for _, joint in product.edges[state]}
    for state in product.edges
}
assert choices == {"s0": {"IDLE"}, "s1": {"A"}}, choices
print("PASS: generated strategy accepted by recall product")
print("ALL RECALL LAZY GENERATION TESTS PASSED!")
