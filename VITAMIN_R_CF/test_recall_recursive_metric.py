"""Paper Section 6.1 recursive significant-pattern metric regression.

Run at the root of vitamin-model-checker:
    python test_recall_recursive_metric.py
"""
from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import regex_complexity
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import history_guards_full_exact_cost

cases = {
    "T*": 1,
    "(T)*": 1,
    "((T))*": 1,
    "T*.T*": 1,
    "T*.(T)*": 1,
    "T*.T*.p": 1,
    "(T*.T*).p": 1,
    "T*.(T*.p)": 1,
    "T*.T*.p.q": 3,
    "(T*.T*.p).q": 3,
    "T*.(T*.p.q)": 3,
    "T*.T*.[p && !q]": 4,
    "T*.T*.(false)*": 2,
    "T*.(p|q)": 3,
    "T*.(T*|p)": 4,
    "(T*.p)|q": 6,
    "(T*.p)*": 5,
}
for expr, expected in cases.items():
    observed = regex_complexity(expr)
    assert observed == expected, (expr, observed, expected)
print("PASS: recursive significant-pattern metric, grouped and nested prefixes")

# Direct semantics: repeated universal prefixes do not change the language.
base = HistoryRegex("T*.p", {"p", "q"})
repeated = HistoryRegex("T*.T*.p", {"p", "q"})
vals = [set(), {"p"}, {"q"}, {"p", "q"}]
for n in range(5):
    for history in product(vals, repeat=n):
        assert base.matches(history) == repeated.matches(history)
assert base.matches([set()] * 150 + [{"p"}])
assert repeated.matches([set()] * 150 + [{"p"}])
print("PASS: stripping repeated T* preserves matching on histories")

# A cost-preserving NORMAL FORM is present even when a redundant syntax isn't.
all_cost_one = set(history_guards_full_exact_cost(1, ["p", "q"]))
assert "T*" in all_cost_one
assert "T*.p" in all_cost_one
assert "T*.T*.p" not in all_cost_one  # canonical representative suffices
print("PASS: extended generator contains equivalent bound-preserving normal forms")
print("ALL RECURSIVE RECALL METRIC TESTS PASSED!")
