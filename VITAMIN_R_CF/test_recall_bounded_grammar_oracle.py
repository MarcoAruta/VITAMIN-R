"""Independent bounded oracle for the implemented canonical NatATL Recall grammar.

Run from the repository root:
    python test_recall_bounded_grammar_oracle.py

This test establishes structural enumeration and matcher correctness ONLY for
cost <= 4 and propositions p, q within the declared canonical subgrammar.
It does not assert completeness of the theoretical Reg(B(Prop)) language.
"""

from functools import lru_cache
from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import (
    history_guards_exact_cost,
    regex_complexity,
    regex_exact_cost,
)

ATOMS = ("T", "p", "q")
PROPS = frozenset({"p", "q"})


@lru_cache(None)
def boolean_trees(weight):
    """AST oracle, not dependent on the production generator."""
    if weight < 1:
        return frozenset()
    trees = set()
    if weight == 1:
        trees.update(("atom", a) for a in ATOMS)
    else:
        trees.update(("not", c) for c in boolean_trees(weight - 1))
        for left_size in range(1, weight - 1):
            right_size = weight - left_size - 1
            for left, right in product(boolean_trees(left_size), boolean_trees(right_size)):
                trees.add(("and", left, right))
                trees.add(("or", left, right))
    return frozenset(trees)


def render_bool(tree):
    op = tree[0]
    if op == "atom":
        return tree[1]
    if op == "not":
        return "!(" + render_bool(tree[1]) + ")"
    separator = " && " if op == "and" else " || "
    return "(" + render_bool(tree[1]) + separator + render_bool(tree[2]) + ")"


@lru_cache(None)
def regex_trees(weight):
    """Exhaustive weighted-AST oracle for the canonical grammar."""
    if weight < 1:
        return frozenset()
    trees = set()
    if weight == 1:
        trees.update(("letter", a) for a in ATOMS)
    else:
        trees.update(("boolean", b) for b in boolean_trees(weight))
        if weight == 2:
            trees.update(("short_not", p) for p in ("p", "q"))
        trees.update(("star", sub) for sub in regex_trees(weight - 1))
        for left_size in range(1, weight - 1):
            right_size = weight - left_size - 1
            for left, right in product(regex_trees(left_size), regex_trees(right_size)):
                trees.add(("concat", left, right))
                trees.add(("choice", left, right))
    return frozenset(trees)


def render_regex(tree):
    op = tree[0]
    if op == "letter":
        return tree[1]
    if op == "boolean":
        return "[" + render_bool(tree[1]) + "]"
    if op == "short_not":
        return "!" + tree[1]
    if op == "star":
        return "(" + render_regex(tree[1]) + ")*"
    operator = "." if op == "concat" else "|"
    return "(" + render_regex(tree[1]) + operator + render_regex(tree[2]) + ")"


def eval_bool(tree, valuation):
    op = tree[0]
    if op == "atom":
        return tree[1] == "T" or tree[1] in valuation
    if op == "not":
        return not eval_bool(tree[1], valuation)
    if op == "and":
        return eval_bool(tree[1], valuation) and eval_bool(tree[2], valuation)
    return eval_bool(tree[1], valuation) or eval_bool(tree[2], valuation)


def oracle_matches(tree, history):
    """Separate language interpreter: computes covered (start,end) intervals."""
    n = len(history)

    @lru_cache(None)
    def spans(node):
        op = node[0]
        if op in ("letter", "short_not", "boolean"):
            if op == "letter":
                predicate = lambda valuation: node[1] == "T" or node[1] in valuation
            elif op == "short_not":
                predicate = lambda valuation: node[1] not in valuation
            else:
                predicate = lambda valuation: eval_bool(node[1], valuation)
            return frozenset((i, i + 1) for i, valuation in enumerate(history) if predicate(valuation))
        if op == "choice":
            return spans(node[1]) | spans(node[2])
        if op == "concat":
            a, b = spans(node[1]), spans(node[2])
            return frozenset((i, k) for i, j in a for j2, k in b if j == j2)
        if op == "star":
            operand = spans(node[1])
            closure = {(i, i) for i in range(n + 1)}
            while True:
                updated = closure | {(i, k) for i, j in closure for j2, k in operand if j == j2}
                if updated == closure:
                    return frozenset(closure)
                closure = updated
        raise AssertionError(op)

    return (0, n) in spans(tree)


