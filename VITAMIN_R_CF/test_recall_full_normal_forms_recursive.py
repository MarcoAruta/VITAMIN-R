"""NatATL Recall: independent bounded normal-form coverage audit.

Run from VITAMIN repository root:
    python test_recall_full_normal_forms.py

Tests raw Reg(B(Prop)) syntax ASTs independently of the production generator,
including recursive discounts for repeated initial T* factors.
For every enumerated raw AST, constructs a cost-nonincreasing normalized
representative and checks that the full guard enumerator actually emits it.
Verifies language equivalence by a separate interval-based regex interpreter,
not by comparing two calls to HistoryRegex.

This is bounded testing, NOT a formal unbounded completeness theorem.
"""
from functools import lru_cache
from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import (
    history_guards_full_exact_cost,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import (
    regex_complexity,
)

PROPS = ("p", "q")
ATOMS = ("T", "false", *PROPS)


@lru_cache(None)
def boolean_trees(n):
    if n < 1:
        return ()
    if n == 1:
        return tuple(("atom", a) for a in ATOMS)
    result = [("not", a) for a in boolean_trees(n - 1)]
    for left in range(1, n - 1):
        right = n - left - 1
        result.extend(
            (op, a, b)
            for a, b in product(boolean_trees(left), boolean_trees(right))
            for op in ("and", "or")
        )
    return tuple(result)


@lru_cache(None)
def regex_trees(n):
    if n < 1:
        return ()
    if n == 1:
        return tuple(("letter", a) for a in ATOMS)
    result = [("bool", a) for a in boolean_trees(n)]
    result.extend(("star", a) for a in regex_trees(n - 1))
    for left in range(1, n - 1):
        right = n - left - 1
        result.extend(
            (op, a, b)
            for a, b in product(regex_trees(left), regex_trees(right))
            for op in ("concat", "union")
        )
    return tuple(result)


def render_bool(tree):
    if tree[0] == "atom":
        return tree[1]
    if tree[0] == "not":
        return "!(" + render_bool(tree[1]) + ")"
    op = " && " if tree[0] == "and" else " || "
    return "(" + render_bool(tree[1]) + op + render_bool(tree[2]) + ")"


def render_regex(tree):
    kind = tree[0]
    if kind == "letter":
        return tree[1]
    if kind == "bool":
        return "[" + render_bool(tree[1]) + "]"
    if kind == "star":
        return ("T*" if tree[1] == ("letter", "T")
                else "(" + render_regex(tree[1]) + ")*")
    sign = "." if kind == "concat" else "|"
    return "(" + render_regex(tree[1]) + sign + render_regex(tree[2]) + ")"


def flatten_concat(tree):
    if tree[0] == "concat":
        return flatten_concat(tree[1]) + flatten_concat(tree[2])
    return [tree]


def attach_concat(factors):
    assert factors
    result = factors[-1]
    for factor in reversed(factors[:-1]):
        result = ("concat", factor, result)
    return result


def normalize(tree):
    """An AST-level, recursively prefix-normalized representative.

    Concatenation is associative, and every consecutive outermost T* factor
    is semantically redundant. Keeping exactly one T* factor preserves the
    language and never raises significant-pattern cost.
    """
    star_true = ("star", ("letter", "T"))
    if tree == star_true:
        return "T*", 1
    if tree[0] == "concat":
        fs = flatten_concat(tree)
        n = 0
        while n < len(fs) and fs[n] == star_true:
            n += 1
        if n == len(fs) and n > 0:
            return "T*", 1
        if n > 0:
            suffix = attach_concat(fs[n:])
            return "T*." + render_regex(suffix), raw_size(suffix)
    return render_regex(tree), raw_size(tree)


def raw_size(tree):
    if tree[0] in ("letter", "bool"):
        return 1 if tree[0] == "letter" else boolean_size(tree[1])
    if tree[0] == "star":
        return raw_size(tree[1]) + 1
    return raw_size(tree[1]) + raw_size(tree[2]) + 1


def boolean_size(tree):
    if tree[0] == "atom":
        return 1
    if tree[0] == "not":
        return boolean_size(tree[1]) + 1
    return boolean_size(tree[1]) + boolean_size(tree[2]) + 1


def eval_bool(tree, labels):
    if tree[0] == "atom":
        return tree[1] == "T" or (tree[1] != "false" and tree[1] in labels)
    if tree[0] == "not":
        return not eval_bool(tree[1], labels)
    if tree[0] == "and":
        return eval_bool(tree[1], labels) and eval_bool(tree[2], labels)
    return eval_bool(tree[1], labels) or eval_bool(tree[2], labels)


def independent_match(tree, history):
    """Independent interval-DP interpreter for Reg(B(Prop))."""
    n = len(history)

    @lru_cache(None)
    def intervals(node):
        kind = node[0]
        if kind in ("letter", "bool"):
            pred = (lambda x: eval_bool(("atom", node[1]), x)) if kind == "letter" else (lambda x: eval_bool(node[1], x))
            return frozenset((i, i + 1) for i, v in enumerate(history) if pred(v))
        if kind == "union":
            return intervals(node[1]) | intervals(node[2])
        if kind == "concat":
            return frozenset((i, k) for i, j in intervals(node[1]) for j2, k in intervals(node[2]) if j == j2)
        if kind == "star":
            operand = intervals(node[1])
            closure = {(i, i) for i in range(n + 1)}
            while True:
                update = closure | {(i, k) for i, j in closure for j2, k in operand if j == j2}
                if update == closure:
                    return frozenset(closure)
                closure = update
        raise AssertionError(kind)

    return (0, n) in intervals(tree)


valuations = tuple(frozenset(prop for prop, bit in zip(PROPS, bits) if bit)
                   for bits in product((False, True), repeat=2))
histories = tuple(tuple(h) for n in range(4) for h in product(valuations, repeat=n))

# Create finite, cost-indexed inventory of all normalized regex guard witnesses.
inventories = {
    k: set(history_guards_full_exact_cost(k, PROPS))
    for k in range(1, 5)
}
count = 0
for raw in range(1, 5):
    for ast in regex_trees(raw):
        normalized, expected_cost = normalize(ast)
        assert 1 <= expected_cost <= raw_size(ast), (ast, expected_cost)
        assert regex_complexity(normalized) == expected_cost, (ast, normalized, expected_cost)
        assert normalized in inventories[expected_cost], (ast, normalized, expected_cost)
        monitor = HistoryRegex(normalized, PROPS)
        for history in histories:
            assert monitor.matches(history) == independent_match(ast, history), (ast, normalized, history)
        count += 1
    print(f"PASS: all raw ASTs at size {raw} have cost-preserving generated normal forms")

# Larger, specifically structured reassociations (raw size 5-9), to exercise
# nested prefix discount without enumerating exponentially many huge ASTs.
special = [
    ("concat", ("concat", ("star", ("letter", "T")), ("letter", "p")), ("letter", "q")),
    ("concat", ("star", ("letter", "T")), ("concat", ("letter", "p"), ("letter", "q"))),
    ("concat", ("concat", ("concat", ("star", ("letter", "T")), ("letter", "p")), ("letter", "q")), ("letter", "p")),
    ("concat", ("concat", ("star", ("letter", "T")), ("star", ("letter", "T"))), ("letter", "p")),
    ("concat", ("star", ("letter", "T")), ("concat", ("star", ("letter", "T")), ("letter", "p"))),
    ("concat", ("concat", ("concat", ("star", ("letter", "T")), ("star", ("letter", "T"))), ("letter", "p")), ("letter", "q")),
    ("concat", ("star", ("letter", "T")), ("concat", ("star", ("letter", "T")), ("concat", ("letter", "p"), ("letter", "q")))),
    ("concat", ("star", ("letter", "T")), ("star", ("letter", "T"))),
]

for ast in special:
    normalized, cost = normalize(ast)
    assert 1 <= cost <= raw_size(ast)
    assert regex_complexity(normalized) == cost
    assert normalized in set(history_guards_full_exact_cost(cost, PROPS)), (normalized, cost)
    for hist in histories:
        assert HistoryRegex(normalized, PROPS).matches(hist) == independent_match(ast, hist)
print("PASS: recursive normalization of repeated T* and nested concatenation")
print(f"ALL RECURSIVE RECALL NORMAL FORM TESTS PASSED! ({count} raw ASTs, {len(histories)} histories)")
