"""Regression for NatATL Recall significant-pattern costs and grouping.

Run from the VITAMIN repository root:
    python test_recall_significant_cost_normalization.py
"""

from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import (
    regex_complexity,
    strategy_cost,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import (
    history_guards_full_exact_cost,
)

PROPS = {"p", "q"}
V = [set(), {"p"}, {"q"}, {"p", "q"}]
HISTORIES = [hist for length in range(4) for hist in product(V, repeat=length)]

# Pairs are syntactically different but denote the same history language.
equivalent_groups = (
    ("T*", "(T*)", "(T)*", "((T))*"),
    ("T*.p", "(T*.p)", "((T)*).p", "((T*).p)"),
    ("T*.p.q", "T*.(p.q)", "(T*.p).q", "((T*.p).q)"),
    ("T*.(p|q)", "((T)*).(p|q)"),
    ("T*.p*", "((T)*).(p)*"),
)
expected_costs = (1, 1, 3, 3, 2)
for group, cost in zip(equivalent_groups, expected_costs):
    assert {regex_complexity(g) for g in group} == {cost}, group
    automata = [HistoryRegex(g, PROPS) for g in group]
    for history in HISTORIES:
        assert len({a.matches(history) for a in automata}) == 1, (group, history)
print("PASS: grouping and associativity preserve significant cost and semantics")

# A prefix under an outer union/star does not receive the free-prefix discount.
for guard, cost in (
    ("(T*.p)|q", 6),
    ("((T*.p))|q", 6),
    ("(T*.p)*", 5),
    ("T*.p|q", 6),
    ("T*.(p|q)", 3),
    ("(T*.p).q", 3),
    ("(false)*", 2),
    ("T*.(false)*", 2),
    ("T*.T*", 1),
):
    assert regex_complexity(guard) == cost, (guard, regex_complexity(guard), cost)
print("PASS: free prefix discount applies only in the allowed context")

# A user-supplied rule list must not have its complexity distorted by brackets.
strategy = {"condition_action_pairs": [
    ("((T*.p).q)", "A"),
    ("(T)*", "IDLE"),
]}
# strategy_cost correctly insists on an explicitly canonical final fallback.
try:
    strategy_cost(strategy)
except ValueError:
    pass
else:
    raise AssertionError("Noncanonical final fallback accepted")
strategy["condition_action_pairs"][-1] = ("T*", "IDLE")
assert strategy_cost(strategy) == 4
print("PASS: grouped strategies have the same total cost")

for k in range(1, 5):
    guards = list(history_guards_full_exact_cost(k, sorted(PROPS)))
    assert len(guards) == len(set(guards))
    assert all(regex_complexity(g) == k for g in guards)
    print(f"PASS: extended enumerator remains cost-exact at k={k}")

print("ALL RECALL SIGNIFICANT COST NORMALIZATION TESTS PASSED!")