def guard_oracle(tree, prefix, history):
    if not prefix:
        return oracle_matches(tree, history)
    # T* before r can consume any (possibly empty) prefix.
    return any(oracle_matches(tree, history[i:]) for i in range(len(history) + 1))


def initial_tstar_ast(tree):
    """Independent structural detection of a leading T* concat factor."""
    if tree[0] != "concat":
        return False
    first = tree[1]
    return first == ("star", ("letter", "T")) or initial_tstar_ast(first)


def flatten_concat_ast(tree):
    """Read a regex AST as an ordered list of outer concatenation factors."""
    if tree[0] == "concat":
        return flatten_concat_ast(tree[1]) + flatten_concat_ast(tree[2])
    return [tree]


def normalized_cost_ast(tree, raw_size, prefixed):
    """Independent recursive significant metric on the source regex AST."""
    factors = flatten_concat_ast(tree)
    tstar = ("star", ("letter", "T"))
    leading = 0
    while leading < len(factors) and factors[leading] == tstar:
        leading += 1
    # Every initial T* factor removes two atoms plus one dot.
    # Prefixing the raw AST by T* contributes zero extra cost.
    if leading == len(factors) and leading:
        return 1
    return raw_size - 3 * leading


all_valuations = tuple(
    frozenset(p for p, bit in zip(("p", "q"), mask) if bit)
    for mask in product((False, True), repeat=2)
)
histories = [tuple(vs) for length in range(4) for vs in product(all_valuations, repeat=length)]

for cost in range(1, 5):
    asts = regex_trees(cost)
    expected_regex = {render_regex(tree) for tree in asts}
    observed_regex = set(regex_exact_cost(cost, ("p", "q")))
    assert expected_regex == observed_regex, (
        "Missing canonical regex", cost, sorted(expected_regex - observed_regex)[:10],
        "unexpected", sorted(observed_regex - expected_regex)[:10],
    )

    # The grammar enumerates by RAW size; the public guard enumerator
    # emits only those having exactly the SIGNIFICANT cost requested.
    # This independent oracle therefore filters via AST structure.
    expected_guards = set()
    for tree in asts:
        raw = render_regex(tree)
        if normalized_cost_ast(tree, cost, False) == cost and raw != "T*":
            expected_guards.add(raw)
        if normalized_cost_ast(tree, cost, True) == cost:
            expected_guards.add("T*." + raw)
    observed_guards = list(history_guards_exact_cost(cost, ("p", "q")))
    assert len(observed_guards) == len(set(observed_guards))
    assert set(observed_guards) == expected_guards, (
        "Missing guarded patterns", cost, sorted(expected_guards - set(observed_guards))[:10]
    )
    for guard in observed_guards:
        assert regex_complexity(guard) == cost, (cost, guard)

    for ast in asts:
        regex = render_regex(ast)
        for prefix in (False, True):
            guard = ("T*." if prefix else "") + regex
            monitor = HistoryRegex(guard, PROPS)
            for history in histories:
                expected = guard_oracle(ast, prefix, history)
                actual = monitor.matches(history)
                assert expected == actual, (guard, history, expected, actual)
    print(
        f"PASS: exact canonical grammar cost={cost}; "
        f"{len(expected_guards)} distinct guards; {len(histories)} histories"
    )

# Explicitly document a genuine syntactic exclusion, not a failed assertion.
assert not any("false" in g for g in history_guards_exact_cost(1, ("p", "q")))
assert not HistoryRegex("false", PROPS).matches([set()])
print("LIMITATION: 'false' is recognized but excluded from canonical enumeration")
print("LIMITATION: no result here establishes completeness of full Reg(B(Prop))")
print("ALL BOUNDED RECALL GRAMMAR ORACLE TESTS PASSED!")
