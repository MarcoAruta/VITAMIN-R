"""Exact regular-language equivalence audit for NatATL Recall normal forms.

Run from the root of vitamin-model-checker:
    python test_recall_automata_exact_equivalence.py

Unlike finite-history sampling, the BFS below checks *all finite histories*:
its states are pairs of epsilon-closed NFA subsets.  A reachable pair
with different accepting status is an exact separating history.

This does not prove that the strategy generator enumerates every possible
strategy or that the entire model checker is complete.
"""

from collections import deque
from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import regex_complexity
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import history_guards_full_exact_cost
from test_recall_full_normal_forms_recursive import normalize, regex_trees, render_regex

PROPS = ("p", "q")
ALPHABET = tuple(
    frozenset(p for p, present in zip(PROPS, mask) if present)
    for mask in product((False, True), repeat=len(PROPS))
)


def separating_history(left: str, right: str):
    """Return the shortest distinguishing word, or None iff languages equal.

    Epsilon-closure is already included in HistoryRegex.initial/step.
    BFS explores all reachable deterministic pairs, with no depth cutoff.
    """
    a = HistoryRegex(left, PROPS)
    b = HistoryRegex(right, PROPS)
    start = (a.initial, b.initial)
    seen = {start}
    pending = deque([(start, ())])

    while pending:
        (ma, mb), word = pending.popleft()
        if a.is_accepting(ma) != b.is_accepting(mb):
            return word
        for valuation in ALPHABET:
            nxt = (a.step(ma, valuation), b.step(mb, valuation))
            if nxt not in seen:
                seen.add(nxt)
                pending.append((nxt, word + (valuation,)))
    return None


count = 0
for size in range(1, 5):
    for raw_ast in regex_trees(size):
        original = render_regex(raw_ast)
        normalized, expected_cost = normalize(raw_ast)
        assert regex_complexity(normalized) == expected_cost
        assert normalized in set(history_guards_full_exact_cost(expected_cost, PROPS))
        assert separating_history(original, normalized) is None, (original, normalized)
        count += 1
print(f"PASS: exact language equivalence of all {count} bounded AST normal forms")

special = [
    ("T*.T*.p", "T*.p", 1),
    ("(T*.T*).p", "T*.p", 1),
    ("T*.(T*.p)", "T*.p", 1),
    ("T*.T*", "T*", 1),
    ("T*.T*.p.q", "T*.(p.q)", 3),
    ("(T*.p).q", "T*.(p.q)", 3),
    ("((T)*).(p|q)", "T*.(p|q)", 3),
    ("T*.T*.[p && !q]", "T*.[p && !q]", 4),
    ("T*.T*.(false)*", "T*.(false)*", 2),
]
for original, normalized, expected_cost in special:
    assert regex_complexity(original) == expected_cost, original
    assert regex_complexity(normalized) == expected_cost, normalized
    assert separating_history(original, normalized) is None, (original, normalized)
print("PASS: exact recursive T* and regrouping equivalences, for all history lengths")

negative = [
    ("(T*.p)|q", "T*.(p|q)"),
    ("(T*.p)*", "T*.p*"),
    ("T*.p", "T*.q"),
]
for left, right in negative:
    witness = separating_history(left, right)
    assert witness is not None, (left, right)
    assert HistoryRegex(left, PROPS).matches(witness) != HistoryRegex(right, PROPS).matches(witness)
print("PASS: genuine nonequivalences produce explicit separating histories")
print("ALL RECALL EXACT AUTOMATA EQUIVALENCE TESTS PASSED!")
